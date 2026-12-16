"""motionfx.easing —— 命名缓动曲线 + 场景时间轴校验

借鉴 Motion Canvas 的做法：曲线不散落在各个效果里，集中成一张表，
spec 里用 `"ease": "outBack"` 就能换手感，效果代码不用改。
"""
import math

# 每条曲线签名 f(t) -> 0..1，允许轻微越界（回弹类会 >1，调用方自行 clamp）
CURVES = {
    "linear":      lambda t: t,
    "outCubic":    lambda t: 1 - (1 - t) ** 3,
    "inCubic":     lambda t: t ** 3,
    "inOutCubic":  lambda t: 4 * t ** 3 if t < 0.5 else 1 - (-2 * t + 2) ** 3 / 2,
    "outQuint":    lambda t: 1 - (1 - t) ** 5,
    "outExpo":     lambda t: 1 if t >= 1 else 1 - 2 ** (-10 * t),
    "outBack":     lambda t: 1 + 2.70158 * (t - 1) ** 3 + 1.70158 * (t - 1) ** 2,
    "inOutBack":   lambda t: ((2 * t) ** 2 * ((2.70158 + 1) * 2 * t - 2.70158)) / 2 if t < 0.5
                            else ((2 * t - 2) ** 2 * ((2.70158 + 1) * (t * 2 - 2) + 2.70158) + 2) / 2,
    "outElastic":  lambda t: 0 if t <= 0 else 1 if t >= 1 else 2 ** (-10 * t) * math.sin((t * 10 - 0.75) * (2 * math.pi / 3)) + 1,
    "spring":      lambda t: 1 - math.exp(-6 * t) * math.cos(9 * t),
}


def get(name, default="outCubic"):
    """取曲线；名字不存在时退回默认并在 stderr 提示一次。"""
    if not name:
        return CURVES[default]
    if name in CURVES:
        return CURVES[name]
    import sys
    print(f"[easing] 未知曲线 {name!r}，用 {default}", file=sys.stderr)
    return CURVES[default]


def names():
    return sorted(CURVES)
