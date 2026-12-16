#!/usr/bin/env python3
"""motionfx CLI: python make.py doctor | render <spec.json> [out.mp4]"""
import sys, importlib, subprocess, shutil, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def doctor():
    rows = []
    for mod, pipname in [("numpy", "numpy"), ("cv2", "opencv-python-headless"),
                         ("PIL", "pillow"), ("scipy", "scipy")]:
        try:
            m = importlib.import_module(mod); v = getattr(m, "__version__", "ok")
            rows.append((f"python:{pipname}", "OK", v))
        except Exception:
            rows.append((f"python:{pipname}", "MISSING", f"pip install {pipname}"))
    ff = shutil.which("ffmpeg")
    if ff:
        out = subprocess.run([ff, "-version"], capture_output=True, text=True).stdout.splitlines()[0]
        rows.append(("ffmpeg", "OK", out[:60]))
    else:
        rows.append(("ffmpeg", "MISSING", "apt install ffmpeg"))
    try:
        from motionfx.core import resolve_font
        fp, fi = resolve_font()
        rows.append(("中文字体", "OK", f"{fp} (index {fi})"))
    except Exception as e:
        rows.append(("中文字体", "MISSING", str(e)[:90]))
    w = max(len(r[0]) for r in rows)
    bad = 0
    for a, b, c in rows:
        if b != "OK": bad += 1
        print(f"{a.ljust(w)}  {b.ljust(8)} {c}")
    print(f"\n结论：{'全部就绪，可离线渲染' if bad==0 else str(bad)+' 项缺失，运行 ./setup.sh'}")
    return 0 if bad == 0 else 1

if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] == "doctor":
        sys.exit(doctor())
    if sys.argv[1] == "render":
        from motionfx.render import render
        spec = sys.argv[2]
        out = sys.argv[3] if len(sys.argv) > 3 else None
        workers = int(os.environ.get("WORKERS", "2"))
        render(spec, out, workers=workers)
        sys.exit(0)
    if sys.argv[1] in ("verify", "batch"):
        sub = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tools", sys.argv[1] + ".py")
        sys.exit(subprocess.call([sys.executable, sub] + sys.argv[2:]))
    print(__doc__)
    print("用法：make.py doctor | render <spec.json> [out.mp4] | verify <spec.json> | batch <queue.json>")
    print("环境变量：WORKERS=<并行数>  MOTIONFX_FONT=<中文字体路径>")
