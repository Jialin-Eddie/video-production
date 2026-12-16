#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""视频产线环境自检：基础依赖必须全绿，可选依赖缺了只降级不报错。

用法：python check_env.py
退出码：0 全部就绪；1 基础依赖缺失。
"""
import importlib
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "subskills", "motionfx"))

def _has(mod):
    try:
        importlib.import_module(mod)
        return True
    except Exception:
        return False


def _ver(mod):
    m = importlib.import_module(mod)
    return getattr(m, "__version__", "?")


BASE = [
    ("Python", lambda: sys.version.split()[0], sys.version_info >= (3, 10)),
    ("numpy", lambda: _ver("numpy"), _has("numpy")),
    ("opencv", lambda: _ver("cv2"), _has("cv2")),
    ("pillow", lambda: _ver("PIL"), _has("PIL")),
    ("scipy", lambda: _ver("scipy"), _has("scipy")),
]
OPT = [("faster-whisper", "teardown --asr"), ("edge-tts", "make_film 自动配音")]


def ffmpeg_line():
    exe = shutil.which("ffmpeg")
    if not exe:
        return "ffmpeg", "缺失", False, "装 ffmpeg 并加入 PATH"
    out = subprocess.run([exe, "-version"], capture_output=True, text=True).stdout
    ver = out.split("\n")[0].split("version")[1].strip().split(" ")[0] if "version" in out else "?"
    probe = shutil.which("ffprobe")
    ok = probe is not None
    return "ffmpeg", ver, ok, "ffprobe 也要在 PATH 里" if not ok else ""


def font_line():
    try:
        from motionfx.core import resolve_font
        path, idx = resolve_font()
        return "中文字体", os.path.basename(path), True, ""
    except Exception as e:
        return "中文字体", "缺失", False, str(e)[:60]


def main():
    rows = []
    ok_all = True
    for name, fn, ok in BASE:
        try:
            val = fn()
        except Exception:
            val = "缺失"
        rows.append((name, val, ok, ""))
        ok_all = ok_all and ok
    for name, reason in OPT:
        ok = _has(name.replace("-", "_") if name == "edge-tts" else name)
        rows.append((name, "已装" if ok else "未装", ok, "" if ok else "缺此依赖：%s" % reason))

    probe=shutil.which("ffprobe")
    rows.append(("ffprobe",probe or "缺失",bool(probe),""))
    ok_all=ok_all and bool(probe)
    f = ffmpeg_line()
    rows.append((f[0], f[1], f[2], f[3]))
    ok_all = ok_all and f[2]
    g = font_line()
    rows.append((g[0], g[1], g[2], g[3]))
    ok_all = ok_all and g[2]

    print("%-16s %-26s %-8s %s" % ("项", "值", "状态", "备注"))
    for name, val, ok, note in rows:
        print("%-16s %-26s %-8s %s" % (name, str(val)[:26], "OK" if ok else "MISS", note))
    print()
    if ok_all:
        print("结论：基础环境就绪，两个子技能都能跑。")
        miss_opt = [r[0] for r in rows if r[0] in ("faster-whisper", "edge-tts") and not r[2]]
        if miss_opt:
            print("可选未装：%s（对应功能会降级，不影响渲染）" % "、".join(miss_opt))
        return 0
    print("结论：缺基础依赖，按 subskills/motionfx/requirements.txt补齐后再试。")
    return 1


if __name__ == "__main__":
    sys.exit(main())
