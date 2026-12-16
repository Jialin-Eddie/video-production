#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""确定性回归校验：同一 spec 渲染两次必须逐像素一致，且与基线一致。

用法：
  python tools/verify.py specs/demo.json            # 校验（默认每镜 3 帧）
  python tools/verify.py specs/demo.json --update   # 把当前结果写成语基线
  python tools/verify.py specs/demo.json --frames 1 # 只抽每镜中点，快
退出码：0 通过；1 不确定或与基线不符；2 spec 结构有问题。
"""
import argparse
import hashlib
import json
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from motionfx.core import Ctx
from motionfx.render import frame_image
from motionfx.timeline import Timeline

FRACS = (0.15, 0.5, 0.85)


def digest(img):
    u = np.clip(img, 0, 255).astype(np.uint8)
    return hashlib.sha1(u.tobytes()).hexdigest()[:16]


def sample(spec, w, h, fps, frames):
    tl = Timeline(spec)
    ctx = Ctx(w, h, fps, base=os.path.dirname(os.path.abspath(spec["_path"])))
    out = {}
    for r in tl.rows:
        for frac in FRACS[:frames]:
            t = r["start"] + r["dur"] * frac
            img = frame_image(ctx, spec, t)
            out["%02d@%.2f" % (r["idx"], frac)] = digest(img)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("spec")
    ap.add_argument("--update", action="store_true")
    ap.add_argument("--frames", type=int, choices=(1,2,3), default=3)
    ap.add_argument("--tol", type=int, default=0,
                    help="允许的像素差上限，默认 0（逐像素一致）")
    args = ap.parse_args()

    path = os.path.abspath(args.spec)
    spec = json.load(open(path, encoding="utf-8"))
    spec["_path"] = path
    w, h = spec.get("size", [1920, 1080])
    fps = spec.get("fps", 30)

    tl = Timeline(spec)
    issues = tl.validate()
    print("[structure] %d 镜 / %.2fs / 类型 %s" % (
        tl.summary()["clips"], tl.total, ", ".join(sorted(tl.summary()["types"]))))
    for i in issues:
        print("  ! " + i)

    base_file = path + ".baseline.json"
    first = sample(spec, w, h, fps, args.frames)
    second = sample(spec, w, h, fps, args.frames)

    nondet = [k for k in first if first[k] != second[k]]
    if nondet:
        print("[det] 不确定：%d 帧两次渲染不一致 -> %s" % (len(nondet), ", ".join(nondet[:6])))
    else:
        print("[det] 确定性 OK：%d 帧两次渲染逐像素一致" % len(first))

    changed = []
    if issues or nondet: return 2 if issues else 1
    if not args.update and not os.path.exists(base_file):
        print("缺基线，审阅后使用 --update")
        return 2
    if args.update:
        json.dump(first, open(base_file, "w"), indent=2)
        print("[base] 已写入基线 %s（%d 帧）" % (os.path.basename(base_file), len(first)))
    else:
        base = json.load(open(base_file))
        changed = [k for k in sorted(base.keys() | first.keys()) if base.get(k) != first.get(k)]
        print("[base] 与基线比对：%d 帧，变化 %d 帧%s" % (
            len(first), len(changed), "" if not changed else " -> " + ", ".join(changed[:6])))

    if issues:
        return 2
    if nondet or changed:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
