"""motionfx.sfx —— 按 spec 时间轴合成 whoosh / impact / tick / chime + 低频垫乐"""
import numpy as np, wave
from scipy.signal import butter, sosfilt
SR = 48000

def build(spec, path, total_dur):
    N = int(SR * total_dur); t = np.arange(N) / SR
    rng = np.random.default_rng(3)
    mix = np.zeros(N)

    def bp(x, lo, hi, order=3):
        return sosfilt(butter(order, [lo / (SR / 2), hi / (SR / 2)], btype="band", output="sos"), x)

    def add(seg, start, amp=1.0):
        i = int(start * SR); seg = seg[:max(0, N - i)]
        if len(seg): mix[i:i + len(seg)] += seg * amp

    def whoosh(start, dur=0.6, amp=0.5, lo=380, hi=2600):
        n = int(dur * SR)
        x = bp(rng.normal(0, 1, n), lo, hi)
        add(x * np.exp(-np.linspace(0, 1, n) * 3.2) * np.linspace(0, 1, n) ** 0.6, start, amp)

    def impact(start, amp=0.5, f0=62):
        n = int(0.45 * SR)
        x = np.sin(2 * np.pi * f0 * np.arange(n) / SR) * np.exp(-np.linspace(0, 6, n))
        x += rng.normal(0, 1, n) * np.exp(-np.linspace(0, 14, n)) * 0.35
        add(x, start, amp)

    def tick(start, amp=0.25, f=1200):
        n = int(0.08 * SR)
        add(bp(rng.normal(0, 1, n), 900, 2200) * np.exp(-np.linspace(0, 8, n)), start, amp)

    def chime(start, amp=0.4):
        n = int(0.9 * SR)
        x = (np.sin(2 * np.pi * 660 * np.arange(n) / SR) + 0.8 * np.sin(2 * np.pi * 990 * np.arange(n) / SR))
        add(x * np.exp(-np.linspace(0, 4, n)), start, amp)

    acc = 0.0
    for clip in spec["clips"]:
        e = clip.get("sfx")
        if e == "whoosh": whoosh(acc, 0.6, clip.get("sfx_amp", 0.5))
        elif e == "impact": impact(acc, clip.get("sfx_amp", 0.55))
        elif e == "glitch":
            whoosh(acc, 0.5, 0.55, 300, 1800); impact(acc + 0.06, 0.55)
            tick(acc + 0.12, 0.28); tick(acc + 0.26, 0.22)
        elif e == "pop":
            tick(acc, 0.3); tick(acc + 0.26, 0.26)
        elif e == "tickseq":
            tick(acc, 0.25, 1400); tick(acc + 0.45, 0.14, 1600)
        acc += clip["dur"]

    if any(c.get("chime") for c in spec["clips"]):
        acc = 0.0
        for clip in spec["clips"]:
            if clip.get("chime"): chime(acc + clip.get("chime_at", 2.6), 0.42)
            acc += clip["dur"]

    # 低频垫乐
    bg = 0.05 * np.sin(2 * np.pi * 98 * t) + 0.032 * np.sin(2 * np.pi * 147 * t + 1) + 0.018 * np.sin(2 * np.pi * 49 * t)
    bg *= 0.62 + 0.38 * np.sin(2 * np.pi * 0.11 * t)
    bg += bp(rng.normal(0, 1, N), 30, 120) * 0.011
    bg *= np.clip(t / 1.8, 0, 1) * np.clip((total_dur - t) / 1.0, 0, 1)
    mix = mix + bg

    mix = mix / (np.max(np.abs(mix)) + 1e-9) * 0.92
    st = np.stack([mix * 0.98, np.roll(mix, 12) * 0.98], 1)
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((st * 32767).astype(np.int16).tobytes())
    return path
