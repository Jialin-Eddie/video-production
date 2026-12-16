#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""视频拆解：把一条成片化验成可复刻的参数表 + spec 骨架。

用法：
  python teardown.py video.mp4 --outdir out
  python teardown.py video.mp4 --outdir out --asr --model small
  python teardown.py video.mp4 --outdir out --scene 0.30 --no-sheet

产出（out 目录）：
  report.md          人读的拆解报告
  shots.csv          逐镜参数表（可直接对照做分镜）
  spec_source.json   按实测节奏生成的 motionfx spec 骨架（待填 src/文案）
  frames/            每镜代表帧
  sheet.jpg          缩略拼图
  sentences.json     逐句文案（开了 --asr）
  subs.srt           字幕文件（开了 --asr）

只依赖 ffmpeg + numpy + opencv + pillow；ASR 可选（faster-whisper）。
"""
import argparse
import csv
import json
import os
import re
import subprocess
import sys

import numpy as np

CJK_FONTS = [
    r"C:/Windows/Fonts/msyhbd.ttc",
    r"C:/Windows/Fonts/msyh.ttc",
    r"C:/Windows/Fonts/simhei.ttf",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/System/Library/Fonts/PingFang.ttc",
]


def run(cmd, timeout=3600):
    return subprocess.run(cmd, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=timeout)


def font_path(size):
    from PIL import ImageFont
    for p in CJK_FONTS:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                continue
    return ImageFont.load_default()


def imread(path):
    import cv2
    buf = np.fromfile(path, dtype=np.uint8)
    return cv2.imdecode(buf, cv2.IMREAD_COLOR)


def probe(path):
    r = run(["ffprobe", "-v", "error", "-print_format", "json",
             "-show_format", "-show_streams", path])
    if r.returncode != 0:
        raise SystemExit("ffprobe 失败：\n" + r.stderr[-2000:])
    d = json.loads(r.stdout)
    v = next((s for s in d["streams"] if s["codec_type"] == "video"), None)
    a = next((s for s in d["streams"] if s["codec_type"] == "audio"), None)
    if not v:
        raise SystemExit("没有视频流")
    num, den = (v.get("r_frame_rate") or "30/1").split("/")
    fps = float(num) / float(den or 1)
    return {
        "path": os.path.abspath(path),
        "width": int(v["width"]), "height": int(v["height"]),
        "fps": round(fps, 3), "vcodec": v.get("codec_name"),
        "pix_fmt": v.get("pix_fmt"),
        "duration": float(d["format"]["duration"]),
        "size_mb": round(int(d["format"]["size"]) / 1048576, 2),
        "bitrate_mbps": round(int(d["format"].get("bit_rate", 0)) / 1e6, 2),
        "has_audio": a is not None,
        "acodec": (a or {}).get("codec_name"),
        "asr": (a or {}).get("sample_rate"),
    }


def scene_cuts(path, thresh):
    r = run(["ffmpeg", "-hide_banner", "-i", path, "-an",
             "-filter:v", "select='gt(scene,%s)',showinfo" % thresh,
             "-f", "null", "-"])
    times = [float(x) for x in re.findall(r"pts_time:\s*([0-9.]+)", r.stderr)]
    return sorted(set(round(t, 3) for t in times))


def graphic_cuts(path):
    """Supplement FFmpeg for locked-camera motion graphics only. Heuristic."""
    import cv2
    cap=cv2.VideoCapture(path)
    samples=[]
    try:
        prev=None
        while True:
            ok,img=cap.read()
            if not ok:break
            cur=cv2.resize(img,(160,90),interpolation=cv2.INTER_AREA)
            if prev is not None:
                diff=cv2.absdiff(prev,cur)
                samples.append((cap.get(cv2.CAP_PROP_POS_MSEC)/1000,float(diff.mean()),
                                float((diff.max(axis=2)>70).mean())))
            prev=cur
    finally:cap.release()
    found=[]
    for i,(t,mag,area) in enumerate(samples):
        if mag<2.5 or area<.012 or t<.25:continue
        local=samples[max(i-5,0):i]+samples[i+1:i+6]
        if not local or mag<max(v[1] for v in local)*1.7:continue
        if found and t-found[-1]<.30:continue
        found.append(round(t,3))
    return found

def grab(path, t, out_jpg):
    r = run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
             "-ss", "%.3f" % t, "-i", path, "-frames:v", "1",
             "-vf", "scale=640:-2", "-q:v", "3", out_jpg])
    return r.returncode == 0 and os.path.exists(out_jpg)


def analyze_frame(img):
    """亮度 / 饱和度 / 边缘密度 / 暗场占比，用于猜素材类型。"""
    import cv2
    small = cv2.resize(img, (320, int(320 * img.shape[0] / img.shape[1])))
    hsv = cv2.cvtColor(small, cv2.COLOR_BGR2HSV)
    bright = float(hsv[..., 2].mean()) / 255.0
    sat = float(hsv[..., 1].mean()) / 255.0
    gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
    edges = cv2.Canny(gray, 60, 160)
    edge = float((edges > 0).mean())
    dark = float((gray < 40).mean())
    std = float(gray.std()) / 255.0
    return {"bright": round(bright, 3), "sat": round(sat, 3),
            "edge": round(edge, 4), "dark": round(dark, 3), "std": round(std, 3)}


def guess_kind(a, motion, duration):
    """粗分层：实拍 b-roll / 界面录屏 / 图形动效。只是候选，报告里要人工复核。"""
    if a["dark"] > 0.45 and a["edge"] > 0.02 and a["std"] > 0.12:
        return "图形动效（深底+文字/UI）"
    if a["edge"] > 0.05 and a["sat"] < 0.35 and motion < 0.05:
        return "界面录屏（浅底+密集边缘）"
    if motion > 0.08:
        return "实拍 b-roll（画面整体运动）"
    if a["sat"] > 0.4:
        return "实拍 b-roll（高饱和）"
    return "待人工判断"


def motion_score(path, t0, t1):
    """镜头内运动量：首尾两帧灰度差均值。"""
    import cv2
    tmp = os.path.join(os.path.dirname(path) or ".", "_mfx_tmp.jpg")
    scores = []
    for frac in (0.08, 0.92):
        t = t0 + (t1 - t0) * frac
        if not grab(path, t, tmp):
            return 0.0
        g = cv2.cvtColor(imread(tmp), cv2.COLOR_BGR2GRAY)
        g = cv2.resize(g, (160, 90)).astype(np.float32) / 255.0
        scores.append(g)
    if len(scores) < 2:
        return 0.0
    return round(float(np.abs(scores[0] - scores[1]).mean()), 4)


def build_shots(cuts, duration):
    bounds = [0.0] + [c for c in cuts if 0 < c < duration] + [round(duration, 3)]
    shots = []
    for i in range(len(bounds) - 1):
        shots.append({"idx": i + 1, "start": bounds[i], "end": bounds[i + 1],
                      "dur": round(bounds[i + 1] - bounds[i], 3)})
    return shots


def contact_sheet(shots, frame_files, out_jpg, cols=4):
    from PIL import Image, ImageDraw
    if not frame_files:
        return None
    thumbs = []
    for s, f in zip(shots, frame_files):
        im = Image.open(f).convert("RGB")
        im.thumbnail((480, 480))
        canvas = Image.new("RGB", (480, 300), (12, 12, 16))
        canvas.paste(im, ((480 - im.width) // 2, (300 - im.height) // 2))
        d = ImageDraw.Draw(canvas)
        d.text((10, 8), "#%02d  %.2fs  dur %.2fs" % (s["idx"], s["start"], s["dur"]),
               font=font_path(16), fill=(230, 220, 180))
        thumbs.append(canvas)
    rows = (len(thumbs) + cols - 1) // cols
    W, H = 480 * cols, 300 * rows
    sheet = Image.new("RGB", (W, H), (8, 8, 10))
    for i, t in enumerate(thumbs):
        sheet.paste(t, ((i % cols) * 480, (i // cols) * 300))
    sheet.save(out_jpg, quality=88)
    return out_jpg


def transcribe(path, model_name, lang, outdir):
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        print("[asr] 未安装 faster-whisper，跳过。安装：pip install faster-whisper")
        return None
    model = WhisperModel(model_name, device="auto", compute_type="int8")
    segments, info = model.transcribe(path, language=lang, vad_filter=True,
                                      beam_size=5)
    segs = []
    for s in segments:
        segs.append({"start": round(s.start, 2), "end": round(s.end, 2),
                     "text": s.text.strip()})
    with open(os.path.join(outdir, "sentences.json"), "w", encoding="utf-8") as f:
        json.dump(segs, f, ensure_ascii=False, indent=2)
    with open(os.path.join(outdir, "subs.srt"), "w", encoding="utf-8") as f:
        for i, s in enumerate(segs, 1):
            f.write("%d\n%s --> %s\n%s\n\n" % (i, srt_t(s["start"]), srt_t(s["end"]), s["text"]))
    print("[asr] %d 句，语言 %s" % (len(segs), info.language))
    return segs


def srt_t(x):
    h = int(x // 3600); m = int(x % 3600 // 60); s = x % 60
    return "%02d:%02d:%06.3f" % (h, m, s).replace(".", ",")


def sentence_stats(segs):
    if not segs:
        return None
    lens = [len(re.sub(r"[^\u4e00-\u9fffA-Za-z0-9]", "", s["text"])) for s in segs]
    lens = [x for x in lens if x]
    durs = [max(0.01, s["end"] - s["start"]) for s in segs]
    gaps = [segs[i + 1]["start"] - segs[i]["end"] for i in range(len(segs) - 1)]
    return {
        "sentences": len(segs),
        "total_chars": sum(lens),
        "avg_chars": round(sum(lens) / len(lens), 1),
        "max_chars": max(lens),
        "avg_dur": round(sum(durs) / len(durs), 2),
        "chars_per_sec": round(sum(lens) / sum(durs), 2),
        "long_pauses": sum(1 for g in gaps if g > 0.4),
        "avg_gap": round(sum(gaps) / len(gaps), 2) if gaps else 0,
    }


def spec_skeleton(shots, duration, size):
    """Use detected boundaries directly. Do not infer content from color alone."""
    clips=[]
    for shot in shots or build_shots([],duration):
        start,end=shot["start"],shot["end"]
        if end<=start: continue
        clips.append(dict(type="typing",dur=round(end-start,6),text=f"镜头 {len(clips)+1:02d}",
                          source_start=start,source_end=end,needs_review=True))
    return dict(size=size,fps=30,out="out.mp4",clips=clips,
                _warning="仅保留切点。请核对漏切、误切并替换占位镜头。")

def write_report(outdir, meta, cuts, shots, rows, sstats, spec):
    durs = [s["dur"] for s in shots]
    kinds = {}
    for r in rows:
        kinds[r["kind"]] = kinds.get(r["kind"], 0) + 1
    lines = []
    L = lines.append
    L("# 拆解报告 · %s\n" % os.path.basename(meta["path"]))
    L("## 1 基础参数\n")
    L("| 项 | 值 |\n|---|---|")
    L("| 分辨率 | %dx%d |" % (meta["width"], meta["height"]))
    L("| 帧率 | %s fps |" % meta["fps"])
    L("| 编码 | %s / %s |" % (meta["vcodec"], meta["pix_fmt"]))
    L("| 时长 | %.2f s |" % meta["duration"])
    L("| 码率 | %.2f Mbps |" % meta["bitrate_mbps"])
    L("| 音轨 | %s |" % ("有，%s %sHz" % (meta["acodec"], meta["asr"]) if meta["has_audio"] else "无"))
    L("\n## 2 剪辑节奏\n")
    L("- 镜头数 **%d**，硬切 **%d** 次，平均 **%.2f s/镜**" % (len(shots), len(cuts), sum(durs) / len(durs)))
    L("- 最短 %.2f s / 最长 %.2f s / 中位 %.2f s" % (min(durs), max(durs), sorted(durs)[len(durs) // 2]))
    L("- 折合每分钟 %.1f 个镜头\n" % (len(shots) / meta["duration"] * 60))
    L("## 3 素材分布（按像素统计粗判，需人工复核）\n")
    L("| 类型 | 镜头数 | 占比 |\n|---|---|---|")
    for k, v in sorted(kinds.items(), key=lambda x: -x[1]):
        L("| %s | %d | %.0f%% |" % (k, v, v / len(shots) * 100))
    L("\n## 4 逐镜表\n")
    L("| # | 起 | 止 | 时长 | 亮度 | 饱和 | 边缘 | 运动 | 类型候选 |\n|---|---|---|---|---|---|---|---|---|")
    for r in rows:
        L("| %d | %.2f | %.2f | %.2f | %.2f | %.2f | %.3f | %.3f | %s |" % (
            r["idx"], r["start"], r["end"], r["dur"], r["bright"], r["sat"],
            r["edge"], r["motion"], r["kind"]))
    if sstats:
        L("\n## 5 解说与字幕\n")
        L("- %d 句 / %d 字，平均 %.1f 字一句，最长 %d 字" % (
            sstats["sentences"], sstats["total_chars"], sstats["avg_chars"], sstats["max_chars"]))
        L("- 平均句长 %.2f s，语速 %.2f 字/秒，>0.4s 停顿 %d 处" % (
            sstats["avg_dur"], sstats["chars_per_sec"], sstats["long_pauses"]))
        L("- 结论：%s" % ("解说铺满、几乎无呼吸口，配音接近 TTS 或剪掉了换气" if sstats["long_pauses"] <= 2
                          else "有明显停顿，真人语感更强"))
    L("\n## 6 动效清单与复刻映射\n")
    L("| 镜头 | 现象 | 建议 motionfx type |\n|---|---|---|")
    L("| 深底大字/数字 | 金属质感 3D 字、光扫 | text3d |")
    L("| 段落切换 | 色差抖动、扫描线、画面撕裂 | glitch |")
    L("| 截图/界面 | 透视倾斜、投影、倒影 | panel |")
    L("| 界面操作 | 光标移动、点击涟漪 | demo_click |")
    L("| 信息汇总 | 卡片弹性入场 | cards |")
    L("| 数据对比 | 柱状生长 + 数字滚动 | chart / counter |")
    L("| 转场 | 遮罩擦除 | wipe |")
    L("| 实拍素材 | 缓慢推拉 | kenburns |")
    L("\n## 7 下一步\n")
    L("1. 打开 `shots.csv` 逐镜确认类型，把误判改掉")
    L("2. 用 `spec_source.json` 起步，按真实时长改 `dur`、换 `src`、写文案")
    L("3. `python make.py render spec_source.json out.mp4` 出粗剪，和原片并排比")
    L("4. 差距集中在字体、配色、动效曲线三处，改 spec 参数而不是重写代码\n")
    L("> 复刻边界：切点为粗估，须人工核对；原片的实拍素材与真机录屏必须用你自己的或已授权素材替换。")
    with open(os.path.join(outdir, "report.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--outdir", default="teardown_out")
    ap.add_argument("--scene", type=float, default=0.35)
    ap.add_argument("--graphics", action="store_true",help="固定背景图文片补检测，需复核")
    ap.add_argument("--asr", action="store_true")
    ap.add_argument("--model", default="small")
    ap.add_argument("--lang", default="zh")
    ap.add_argument("--no-sheet", action="store_true")
    ap.add_argument("--max-frames", type=int, default=60)
    args = ap.parse_args()

    os.makedirs(args.outdir, exist_ok=True)
    fdir = os.path.join(args.outdir, "frames")
    os.makedirs(fdir, exist_ok=True)

    print("[1/5] probe")
    meta = probe(args.video)
    print("      %dx%d %.2ffps %.2fs" % (meta["width"], meta["height"], meta["fps"], meta["duration"]))

    print("[2/5] 场景切点")
    cuts = scene_cuts(args.video, args.scene)
    extra=[]
    if args.graphics:
        extra=[t for t in graphic_cuts(args.video) if all(abs(t-c)>.12 for c in cuts)]
        cuts=sorted(cuts+extra)
    shots = build_shots(cuts, meta["duration"])
    print("      %d 镜 / %d 切" % (len(shots), len(cuts)))

    print("[3/5] 抽帧与像素统计")
    rows, files = [], []
    for s in shots[: args.max_frames]:
        mid = (s["start"] + s["end"]) / 2
        jpg = os.path.join(fdir, "shot_%02d.jpg" % s["idx"])
        if not grab(args.video, mid, jpg):
            continue
        img = imread(jpg)
        a = analyze_frame(img)
        m = motion_score(args.video, s["start"], s["end"])
        kind = guess_kind(a, m, s["dur"])
        rows.append({"idx": s["idx"], "start": s["start"], "end": s["end"],
                     "dur": s["dur"], "bright": a["bright"], "sat": a["sat"],
                     "edge": a["edge"], "motion": m, "kind": kind, "frame": jpg})
        files.append(jpg)
    if not rows:
        raise SystemExit("抽帧失败，检查 ffmpeg")

    with open(os.path.join(args.outdir, "shots.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print("      shots.csv %d 行" % len(rows))

    print("[4/5] 字幕")
    segs = transcribe(args.video, args.model, args.lang, args.outdir) if args.asr else None
    sstats = sentence_stats(segs) if segs else None

    print("[5/5] 报告与 spec 骨架")
    spec = spec_skeleton(shots, meta["duration"], [meta["width"], meta["height"]])
    spec["supplemental_cuts"]=extra
    spec["fps"]=meta["fps"] or 30
    with open(os.path.join(args.outdir, "spec_source.json"), "w", encoding="utf-8") as f:
        json.dump(spec, f, ensure_ascii=False, indent=2)
    write_report(args.outdir, meta, cuts, shots, rows, sstats, spec)
    if not args.no_sheet:
        sheet = contact_sheet(shots, files, os.path.join(args.outdir, "sheet.jpg"))
        print("      sheet.jpg" if sheet else "      拼图跳过")
    print("完成 -> %s" % os.path.abspath(args.outdir))


if __name__ == "__main__":
    main()
