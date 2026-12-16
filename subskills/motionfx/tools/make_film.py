#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""一条完整片的产线：文案 → TTS → 按时长生成 spec → 渲染 → 混音。

用法：
  python tools/make_film.py --outdir out_film                 # 有网时：自动配音
  python tools/make_film.py --outdir out_film --no-tts --vo vo.wav --durs durs.json
                                                              # 无网时：复用别处生成的配音

素材放 assets/：text3d 的黑底金属字 png、b-roll 的 jpg、演示用的界面截图 png。
"""

import argparse
import asyncio
import json
import os
import subprocess
import sys

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(SKILL, "assets")

# 8 个镜头的文案与参数：改这里就是换选题
LINES = [
    "一条片，从选题到发出去，要熬六小时",
    "白天拍，晚上剪，时间全耗在流程上",
    "写脚本两小时，找素材又是两小时",
    "真正耗时间的，是把它串成一条线",
    "现在，一条指令就排队跑完",
    "同样一条片，从六小时压到半小时",
    "省掉的两件事：找素材、对时间轴",
    "省下的时间，才拿得去下一条选题",
]


def sh(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                       errors="replace", **kw)
    if r.returncode != 0:
        print(r.stderr[-1200:])
        raise SystemExit("命令失败：%s" % " ".join(cmd[:3]))
    return r


def dur_of(path):
    return float(sh(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                     "-of", "default=nw=1:nk=1", path]).stdout.strip())


async def tts(text, mp3, voice, rate):
    import edge_tts
    await edge_tts.Communicate(text, voice, rate=rate).save(mp3)


def build_clips(durs):
    a = ASSETS + os.sep
    return [
        {"type": "text3d", "dur": durs[0], "src": a + "2tian.png", "size": 0.60,
         "sub": LINES[0], "sfx": "whoosh"},
        {"type": "glitch", "dur": durs[1], "src": a + "bg_office.jpg", "burst": 1.15,
         "sub": LINES[1], "sfx": "glitch"},
        {"type": "kenburns", "dur": durs[2], "src": a + "bg_keyboard.jpg", "z0": 1.06,
         "z1": 1.22, "sub": LINES[2], "sfx": "whoosh"},
        {"type": "panel", "dur": durs[3], "src": a + "ui_result.png", "width": 0.40,
         "yaw_from": -19, "yaw_to": -5, "crop_h": 0.72, "scroll": 1.0, "sheen": 1,
         "parallax": 34, "in": 1.0, "sub": LINES[3], "sfx": "whoosh"},
        {"type": "demo_click", "dur": durs[4], "src": a + "ui_prompt.png",
         "hotspot": [0.886, 0.615], "cursor_from": [0.60, 0.80],
         "move_start": 0.35, "move_dur": round(durs[4] * 0.45, 2),
         "click_at": round(durs[4] * 0.62, 2), "sub": LINES[4], "sfx": "pop"},
        {"type": "chart", "dur": durs[5], "title": "一条成片的耗时（小时）",
         "values": [6, 3, 0.5], "labels": ["纯手工", "半自动", "工作流"],
         "push": 0.06, "pulse": 0.6, "sweep": 1, "sub": LINES[5], "sfx": "whoosh"},
        {"type": "cards", "dur": durs[6], "title": "省掉的两件事",
         "cards": [{"label": "找素材", "icon": "doc"}, {"label": "对时间轴", "icon": "chart"}],
         "sub": LINES[6], "sfx": "pop"},
        {"type": "counter", "dur": durs[7], "from": 360, "to": 30, "unit": "分钟",
         "count_dur": round(durs[7] * 0.7, 2), "chime": True,
         "chime_at": round(durs[7] - 0.5, 2), "fade_out": True,
         "sub": LINES[7], "sfx": "tickseq"},
    ]


def make_vo(outdir, voice, rate, durs=None):
    """生成逐句配音并按时长拼接；durs 为空时按实际语音长度自动算镜头时长。"""
    vodir = os.path.join(outdir, "vo")
    os.makedirs(vodir, exist_ok=True)
    auto = durs is None
    if auto:
        durs = []
    wavs = []
    for i, text in enumerate(LINES):
        mp3 = os.path.join(vodir, "l%d.mp3" % i)
        wav = os.path.join(vodir, "l%d.wav" % i)
        asyncio.run(tts(text, mp3, voice, rate))
        sh(["ffmpeg", "-y", "-loglevel", "error", "-i", mp3, "-ar", "48000", "-ac", "1", wav])
        if auto:
            durs.append(round(max(2.2, dur_of(wav) + 0.30), 2))
        wavs.append(wav)
        print("[tts] %d -> %.2fs  %s" % (i + 1, durs[i], text))
    padded = []
    for i, wav in enumerate(wavs):
        p = os.path.join(vodir, "p%d.wav" % i)
        sh(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-af",
            "apad=pad_dur=%.3f" % max(0.0, durs[i] - dur_of(wav)),
            "-t", "%.3f" % durs[i], "-ar", "48000", "-ac", "1", p])
        padded.append(p)
    lst = os.path.join(vodir, "list.txt")
    with open(lst, "w", encoding="utf-8") as f:
        for p in padded:
            f.write("file '%s'\n" % p.replace("\\", "/"))
    vo = os.path.join(outdir, "vo.wav")
    sh(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst,
        "-c", "copy", vo])
    return vo, durs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--script", help="JSON 外部分镜，默认离线，可附 --vo")
    ap.add_argument("--outdir", default=os.path.join(SKILL, "out_film"))
    ap.add_argument("--no-tts", action="store_true")
    ap.add_argument("--vo", default="")
    ap.add_argument("--durs", default="")
    ap.add_argument("--voice", default="zh-CN-YunjianNeural")
    ap.add_argument("--rate", default="+8%")
    ap.add_argument("--workers", default="0")
    args = ap.parse_args()
    out = os.path.abspath(args.outdir)
    os.makedirs(out, exist_ok=True)

    if args.script:
        from story import film
        return film(args,out)
    vo = args.vo
    durs = None
    if args.durs:
        durs = json.load(open(args.durs, encoding="utf-8"))
    if args.no_tts:
        if not vo or not durs:
            raise SystemExit("--no-tts 需要同时给 --vo 和 --durs")
        print("[vo] 复用 %s" % vo)
    else:
        vo, durs = make_vo(out, args.voice, args.rate, durs)
        print("[vo] %.2fs" % dur_of(vo))

    spec = {"size": [1920, 1080], "fps": 30, "out": "film_silent.mp4",
            "frames_dir": "_frames", "clips": build_clips(durs)}
    spec_path = os.path.join(out, "film.json")
    json.dump(spec, open(spec_path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

    env = dict(os.environ)
    if args.workers and args.workers != "0":
        env["WORKERS"] = args.workers
    sh([sys.executable, "make.py", "render", spec_path,
        os.path.join(out, "film_silent.mp4")], cwd=SKILL, env=env)

    final = os.path.join(out, "film.mp4")
    sh(["ffmpeg", "-y", "-loglevel", "error",
        "-i", os.path.join(out, "film_silent.mp4"), "-i", vo,
        "-filter_complex",
        "[0:a]volume=0.9[a0];[1:a]volume=1.0[a1];[a0][a1]amix=inputs=2:normalize=0[a]",
        "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
        "-shortest", final])
    print("[done] %s  %.2fs" % (final, dur_of(final)))


if __name__ == "__main__":
    main()
