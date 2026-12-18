"""motionfx.effects —— 可参数化的镜头动效集合

每个效果签名: fn(ctx, t, clip) -> np.float32 BGR 图像 (H,W,3)
t 为该镜头内的秒数，clip 是该镜头的 spec 字典。
"""
import math
import re
import numpy as np
import cv2
from .core import (Ctx, GOLD, DEEP, ease_out, ease_io, ease_back, clamp, lerp,
                   cover, vgrad, vignette, grain, blit, subtitle,
                   chroma_shift, scanlines, glitch_blocks, zoom_center, finish)
from .easing import get as ease_curve

# ---------------- 1. 3D 金属字 ----------------

def text3d(ctx, t, clip):
    img = np.full((ctx.h, ctx.w, 3), np.array([12, 9, 8], np.float32))
    img = vignette(img, 0.55)
    src, _ = ctx.img(clip["src"])
    p = clamp(t / clip.get("in", 1.6))
    s = lerp(clip.get("scale_from", 0.86), 1.0, ease_curve(clip.get("ease", "outBack"))(p))
    blur = lerp(clip.get("blur_from", 12), 0, ease_out(clamp(t / 1.0)))
    txt = cv2.GaussianBlur(src, (0, 0), blur) if blur > 0.5 else src
    tw, th = int(src.shape[1] * clip.get("size", 0.62) * s), int(src.shape[0] * clip.get("size", 0.62) * s)
    txt = cv2.resize(txt, (tw, th), interpolation=cv2.INTER_LINEAR)
    x, y = (ctx.w - tw) // 2, int(ctx.h * clip.get("y", 0.52)) - th // 2
    roi = img[y:y + th, x:x + tw]
    img[y:y + th, x:x + tw] = np.maximum(roi, txt)          # screen 混合
    # 光扫
    sw = clip.get("sweep", [0.9, 1.7])
    if sw[0] < t < sw[1]:
        q = (t - sw[0]) / (sw[1] - sw[0])
        xs = int(lerp(-250, ctx.w + 250, q))
        line = np.zeros((ctx.h, ctx.w), np.uint8)
        cv2.line(line, (xs, 0), (xs - 90, ctx.h), 110, 90)
        line = cv2.GaussianBlur(line, (0, 0), 26).astype(np.float32) / 255.0
        img = img + line[:, :, None] * np.array([120, 140, 170], np.float32) * 1.5
    img = chroma_shift(img, clip.get("aberration", 2))
    return finish(img, ctx, seed=int(t * 30), vig=0.0)

# ---------------- 2. 故障转场 ----------------

def glitch(ctx, t, clip):
    src, _ = ctx.img(clip["src"])
    im = cover(src, ctx.w, ctx.h)
    im = im.copy(); im[:, :, 2] *= 1.06; im[:, :, 0] *= 0.92
    im = im * clip.get("brightness", 0.92) + 4
    z = lerp(1.04, clip.get("zoom_to", 1.12), ease_out(clamp(t / clip.get("dur", 3.5))))
    im = zoom_center(im, z)
    d = clip.get("dur", 3.0)
    strong = max(0.0, 1 - t / clip.get("burst", 1.1))
    rng = np.random.default_rng(int(t * 1000) + 11)
    dx = int(lerp(28, clip.get("aberr", 3), 1 - strong))
    im = chroma_shift(im, dx)
    if strong > 0:
        im = glitch_blocks(im, rng, strong * 0.65, 12)
    im = scanlines(im, 0.34, 4)
    if t < 0.3:
        im = im + (0.3 - t) * 420
    yy = int((t * 260) % (ctx.h + 200)) - 100
    band = np.exp(-((np.arange(ctx.h) - yy) ** 2) / (2 * 40 ** 2)).astype(np.float32)[:, None, None]
    im = im + band * np.array([28, 38, 52], np.float32)
    return finish(im, ctx, seed=int(t * 30), vig=0.35)

# ---------------- 3. 伪 3D 透视面板 ----------------

def _warp(src, quad, ctx):
    h, w = src.shape[:2]
    M = cv2.getPerspectiveTransform(np.float32([[0, 0], [w, 0], [w, h], [0, h]]), np.float32(quad))
    return (cv2.warpPerspective(src, M, (ctx.w, ctx.h), flags=cv2.INTER_LINEAR),
            cv2.warpPerspective(np.ones((h, w), np.float32), M, (ctx.w, ctx.h), flags=cv2.INTER_LINEAR), M)

def _pt(M, x, y):
    p = M @ np.array([x, y, 1.0], np.float64)
    return p[0] / p[2], p[1] / p[2]

def panel(ctx, t, clip):
    """伪 3D 面板 v2：全程不停 —— 视差背景 + 面板内滚动 + 呼吸摆动 + 掠光。"""
    dur = clip.get("dur", 3.4)
    img = vgrad(np.array([16, 11, 9], np.float32), np.array(clip.get("bg", [58, 24, 20]), np.float32), ctx.w, ctx.h)
    # 背景反向视差：镜头在动，而不是一张贴图
    drift = clip.get("parallax", 30.0) * math.sin(t * 0.55)
    img = np.roll(img, int(drift), axis=1)

    e = ease_curve(clip.get("ease", "outCubic"))(clamp(t / clip.get("in", 1.15)))          # 入场收敛更快，之后交给摆动
    from_yaw, to_yaw = clip.get("yaw_from", -17), clip.get("yaw_to", -4)
    wave = clip.get("yaw_wave", 1.6)
    yaw = math.radians(lerp(from_yaw, to_yaw, e) + wave * math.sin(t * 1.05 - 0.7))

    src, _ = ctx.img(clip["src"])
    hh0, ww0 = src.shape[:2]
    # 面板内滚动：只取源图的一段窗口，窗口在镜头期间向上滑
    ch = float(clip.get("crop_h", 0.72))
    sc = float(clip.get("scroll", 1.0))
    if ch < 0.99 or sc > 0:
        wh = max(32, int(hh0 * ch))
        p = ease_io(clamp(t / max(0.1, dur * clip.get("scroll_dur", 0.85))))
        base = int(hh0 * clip.get("crop_y0", 0.0))          # 从源图哪个高度开始取窗口
        room = max(0, hh0 - wh - base)
        y0 = base + int(room * clamp(sc) * p)
        src = src[y0:y0 + wh]
    hh, ww = src.shape[:2]

    cx = ctx.w / 2
    cy = ctx.h * clip.get("y", 0.50) + 8 * math.sin(t * 0.9)       # 呼吸位移
    scale = lerp(clip.get("scale_from", 0.94), clip.get("scale_to", 1.02), e) \
        * (1 + clip.get("breathe", 0.008) * math.sin(t * 1.4))
    halfw = ww * clip.get("width", 0.33) * scale        # 0.33 = 保持素材原始宽高比
    hv = hh * 0.33 * scale
    dep = math.sin(yaw) * halfw * clip.get("depth", 0.30)     # 左右整体错位（透视位移）
    sk = math.sin(yaw) * hv * clip.get("skew", 0.55)          # 远端上下收缩，看起来才是"转过去"而不是平推
    quad = [[cx - halfw + dep * 0.35, cy - hv],
            [cx + halfw + dep, cy - hv + sk],
            [cx + halfw + dep, cy + hv - sk],
            [cx - halfw + dep * 0.35, cy + hv]]
    wb, m, _M = _warp(src, quad, ctx)

    # 投影：向下偏移 + 大半径，随摆动轻微呼吸
    sh = cv2.GaussianBlur(m, (0, 0), clip.get("shadow", 34))
    sh = np.roll(sh, int(46 + 4 * math.sin(t * 0.9)), axis=0)
    sh = np.roll(sh, int(14 + 3 * math.sin(t * 0.6)), axis=1)
    img = img * (1 - clip.get("shadow_amt", 0.55) * sh[:, :, None])
    img = img * (1 - m[:, :, None]) + wb * m[:, :, None]
    # 边缘高光
    edge = cv2.Canny((m * 255).astype(np.uint8), 40, 120)
    edge = cv2.dilate(edge, np.ones((2, 2), np.uint8))
    img[edge > 0] = np.array([245, 245, 245], np.float32)
    # 掠光：斜向亮带扫过面板表面（被面板遮罩裁住）
    if clip.get("sheen", 1):
        xs = np.arange(ctx.w, dtype=np.float32)[None, :]
        ys = np.arange(ctx.h, dtype=np.float32)[:, None]
        ang = 0.55
        proj = xs * math.cos(ang) + ys * math.sin(ang)
        s0 = lerp(-0.25, 1.25, clamp(t / max(0.1, dur * 1.02))) * (ctx.w * 0.9)
        band = np.exp(-((proj - s0) ** 2) / (2 * (ctx.w * 0.055) ** 2)).astype(np.float32)[:, :, None]
        img = img + band * m[:, :, None] * np.array([58, 62, 70], np.float32)
    if clip.get("reflect"):
        flip = cv2.flip(wb, 0)
        grad = np.linspace(0.35, 0.0, ctx.h).astype(np.float32)[:, None, None]
        img = img + flip * m[:, :, None] * grad * 0.25
    return finish(np.clip(img, 0, 255), ctx, seed=int(t * 30), vig=0.35, grain_amt=0.008)

# ---------------- 4. 信息卡（2x 超采样） ----------------

def _card(ctx, label, icon, size=1.0):
    w, hh = int(380 * size * 2), int(530 * size * 2)          # 2 倍绘制
    top = np.array([96, 30, 26], np.float32)   # #1A1E60
    bot = np.array([92, 26, 72], np.float32)   # #481A5C
    card = vgrad(top, bot, w, hh)
    # 顶部内发光
    g = np.linspace(1, 0, 120).astype(np.float32)[:, None, None]
    card[:120] += g * 16
    rr = int(26 * 2)
    cv2.rectangle(card, (20, 20), (w - 21, hh - 21), np.array(GOLD) * 1.0, 3, cv2.LINE_AA)
    cv2.rectangle(card, (44, 44), (w - 45, hh - 284), np.array(GOLD) * 0.55, 2, cv2.LINE_AA)
    cx, cy = w // 2, int(380 * size)
    col = (238, 238, 238)
    th = 8
    if icon == "doc":
        cv2.rectangle(card, (cx - 144, cy - 184), (cx + 144, cy + 184), col, th, cv2.LINE_AA)
        for i in range(4):
            y = cy - 112 + i * 88
            cv2.line(card, (cx - 92, y), (cx + 80, y), col, 10, cv2.LINE_AA)
    elif icon == "chart":
        for i, bh in enumerate([160, 260, 350]):
            cv2.rectangle(card, (cx - 160 + i * 120, cy + 180 - bh), (cx - 52 + i * 120, cy + 180), col, -1)
        cv2.line(card, (cx - 184, cy + 184), (cx + 192, cy + 184), col, 8, cv2.LINE_AA)
    elif icon == "table":
        cv2.rectangle(card, (cx - 144, cy - 150), (cx + 144, cy + 150), col, th, cv2.LINE_AA)
        for i in range(1, 4):
            cv2.line(card, (cx - 144, cy - 150 + i * 75), (cx + 144, cy - 150 + i * 75), col, 6, cv2.LINE_AA)
        cv2.line(card, (cx, cy - 150), (cx, cy + 150), col, 6, cv2.LINE_AA)
    l = ctx.text(label, int(96 * size), stroke=2, pad=12)
    lab = np.zeros((hh, w, 4), np.float32)
    x, y = (w - l.shape[1]) // 2, hh - l.shape[0] - 96
    lab[y:y + l.shape[0], x:x + l.shape[1]] = l
    card4 = np.dstack([card, np.full((hh, w), 255, np.float32)])
    a = lab[:, :, 3:4] / 255
    card4 = card4 * (1 - a) + lab * a
    # 圆角遮罩
    am = np.zeros((hh, w), np.float32)
    cv2.rectangle(am, (rr, 0), (w - rr - 1, hh - 1), 1, -1)
    cv2.rectangle(am, (0, rr), (w - 1, hh - rr - 1), 1, -1)
    for (mx, my) in [(rr, rr), (w - rr - 1, rr), (rr, hh - rr - 1), (w - rr - 1, hh - rr - 1)]:
        cv2.circle(am, (mx, my), rr, 1, -1)
    card4[:, :, 3] *= cv2.GaussianBlur(am, (5, 5), 0)
    return cv2.resize(card4, (w // 2, hh // 2), interpolation=cv2.INTER_AREA)

def cards(ctx, t, clip):
    img = vgrad(np.array([18, 12, 9], np.float32), np.array(clip.get("bg", [56, 22, 26]), np.float32), ctx.w, ctx.h)
    img = vignette(img, 0.4)
    key = clip.get("_cardkeys")
    if key is None:
        clip["_cards"] = [_card(ctx, c["label"], c.get("icon", "doc"), c.get("size", 1.0)) for c in clip["cards"]]
        clip["_cardkeys"] = True
    tl = ctx.text(clip.get("title", ""), int(ctx.h * 0.088), stroke=3, pad=18)
    blit(img, tl, (ctx.w - tl.shape[1]) // 2, int(ctx.h * 0.17))
    n = len(clip["_cards"])
    for i, c in enumerate(clip["_cards"]):
        st = i * clip.get("stagger", 0.28)
        tt = clamp((t - st) / clip.get("in", 0.75))
        e = ease_curve(clip.get("ease", "outBack"))(tt)
        ch, cw = c.shape[:2]
        x = int(ctx.w / 2 - cw - 34 + i * (cw + 68))
        y = int(ctx.h * clip.get("y", 0.40) + lerp(170, 0, e))
        # 投影
        sh = np.zeros((ctx.h, ctx.w, 4), np.float32)
        sh[y + 30:y + ch + 30, x + 12:x + cw + 12, 3] = 150
        sh = cv2.GaussianBlur(sh, (0, 0), 24)
        img = img * (1 - sh[:, :, 3:4] / 255 * 0.75)
        blit(img, c, x, y, clamp(tt * 2.2))
        if tt > 0.72 and t < st + 1.85:
            q = clamp((t - st - 0.72) / 0.85)
            xs = int(lerp(x - 160, x + cw + 160, q))
            line = np.zeros((ctx.h, ctx.w), np.uint8)
            cv2.line(line, (xs, y + 12), (xs - 80, y + ch - 12), 90, 46)
            m2 = np.zeros((ctx.h, ctx.w), np.uint8)
            cv2.rectangle(m2, (x, y), (x + cw, y + ch), 1, -1)
            line = cv2.GaussianBlur(line, (0, 0), 20).astype(np.float32) / 255 * m2
            img = img + line[:, :, None] * np.array([120, 150, 180], np.float32) * 0.85
    return finish(np.clip(img, 0, 255), ctx, seed=int(t * 30), vig=0.3, grain_amt=0.009)

# ---------------- 5. 计数 / 进度 / 收口 ----------------

def counter(ctx, t, clip):
    img = vgrad(np.array([18, 12, 9], np.float32), np.array(clip.get("bg", [40, 18, 18]), np.float32), ctx.w, ctx.h)
    img = vignette(img, 0.45)
    dur = clip.get("count_dur", 2.0)
    p = clamp(t / dur)
    v = int(round(lerp(clip.get("from", 30), clip.get("to", 0), ease_io(p))))
    num = ctx.text(f"{v}", int(ctx.h * 0.176), stroke=5, pad=20)
    unit = ctx.text(clip.get("unit", ""), int(ctx.h * 0.072), stroke=3, pad=16)
    total = num.shape[1] + unit.shape[1] + 24
    x0 = (ctx.w - total) // 2
    blit(img, num, x0, int(ctx.h * 0.28))
    blit(img, unit, x0 + num.shape[1] + 24, int(ctx.h * 0.28) + num.shape[0] - unit.shape[0] - 50)
    bw, bh = int(ctx.w * 0.49), 18
    bx, by = (ctx.w - bw) // 2, int(ctx.h * 0.612)
    img8 = np.clip(img, 0, 255).astype(np.uint8)
    cv2.rectangle(img8, (bx - 2, by - 2), (bx + bw + 2, by + bh + 2), (58, 58, 58), -1, cv2.LINE_AA)
    cv2.rectangle(img8, (bx, by), (bx + int(bw * p), by + bh), (240, 190, 90), -1, cv2.LINE_AA)
    img = img8.astype(np.float32)
    if t > dur:
        q = ease_back(clamp((t - dur) / 0.45))
        cx, cy = ctx.w // 2, int(ctx.h * 0.732)
        pts = np.array([[cx - 70, cy + 4], [cx - 20, cy + 54], [cx + 74, cy - 62]], np.int32)
        pts = ((pts - [cx, cy]) * q + [cx, cy]).astype(np.int32)
        cv2.polylines(img8, [pts], False, (110, 225, 140), 12, cv2.LINE_AA)
        rng = np.random.default_rng(7)
        for k in range(28):
            a = rng.random() * 2 * math.pi
            r = lerp(0, 270, ease_out(clamp((t - dur) / 0.9)))
            px, py = int(cx + math.cos(a) * r), int(cy + math.sin(a) * r)
            if 0 <= px < ctx.w and 0 <= py < ctx.h:
                rad = max(1, int(4 * (1 - clamp((t - dur) / 0.9))))
                cv2.circle(img8, (px, py), rad, (140, 200, 255), -1, cv2.LINE_AA)
        img = img8.astype(np.float32)
    return finish(img, ctx, seed=int(t * 30), vig=0.3, grain_amt=0.008)

# ---------------- 6. 柱状图生长（新增效果） ----------------

from .editorial import chart

# ---------------- 7. 遮罩擦除转场（新增效果） ----------------

def wipe(ctx, t, clip):
    src, _ = ctx.img(clip["src"])
    im = cover(src, ctx.w, ctx.h)
    im = im * 0.94
    p = ease_io(clamp(t / clip.get("wipe_dur", 1.0)))
    edge = int(lerp(-ctx.w * 0.2, ctx.w * 1.2, p))
    xx = np.arange(ctx.w).astype(np.float32)[None, :]
    feather = clip.get("feather", 220)
    m = np.clip((xx - (edge - feather)) / feather, 0, 1)
    if clip.get("dir", "out") == "in":
        m = 1.0 - m
    m = m * np.ones((ctx.h, 1), np.float32)
    img = vgrad(DEEP, [30, 18, 14], ctx.w, ctx.h)
    img = img * (1 - m[:, :, None]) + im * m[:, :, None]
    # 边缘亮带
    band = np.exp(-((xx - edge) ** 2) / (2 * 40 ** 2)) * np.ones((ctx.h, 1), np.float32)
    img = img + band[:, :, None] * np.array([90, 110, 140], np.float32)
    return finish(np.clip(img, 0, 255), ctx, seed=int(t * 30), vig=0.4)

# ---------------- 8. 文字逐字打出（新增效果） ----------------

def typing(ctx, t, clip):
    img = vgrad(np.array([16, 12, 10], np.float32), np.array([30, 20, 16], np.float32), ctx.w, ctx.h)
    img = vignette(img, 0.4)
    text = clip.get("text", "")
    n = min(len(text), int(clamp(t / clip.get("cps", 0.09), 0, len(text))))
    shown = text[:n]
    l = ctx.text(shown + ("▌" if (n < len(text) or int(t * 2) % 2 == 0) else ""),
                 int(ctx.h * 0.062), stroke=3, pad=18)
    blit(img, l, int(ctx.w * 0.08), int(ctx.h * 0.40))
    return finish(img, ctx, seed=int(t * 30), vig=0.3)

# ---------------- 9. b-roll 推镜（新增效果） ----------------

def kenburns(ctx, t, clip):
    src, _ = ctx.img(clip["src"])
    z = lerp(clip.get("z0", 1.05), clip.get("z1", 1.18), ease_io(clamp(t / clip.get("dur", 5))))
    im = zoom_center(cover(src, ctx.w, ctx.h), z)
    im = im.copy(); im[:, :, 2] *= 1.05; im[:, :, 0] *= 0.93
    return finish(im, ctx, seed=int(t * 30), vig=0.4)

EFFECTS = {
    "text3d": text3d, "glitch": glitch, "panel": panel, "cards": cards,
    "counter": counter, "chart": chart, "wipe": wipe, "typing": typing,
    "kenburns": kenburns,
}

# ---------------- 10. 界面交互演示：光标 / hover / 点击涟漪 / 按压 ----------------

def _draw_cursor(img, x, y, scale=2.4, alpha=1.0):
    pts = np.array([[0, 0], [0, 14], [4, 11], [7, 17], [9, 16], [6, 10], [11, 10]], np.float64) * scale
    pts = (pts + [x, y]).astype(np.int32)
    cv2.polylines(img, [pts], True, (255, 255, 255), 4, cv2.LINE_AA)
    cv2.fillPoly(img, [pts], (24, 24, 26))
    cv2.polylines(img, [pts], True, (255, 255, 255), 2, cv2.LINE_AA)

def demo_click(ctx, t, clip):
    img = vgrad(np.array([16, 11, 9], np.float32), np.array(clip.get("bg", [54, 26, 22]), np.float32), ctx.w, ctx.h)
    src_full, _ = ctx.img(clip["src"])
    oh, ow = src_full.shape[:2]
    crop_h = clip.get("crop_h", 1.0)
    crop_w = clip.get("crop_w", 1.0)
    if crop_h < 1.0:
        y0 = int((oh - oh * crop_h) * clip.get("crop_y", 0.5))
    else:
        y0 = 0
    if crop_w < 1.0:
        x0 = int((ow - ow * crop_w) * clip.get("crop_x", 0.5))
    else:
        x0 = 0
    src = src_full[y0:y0 + int(oh * crop_h), x0:x0 + int(ow * crop_w)]
    hh, ww = src.shape[:2]
    cx, cy = ctx.w / 2, ctx.h * clip.get("y", 0.50)
    yaw = math.radians(lerp(clip.get("yaw_from", -10), clip.get("yaw_to", -3), ease_out(clamp(t / 1.0))))
    scale = clip.get("scale", 1.02)
    halfw = ww * clip.get("width", 0.33) * scale        # 0.33 = 保持素材原始宽高比
    dep = math.sin(yaw) * halfw * 0.30
    quad = [[cx - halfw + dep, cy - hh * 0.33 * scale],
            [cx + halfw + dep * 1.05, cy - hh * 0.31 * scale],
            [cx + halfw + dep * 1.05, cy + hh * 0.33 * scale],
            [cx - halfw + dep, cy + hh * 0.35 * scale]]
    wb, m, M = _warp(src, quad, ctx)
    sh = cv2.GaussianBlur(m, (0, 0), 34); sh = np.roll(sh, 44, axis=0); sh = np.roll(sh, 14, axis=1)
    img = img * (1 - 0.55 * sh[:, :, None])
    img = img * (1 - m[:, :, None]) + wb * m[:, :, None]
    edge = cv2.Canny((m * 255).astype(np.uint8), 40, 120)
    img[cv2.dilate(edge, np.ones((2, 2), np.uint8)) > 0] = np.array([240, 240, 240], np.float32)

    # 按钮热点（源图归一化坐标，crop 后换算到裁剪图内）
    hx, hy = clip.get("hotspot", [0.886, 0.615])
    hx_px, hy_px = hx * ow - x0, hy * oh - y0
    bx, by = _pt(M, hx_px, hy_px)

    img8 = np.clip(img, 0, 255).astype(np.uint8)
    ov = np.zeros_like(img8)                     # 光效层（加法混合）
    alpha = np.zeros((ctx.h, ctx.w), np.float32)  # 光标层（覆盖混合）

    move_dur = clip.get("move_dur", 1.2)
    start = clip.get("move_start", 0.45)
    click_t = clip.get("click_at", 2.2)
    p = clamp((t - start) / move_dur)
    e = ease_io(p)
    sx, sy = clip.get("cursor_from", [0.52, 1.02])
    sxp, syp = _pt(M, sx * ww, sy * hh)
    # 弧线轨迹
    mx, my = (sxp + bx) / 2 + 90, (syp + by) / 2 - 60
    q = 1 - e
    cxr = q * q * sxp + 2 * q * e * mx + e * e * bx
    cyr = q * q * syp + 2 * q * e * my + e * e * by
    arrived = p >= 1

    # hover 高亮
    if arrived and t < click_t + 0.1:
        pulse = 0.4 + 0.18 * math.sin((t - start - move_dur) * 9)
        cv2.circle(ov, (int(bx), int(by)), 56, (255, 190, 90), 3, cv2.LINE_AA)
        cv2.circle(ov, (int(bx), int(by)), int(62 + 4 * math.sin(t * 9)), (200, 150, 80), 2, cv2.LINE_AA)
        cv2.circle(alpha, (int(bx), int(by)), 66, pulse, -1)

    # 点击涟漪
    ripples = clip.get("ripples", 3)
    for i in range(ripples):
        age = t - (click_t + i * 0.13)
        if 0 < age < 0.85:
            r = int(14 + age * 130)
            a = (1 - age / 0.85) ** 1.6
            cv2.circle(ov, (int(bx), int(by)), r, (255, 235, 200), 4, cv2.LINE_AA)
            cv2.circle(alpha, (int(bx), int(by)), r, a * 0.45, 5)

    # 按压白闪
    if abs(t - click_t) < 0.09:
        k = 1 - abs(t - click_t) / 0.09
        cv2.circle(ov, (int(bx), int(by)), 52, (255, 255, 255), -1)
        alpha = np.maximum(alpha, 0)
        img8 = cv2.addWeighted(img8, 1 - 0.25 * k, np.full_like(img8, 255), 0.25 * k, 0)

    # 光标 + 拖影
    if t > start:
        for k, dt in enumerate((0.0, 0.12, 0.24)):
            tp = clamp((t - dt - start) / move_dur)
            ee = ease_io(tp); qq = 1 - ee
            gx = qq * qq * sxp + 2 * qq * ee * mx + ee * ee * bx
            gy = qq * qq * syp + 2 * qq * ee * my + ee * ee * by
            if k == 0:
                _draw_cursor(img8, gx, gy, 2.4)

    ov = cv2.GaussianBlur(ov, (0, 0), 3)
    img8 = cv2.add(img8, ov)
    a3 = np.clip(alpha, 0, 1)[:, :, None]
    img8 = (img8 * (1 - a3) + np.array([255, 235, 190], np.float32) * a3).astype(np.uint8)
    return finish(img8.astype(np.float32), ctx, seed=int(t * 30), vig=0.32, grain_amt=0.008)

EFFECTS["demo_click"] = demo_click

# ---------------- 白底编辑风格（卡片 / 大字） ----------------
INK = (22, 34, 31)      # 墨绿 #16221F（PIL 用 RGB）
ACC = (179, 56, 44)     # 朱红 #B3382C
GREY = (118, 124, 122)  # 灰


def _cap(ctx, img, clip, t):
    """白底专用字幕：跟口播同一句，自动按逗号折成两行，底部居中。"""
    txt = clip.get("cap")
    if not txt:
        return img
    size = int(ctx.h * clip.get("cap_size", 0.029))
    maxw = int(ctx.w * 0.90)

    def lay(txt_, sz):
        return ctx.text(txt_, sz, fill=INK, stroke=0, pad=8)

    lines = [txt]
    for _ in range(6):
        one = lay(txt, size)
        if one.shape[1] <= maxw:
            lines = [one]
            break
        segs = [s for s in re.split(r"(?<=[，,、：:；;])", txt) if s.strip()]
        out, cur = [], ""
        for s in segs:
            cand = cur + s
            if not cur or lay(cand, size).shape[1] <= maxw:
                cur = cand
            else:
                out.append(cur)
                cur = s
        if cur:
            out.append(cur)
        if len(out) <= 2 and all(lay(o, size).shape[1] <= maxw for o in out):
            lines = [lay(o, size) for o in out]
            break
        size = int(size * 0.93)

    a = ease_out(clamp(t / 0.6))
    gap = int(ctx.h * 0.006)
    block_h = sum(l.shape[0] for l in lines) + gap * (len(lines) - 1)
    bottom = int(ctx.h * clip.get("cap_y", 0.945))
    y0 = bottom - block_h
    # 字幕上方一道短朱红线
    lw = int(ctx.w * 0.05)
    yy = max(0, y0 - int(ctx.h * 0.018))
    th = max(2, int(ctx.h * 0.0016))
    seg = img[yy:yy + th, (ctx.w - lw) // 2:(ctx.w + lw) // 2]
    seg[:] = seg * (1 - a) + np.array([44, 56, 179], np.float32) * a
    for l in lines:
        blit(img, l, (ctx.w - l.shape[1]) // 2, y0, alpha=a)
        y0 += l.shape[0] + gap
    return img


def _paper(ctx, clip):
    """暖白纸面，上浅下带一点米色，不抢画面"""
    top = np.array(clip.get("paper_top", [246, 250, 252]), np.float32)   # BGR
    bot = np.array(clip.get("paper_bot", [225, 234, 238]), np.float32)
    return vgrad(top, bot, ctx.w, ctx.h)


def white_card(ctx, t, clip):
    """白底卡片：暖白纸面 + 卡片投影 + 入场微升 + 全程缓推。适合把成品图卡直接当镜头用。"""
    img = _paper(ctx, clip)
    src, _a = ctx.img(clip["src"])
    asp = clip.get("crop_aspect")          # 裁剪成指定宽高比（横图铺满竖屏更饱满）
    if asp:
        h0, w0 = src.shape[:2]
        cur = w0 / float(h0)
        if cur > asp:                      # 太宽 → 裁宽
            nw = int(h0 * asp)
            x0 = (w0 - nw) // 2
            src = src[:, x0:x0 + nw]
        elif cur < asp:                    # 太高 → 裁高
            nh = int(w0 / asp)
            y0 = (h0 - nh) // 2
            src = src[y0:y0 + nh, :]
    maxw = int(ctx.w * clip.get("card_w", 0.86))
    maxh = int(ctx.h * clip.get("card_h", 0.66))
    s0 = min(maxw / src.shape[1], maxh / src.shape[0])
    dur = max(clip.get("dur", 3.0), 0.01)
    a = ease_out(clamp(t / clip.get("in", 0.55)))
    z = s0 * lerp(1.05, 1.0, a) * lerp(1.0, clip.get("zoom", 1.05), clamp(t / dur))
    tw, th = int(src.shape[1] * z), int(src.shape[0] * z)
    card = cv2.resize(src, (tw, th), interpolation=cv2.INTER_AREA)
    cx = (ctx.w - tw) // 2
    cy = int(ctx.h * clip.get("cy", 0.44)) - th // 2 + int(lerp(30, 0, a))

    # 投影：卡片轮廓模糊后压暗纸面
    m = np.zeros((ctx.h + 2, ctx.w + 2), np.float32)
    y0, y1 = max(0, cy + 10), min(ctx.h + 2, cy + 10 + th)
    x0, x1 = max(0, cx), min(ctx.w + 2, cx + tw)
    if y1 > y0 and x1 > x0:
        m[y0:y1, x0:x1] = 1.0
        m = cv2.GaussianBlur(m, (0, 0), max(12, int(ctx.h * 0.018)))
        img = img * (1 - m[:ctx.h, :ctx.w][:, :, None] * 0.22)

    if 0 <= cy and cy + th <= ctx.h:
        img[cy:cy + th, cx:cx + tw] = card
        cv2.rectangle(img, (cx - 1, cy - 1), (cx + tw, cy + th), (225, 220, 209), 1)
    img = _cap(ctx, img, clip, t)
    return finish(img, ctx, seed=int(t * 30), vig=0.0, grain_amt=0.006)


def white_text(ctx, t, clip):
    """白底大字：按 lines 逐行错峰上浮淡入，可混排标题/朱红强调/灰色小注。

    lines: [{"t": "保险公司", "size": 0.085, "c": "ink|acc|grey", "gap": 0.012}]
    """
    img = _paper(ctx, clip)
    y = int(ctx.h * clip.get("y0", 0.28))
    stag = clip.get("stag", 0.16)
    x0 = int(ctx.w * clip.get("x", 0.085))
    for i, ln in enumerate(clip.get("lines", [])):
        size = int(ctx.h * ln.get("size", 0.075))
        color = ACC if ln.get("c") == "acc" else (GREY if ln.get("c") == "grey" else INK)
        lay = ctx.text(ln["t"], size, fill=tuple(int(v) for v in color), stroke=0, pad=8)
        for _ in range(8):
            if lay.shape[1] <= int(ctx.w * 0.88):
                break
            size = int(size * 0.92)
            lay = ctx.text(ln["t"], size, fill=tuple(int(v) for v in color), stroke=0, pad=8)
        a = ease_out(clamp((t - i * stag) / 0.55))
        blit(img, lay, x0, y + int(24 * (1 - a)), alpha=a)
        y += lay.shape[0] + int(ctx.h * ln.get("gap", 0.010))
    img = _cap(ctx, img, clip, t)
    img = img * np.array(clip.get("dim", [1.0, 1.0, 1.0]), np.float32)
    return finish(img, ctx, seed=int(t * 30), vig=0.0, grain_amt=0.006)


EFFECTS["white_card"] = white_card
EFFECTS["white_text"] = white_text


# ---------------- 开场专用：扫描虚线 / 砸字 ----------------

def _dashed_hline(img, y, color, thick=3, dash=26, gap=14, alpha=1.0):
    y = int(y)
    if y < 0 or y >= img.shape[0]:
        return
    h = max(1, thick)
    x = 0
    while x < img.shape[1]:
        x2 = min(img.shape[1], x + dash)
        seg = img[y:y + h, x:x2]
        seg[:] = seg * (1 - alpha) + np.array(color, np.float32) * alpha
        x = x2 + gap


def scan_text(ctx, t, clip):
    """纸上日出。线托起排字，越过字顶后，在朱砂圆的负形中停住。"""
    img = _paper(ctx, clip)
    w, h = ctx.w, ctx.h
    u = min(w, h)
    from .dynamics import spring
    style = clip.get("direction", "press")
    red = {"signal": (150, 90, 0), "play": (190, 51, 93)}.get(style, ACC[::-1])
    damping = {"play": .50, "signal": .91}.get(style, .7)
    satellite = (22, 108, 237) if style == "play" else red
    phase = clamp(t / max(0.01, clip.get("dur", 2.0)))
    guide = ease_io(clamp(phase / .53))
    guide_y = lerp(.785*h, min(.49, max(.16, clip.get("y_end", .30))) * h, guide)
    axis = min(.49, max(.16, clip.get("y_end", .30))) * h
    lines = clip.get("lines", [])
    gap = .025 * u
    # 先排好终态，再为每行的位移留出独立空间。按比例处理窄屏与密集文字。
    top, bottom = axis + .059*u, .755*h
    stack = []
    for ln in lines:
        size = max(9, round(h * ln.get("size", .10)))
        color = {"acc": red[::-1], "grey": GREY}.get(ln.get("c"), INK)
        limit = .86*w
        size = max(9, min(size, int(size*(limit-6)/max(1, ctx.font(size).getlength(ln["t"])))))
        layer = ctx.text(ln["t"], size, fill=color, stroke=0, pad=3)
        stack.append((ln, layer))
    free = bottom - top - gap*max(0, len(stack)-1)
    scale = min(1., free/max(1, sum(im.shape[0] for _, im in stack)))
    if scale <= 0:
        raise ValueError("扫描标题行数过多，请拆镜")
    heights = [max(1, int(im.shape[0]*scale)) for _, im in stack]
    cursor = top
    for i, (ln, layer) in enumerate(stack):
        hh = heights[i]
        ww = max(1, int(layer.shape[1]*scale))
        if ww > .89*w or hh < 8:
            raise ValueError("扫描标题过密，请拆镜")
        if scale < 1:
            layer = cv2.resize(layer, (ww, hh), interpolation=cv2.INTER_AREA)
        x = (w-ww)/2+w*clip.get("dx", 0) if ln.get("align", "center") == "center" else w*clip.get("x", .085)
        x = round(max(.05*w, min(x, .95*w-ww)))
        ceiling = bottom - sum(heights[i:]) - gap*(len(stack)-1-i)
        y = min(ceiling, max(cursor, ln.get("y", .44)*h))
        cursor = y + hh + gap
        # 下排起步稍迟，相邻行的间隙只会扩大。
        # Each row is released only after the printing rule has cleared its top.
        threshold = clamp((.785*h-y+.012*u)/(.785*h-axis))
        # Invert the smoothstep ramp by bisection, independent of frame rate.
        lo, hi = 0., 1.
        for _ in range(12):
            mid = (lo+hi)*.5
            if ease_io(mid)<threshold:lo=mid
            else:hi=mid
        beat = clamp((phase-.53*hi)/.38)
        travel = min(.029*u,gap*.78)
        y += travel*(1-spring(beat,damping=damping))
        if beat>0:
            blit(img,layer,x,round(y),ease_io(clamp(beat*3.2)))
    # 在字行上方收成一道留白的印痕，轮廓只在纸面上绘制。
    rise = clamp((phase-.50)/.42)
    radius = max(1, round(.086*u*spring(rise, damping=damping)))
    cy = round(axis-.063*u*ease_out(rise))
    cx = w//2
    if rise > 0:
        cv2.circle(img, (cx, cy), radius, red, -1, cv2.LINE_AA)
    y = round(guide_y)
    half = round(w*(.035+.39*ease_out(clamp(phase/.21))-.215*ease_io(clamp((phase-.62)/.32))))
    split = round(radius*1.15)
    thick = max(1, round(.004*u))
    for sign in (-1, 1):
        cv2.line(img, (cx+sign*split, y), (cx+sign*half, y), red, thick, cv2.LINE_AA)
    # Counterweights move along the rule, echoing the dot at the next cut.
    for sign in (-1,1):
        if style=="signal":
            for k in range(6):
                xx=cx+sign*round(half-k*.013*u)
                if abs(xx-cx)>split:
                    cv2.line(img,(xx,y),(xx,y-round((.02 if k==0 else .009)*u)),red,thick,cv2.LINE_AA)
        elif style=="play":
            bounce = math.sin(math.pi*rise)**2
            cv2.circle(img,(cx+sign*half,y-round(.037*u*bounce)),
                       max(1,round(.019*u*guide)),satellite,-1,cv2.LINE_AA)
    if radius > 1 and rise > 0:
        cv2.line(img, (cx-radius, y), (cx+radius, y), (238,246,249), thick, cv2.LINE_AA)
    return finish(_cap(ctx, img, clip, t), ctx, seed=17, vig=0.0, grain_amt=.006)


def slam_text(ctx, t, clip):
    """承接上镜日轮。圆先收窄，再压成承托标题的实线。"""
    img = _paper(ctx, clip)
    w, h = ctx.w, ctx.h
    u = min(w, h)
    from .dynamics import spring
    style = clip.get("direction", "press")
    red = {"signal": (150, 90, 0), "play": (190, 51, 93)}.get(style, ACC[::-1])
    damping = {"play": .50, "signal": .91}.get(style, .7)
    satellite = (22, 108, 237) if style == "play" else red
    phase = clamp(t / min(1.24, max(.01, .76*clip.get("dur", 2.0))))
    txt = clip.get("text", "")
    size = max(9, round(h*clip.get("size", .13)))
    initial = min(1.6, max(.4, clip.get("from_scale", 1.18)))
    margin = max(initial, 1.08)
    size = max(9, min(size, int(size*(.88*w/margin-6)/max(1, ctx.font(size).getlength(txt))), int(.49*h/margin)))
    color = red[::-1] if clip.get("c") == "acc" else INK
    lay = ctx.text(txt, size, fill=color, stroke=0, pad=3)
    if lay.shape[1]*margin > .94*w:
        raise ValueError("落印标题过密，请拆镜")
    cy = min(.735*h-lay.shape[0]*margin/2, max(.075*h+lay.shape[0]*margin/2, h*clip.get("y", .5)))
    base = cy + lay.shape[0]*.5 + .039*u
    cx = w//2
    # 横线向心收缩，蓄力之后下坠，冲量转移到横向。
    gather = ease_io(clamp(phase/.21))
    fall = clamp((phase-.13)/.29)
    spread = clamp((phase-.42)/.49)
    radius = .086*u
    y = lerp(.30*h-.063*u-.023*u*gather, base, fall**2)
    if gather < 1:
        for sign in (-1, 1):
            cv2.line(img, (round(cx+sign*.21*w*(1-gather)), round(.30*h)),
                     (cx, round(.30*h)), red, max(1, round(.004*u)), cv2.LINE_AA)
    length = min(.84, max(0., clip.get("bar", .46))) * w/2
    half = lerp(radius*(1-.52*fall), length, spring(spread,damping=damping))
    ry = lerp(radius*(1-.35*fall), .006*u, ease_out(clamp(spread*2.8)))
    if half >= 1:
        cv2.ellipse(img, (cx,round(y)), (round(half),max(1,round(ry))), 0,0,360,red,-1,cv2.LINE_AA)
        if phase < .13:
            cv2.line(img, (round(cx-radius), round(.30*h)), (round(cx+radius), round(.30*h)),
                     (238,246,249), max(1, round(.004*u)), cv2.LINE_AA)
    # Impact travels into the end stops; keep the letterforms above the rule.
    for sign in (-1,1):
        if style=="play":
            x = lerp(.21*w, .115*u, gather) if phase<.21 else lerp(.115*u,length,.98*spring(spread,damping=damping))
            yy = lerp(.30*h,base,fall**2)+.04*u*math.sin(math.pi*spread)**2
            cv2.circle(img,(cx+sign*round(x),round(yy)),max(1,round(.019*u)),satellite,-1,cv2.LINE_AA)
        if style=="signal":
            for k in range(6):
                d = .21*w*(1-gather) +length*ease_io(clamp((spread-.04*k)/.71))-k*.013*u
                if d<0:continue
                xx=cx+sign*round(d)
                yy=round(lerp(.30*h,base,fall**2))
                cv2.line(img,(xx,yy),(xx,yy-round((.02 if k==0 else .009)*u)),red,max(1,round(.004*u)),cv2.LINE_AA)
    land = clamp((phase-.45)/.48)
    if land > 0:
        s = lerp(initial, 1., spring(land,mass=1.22,damping=damping))
        im = cv2.resize(lay, None, fx=s, fy=s, interpolation=cv2.INTER_LINEAR)
        x = (w-im.shape[1])//2
        top = min(cy-im.shape[0]/2-.025*u*(1-ease_out(land)),base-.028*u-im.shape[0])
        blit(img, im, x, round(top), ease_io(clamp(land*2.3)))
    return finish(_cap(ctx, img, clip, t), ctx, seed=17, vig=0.0, grain_amt=.006)


EFFECTS["scan_text"] = scan_text
EFFECTS["slam_text"] = slam_text


def photo_band(ctx, t, clip):
    """真实照片横带：白底画册感，照片满宽、快进入、全程缓推，下面压大字。
    entry: up（上滑淡入）/ slam（放大回弹）/ none
    """
    img = _paper(ctx, clip)
    src, _ = ctx.img(clip["src"])
    w = int(ctx.w * clip.get("w", 0.92))
    h = int(w * src.shape[0] / float(src.shape[1]))
    cap_h = int(ctx.h * clip.get("hmax", 0.60))
    if h > cap_h:
        k = cap_h / float(h)
        src = src[int(src.shape[0] * (1 - k) / 2):int(src.shape[0] * (1 + k) / 2)]
        h = cap_h
    ph = cv2.resize(src, (w, h), interpolation=cv2.INTER_AREA)

    dur = max(clip.get("dur", 3.0), 0.01)
    z = 1.0 + clip.get("zoom", 0.05) * ease_io(clamp(t / dur * 1.1))
    entry = clip.get("entry", "up")
    dy = 0
    sc = z
    ap = 1.0
    if entry == "up":
        q = ease_out(clamp(t / 0.42))
        dy = int(ctx.h * 0.05 * (1 - q))
        ap = ease_out(clamp(t / 0.22))
    elif entry == "slam":
        q = ease_curve("outBack")(clamp(t / 0.40))
        sc = z * lerp(1.14, 1.0, q)
        ap = clamp(t / 0.12)

    nw, nh = int(ph.shape[1] * sc), int(ph.shape[0] * sc)
    im = cv2.resize(ph, (nw, nh), interpolation=cv2.INTER_LINEAR)
    x = (ctx.w - nw) // 2
    cy = int(ctx.h * clip.get("cy", 0.38))
    y = cy - nh // 2 + dy

    # 投影
    sh = np.zeros((ctx.h, ctx.w), np.float32)
    cv2.rectangle(sh, (x + 6, y + 10), (x + nw + 6, y + nh + 10), 1, -1)
    sh = cv2.GaussianBlur(sh, (0, 0), max(10, int(ctx.h * 0.012)))[:, :, None]
    img = img - sh * np.array([26, 28, 30], np.float32) * 0.55 * ap

    # 底部渐变压暗（给字幕留可读性）
    if clip.get("scrim", 0) > 0:
        fraction=clamp(float(clip["scrim"]))
        grad=np.clip((np.linspace(0,1,nh)-(1-fraction))/max(fraction,1e-6),0,1)
        im=im*(1-.55*grad**1.6).astype(np.float32)[:,None,None]
    layer=np.dstack((im,np.full((nh,nw),255,np.float32)))
    blit(img, layer, x, y, alpha=ap)

    # 文字
    yy_ = clip.get("y0", 0.70)
    for i, ln in enumerate(clip.get("lines", [])):
        size = int(ctx.h * ln.get("size", 0.07))
        color = ACC if ln.get("c") == "acc" else (GREY if ln.get("c") == "grey" else INK)
        lay = ctx.text(ln["t"], size, fill=color, stroke=0, pad=8)
        for _ in range(8):
            if lay.shape[1] <= int(ctx.w * 0.88):
                break
            size = int(size * 0.92)
            lay = ctx.text(ln["t"], size, fill=color, stroke=0, pad=8)
        a = ease_out(clamp((t - clip.get("stag", 0.18) * i) / 0.45))
        cx = (ctx.w - lay.shape[1]) // 2 if ln.get("align", "center") == "center" else int(ctx.w * 0.09)
        blit(img, lay, cx, int(ctx.h * yy_) + int(26 * (1 - a)), alpha=a)
        yy_ += (size / float(ctx.h)) * ln.get("lead", 1.28) + clip.get("gap", 0.012)

    img = _cap(ctx, img, clip, t)
    return finish(np.clip(img, 0, 255), ctx, seed=int(t * 30), vig=0.0, grain_amt=0.006)


EFFECTS["photo_band"] = photo_band


def white_number(ctx, t, clip):
    """白底大数字：滚动计数 + 朱红短基线生长 + 深色字幕。适合"只有 52 次"这类对撞数字。

    from/to 为真值，unit 写单位，cap 为底部说明；全程靠基线生长和字幕淡入保持微动。
    """
    img = _paper(ctx, clip)
    dur = clip.get("count_dur", 1.6)
    p = clamp(t / max(0.1, dur))
    v = int(round(lerp(clip.get("from", 100), clip.get("to", 0), ease_io(p))))
    num_lay = ctx.text(f"{v}", int(ctx.h * clip.get("num_size", 0.24)), fill=INK, stroke=0, pad=12)
    unit_txt = clip.get("unit", "")
    unit_lay = ctx.text(unit_txt, int(ctx.h * clip.get("unit_size", 0.055)), fill=GREY, stroke=0, pad=8) if unit_txt else None

    total = num_lay.shape[1] + (unit_lay.shape[1] + int(ctx.h * 0.014) if unit_lay is not None else 0)
    x0 = (ctx.w - total) // 2
    ny = int(ctx.h * clip.get("y", 0.36))
    a = ease_out(clamp(t / 0.45))
    blit(img, num_lay, x0, ny, alpha=a)
    if unit_lay is not None:
        blit(img, unit_lay, x0 + num_lay.shape[1] + int(ctx.h * 0.014),
             ny + num_lay.shape[0] - unit_lay.shape[0] - int(ctx.h * 0.030), alpha=a)

    # 朱红基线：从中间向两边生长，落定后保留轻微呼吸
    lw = int(ctx.w * clip.get("line_w", 0.085)) * (1 + 0.012 * math.sin(t * 2.1))
    yy = ny + num_lay.shape[0] + int(ctx.h * clip.get("line_gap", 0.055))
    grow = ease_out(clamp(t / 0.7))
    seg = int(lw * grow)
    img[yy:yy + max(3, int(ctx.h * 0.0022)), (ctx.w - seg) // 2:(ctx.w + seg) // 2] = np.array(ACC[::-1], np.float32)

    kicker = clip.get("kicker")
    if kicker:
        ksize = int(ctx.h * clip.get("kicker_size", 0.026))
        klay = ctx.text(kicker, ksize, fill=GREY, stroke=0, pad=8)
        blit(img, klay, (ctx.w - klay.shape[1]) // 2,
             ny - klay.shape[0] - int(ctx.h * clip.get("kicker_gap", 0.012)),
             alpha=ease_out(clamp(t / 0.5)))

    img = _cap(ctx, img, clip, t)
    return finish(img, ctx, seed=int(t * 30), vig=0.0, grain_amt=0.006)


EFFECTS["white_number"] = white_number

