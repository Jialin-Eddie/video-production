#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""批量出片：一个队列多条片子，断点续跑，素材按 lib:<id> 引用。

用法：
  python tools/batch.py batches/demo_queue.json --dry-run      # 只生成 spec
  python tools/batch.py batches/demo_queue.json --workers 8    # 真渲染
  python tools/batch.py batches/demo_queue.json --only ep01 --force
队列格式：
  {"outdir": "batch_out",
   "defaults": {"size": [1920,1080], "fps": 30, "crf": 20},
   "episodes": [{"id": "ep01", "clips": [{"type": "...", "dur": 3, "src": "lib:office", ...}]}]}
"""
import argparse, hashlib, subprocess, tempfile
from pathlib import Path

import csv
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from motionfx.timeline import Timeline
from motionfx.core import FONT_PATH
from tools.library import resolve


def build_spec(ep, defaults, outdir):
    clips = []
    for c in ep["clips"]:
        cc = dict(c)
        if "src" in cc:
            cc["src"] = resolve(cc["src"])
        clips.append(cc)
    return {
        "size": defaults.get("size", [1920, 1080]),
        "fps": defaults.get("fps", 30),
        "crf": defaults.get("crf", 20),
        "out": ep["id"] + ".mp4",
        "frames_dir": "_frames",
        "clips": clips,
        "_episode": ep["id"],
        "_outdir": outdir,
    }


def sha(path):
    h=hashlib.sha256()
    with open(path,"rb") as f:
        for buf in iter(lambda:f.read(1048576),b""):h.update(buf)
    return h.hexdigest()

def signature(spec):
    paths=sorted((Path(ROOT)/"motionfx").glob("*.py"))+[Path(FONT_PATH)]
    paths.extend(Path(c["src"]) for c in spec["clips"] if c.get("src"))
    data=[spec,[sha(p) for p in paths]]
    return hashlib.sha256(json.dumps(data,sort_keys=True).encode()).hexdigest()

def valid(mp4,spec):
    r=subprocess.run(["ffprobe","-v","error","-show_streams","-of","json",mp4],
                     capture_output=True,text=True)
    if r.returncode:return False
    streams=json.loads(r.stdout)["streams"]
    v=next((a for a in streams if a["codec_type"]=="video"),None)
    return bool(v and [v["width"],v["height"]]==spec["size"] and
        abs(float(v.get("duration",-1))-sum(c["dur"] for c in spec["clips"]))<=1/spec["fps"]+.01
        and any(a["codec_type"]=="audio" for a in streams)==spec.get("audio",True))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("queue")
    ap.add_argument("--workers", default="0")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--only", default="")
    args = ap.parse_args()

    q = json.load(open(args.queue, encoding="utf-8"))
    base = os.path.dirname(os.path.abspath(args.queue))
    outdir = os.path.join(base, q.get("outdir", "batch_out"))
    defaults = q.get("defaults", {})
    eps = q["episodes"]
    if args.only:
        eps = [e for e in eps if e["id"] == args.only]

    manifest = []
    failed=False
    for ep in eps:
        if not ep["id"] or ep["id"] in (".","..") or Path(ep["id"]).name!=ep["id"]:
            raise ValueError("非法任务 ID")
        d = os.path.join(outdir, ep["id"])
        os.makedirs(d, exist_ok=True)
        spec = build_spec(ep, defaults, d)
        if "direction" in ep or "direction" in defaults:spec["direction"]=ep.get("direction",defaults.get("direction"))
        if "theme" in ep or "theme" in defaults:spec["theme"]=ep.get("theme",defaults.get("theme"))
        spec["audio"]=ep.get("audio",defaults.get("audio",True))
        for c in spec["clips"]:
            if c.get("src"):c["src"]=os.path.abspath(os.path.join(base,c["src"]))
        spec_path = os.path.join(d, "spec.json")
        spec["_path"] = spec_path
        clean={k:v for k,v in spec.items() if not k.startswith("_")}
        raw=json.dumps(clean, ensure_ascii=False, indent=2)
        tl = Timeline(spec)
        issues = tl.validate()
        mp4 = os.path.join(d, ep["id"] + ".mp4")
        row = {"id": ep["id"], "clips": len(tl.rows), "dur": tl.total,
               "spec": spec_path, "mp4": mp4, "issues": len(issues), "status": ""}
        marker=Path(d)/"receipt.json"
        sig=signature(clean) if not issues else None
        try:receipt=json.loads(marker.read_text())
        except (OSError,ValueError):receipt={}
        if issues:
            failed=True
            row["status"] = "spec问题"
            print("[%s] 结构问题：%s" % (ep["id"], "; ".join(issues)))
        elif (not args.force and receipt.get("input")==sig and Path(mp4).is_file()
              and receipt.get("output")==sha(mp4) and valid(mp4,clean)):
            Path(spec_path).write_text(raw,encoding="utf8")
            row["status"] = "已完成，跳过"
        elif args.dry_run:
            Path(d,"draft.json").write_text(raw,encoding="utf8")
            row["spec"]=str(Path(d,"draft.json"))
            row["status"] = "已生成spec"
        else:
            from motionfx.render import render
            workers = int(args.workers) if args.workers != "0" else 2
            print("[%s] 渲染 %.2fs / %d 镜" % (ep["id"], tl.total, len(tl.rows)))
            with tempfile.TemporaryDirectory(dir=d) as tmp:
                draft=Path(tmp)/"spec.json"
                draft.write_text(raw,encoding="utf8")
                video=Path(tmp)/"out.mp4"
                render(str(draft),str(video),workers=workers)
                if not valid(video,clean):raise RuntimeError("导出时长、音轨或尺寸异常")
                video.replace(mp4)
                draft.replace(spec_path)
                marker.write_text(json.dumps(dict(input=sig,output=sha(mp4))))
            row["status"] = "已渲染"
        manifest.append(row)
        print("[%s] %s" % (ep["id"], row["status"]))

    mpath = os.path.join(outdir, "manifest.csv")
    if manifest:
        with open(mpath, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(manifest[0].keys()))
            w.writeheader()
            w.writerows(manifest)
        print("[manifest] %s" % mpath)


    if failed:raise SystemExit(2)

if __name__ == "__main__":
    main()
