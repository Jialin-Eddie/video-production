"""motionfx.core —— 渲染基础设施：画布、缓动、文字、混合、色彩、噪点、运动模糊"""
import os
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont

_FONT_CANDIDATES = [
    os.environ.get("MOTIONFX_FONT"),                                  # 环境变量优先
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc",           # Debian/Ubuntu
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/truetype/noto/NotoSansCJK-Black.ttc",
    "/System/Library/Fonts/PingFang.ttc",                              # macOS
    "C:/Windows/Fonts/msyhbd.ttc",                                     # Windows 微软雅黑 Bold
    "C:/Windows/Fonts/msyh.ttc",
    "C:/Windows/Fonts/simhei.ttf",
]

def resolve_font():
    """返回 (path, index)，找不到就给出明确报错"""
    from PIL import ImageFont
    for c in _FONT_CANDIDATES:
        if not c or not os.path.exists(c):
            continue
        for idx in (0, 1, 2):
            try:
                ImageFont.truetype(c, 40, index=idx)
                return c, idx
            except Exception:
                continue
    raise RuntimeError(
        "找不到中文字体。Linux: apt install fonts-noto-cjk; "
        "macOS: brew install --cask font-noto-sans-cjk; "
        "Windows: 安装微软雅黑或设置环境变量 MOTIONFX_FONT=<字体路径>")

FONT_PATH, FONT_INDEX = resolve_font()

def imread_safe(path):
    """兼容中文/非ASCII 路径"""
    try:
        return cv2.imdecode(np.fromfile(path, dtype=np.uint8), cv2.IMREAD_UNCHANGED)
    except Exception:
        return None

def imwrite_safe(path, img, quality=95):
    ok, buf = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, quality])
    if not ok:
        raise IOError(f"encode failed: {path}")
    buf.tofile(path)
    return True

GOLD = (110, 168, 198)        # BGR #C6A86E
DEEP = (18, 12, 10)           # BGR #0A0C12


class Ctx:
    def __init__(self, w=1920, h=1080, fps=30, base="."):
        self.w, self.h, self.fps, self.base = w, h, fps, base
        self.base_parent = os.path.dirname(os.path.abspath(base))
        self._imgs = {}
        self._fonts = {}
        self._texts = {}

    def font(self, size):
        if size not in self._fonts:
            self._fonts[size] = ImageFont.truetype(FONT_PATH, size, index=FONT_INDEX)
        return self._fonts[size]

    def img(self, path):
        if path not in self._imgs:
            if path.startswith("lib:"):
                p = self._library_path(path[4:])
            elif os.path.isabs(path):
                p = path
            else:
                p = os.path.join(self.base, path)
                if not os.path.exists(p):
                    p = os.path.join(self.base_parent, path)
            im = imread_safe(p)
            if im is None:
                raise FileNotFoundError(p)
            if im.ndim == 3 and im.shape[2] == 4:
                self._imgs[path] = (im[:, :, :3].astype(np.float32), im[:, :, 3].astype(np.float32) / 255)
            else:
                self._imgs[path] = (im.astype(np.float32), None)
        return self._imgs[path]

    @staticmethod
    def _library_path(item_id):
        """lib:<id> 始终按 skill 自带的素材库解析，与 spec 放在哪无关。"""
        import json
        root = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "library")
        index = os.path.join(root, "index.json")
        if not os.path.exists(index):
            raise FileNotFoundError(f"素材库索引缺失：{index}")
        with open(index, "r", encoding="utf-8") as f:
            items = json.load(f).get("items", [])
        for it in items:
            if it.get("id") == item_id:
                return os.path.join(root, it["file"])
        raise FileNotFoundError(f"素材库里没有 lib:{item_id}（{index}）")

    def text(self, txt, size, fill=(255, 255, 255), stroke=4, stroke_fill=(0, 0, 0), pad=20):
        key = (txt, size, fill, stroke, pad)
        if key in self._texts:
            return self._texts[key]
        f = self.font(size)
        tmp = Image.new("RGBA", (10, 10))
        d = ImageDraw.Draw(tmp)
        box = d.textbbox((0, 0), txt, font=f, stroke_width=stroke)
        w, h = box[2] - box[0] + pad * 2, box[3] - box[1] + pad * 2
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.text((pad - box[0], pad - box[1]), txt, font=f, fill=fill + (255,),
               stroke_width=stroke, stroke_fill=stroke_fill + (255,))
        out = np.array(im)[:, :, [2, 1, 0, 3]].astype(np.float32)
        self._texts[key] = out
        return out


def ease_out(t): return 1 - (1 - max(0.0, min(1.0, t))) ** 3
def ease_io(t):
    t = max(0.0, min(1.0, t)); return 3 * t * t - 2 * t * t * t
def ease_back(t, s=1.70158):
    t = max(0.0, min(1.0, t)) - 1; return 1 + (s + 1) * t ** 3 + s * t ** 2
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def lerp(a, b, t): return a + (b - a) * t


def cover(im, w, h):
    ih, iw = im.shape[:2]
    s = max(w / iw, h / ih)
    im = cv2.resize(im, (int(iw * s) + 1, int(ih * s) + 1), interpolation=cv2.INTER_AREA)
    y0, x0 = (im.shape[0] - h) // 2, (im.shape[1] - w) // 2
    return im[y0:y0 + h, x0:x0 + w]


def vgrad(top, bot, w, h):
    t = np.array(top, np.float32); b = np.array(bot, np.float32)
    k = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
    return (t * (1 - k) + b * k) * np.ones((h, w, 1), np.float32)


def vignette(img, amt=0.5):
    h, w = img.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2)
    return img * np.clip(1 - amt * d ** 2.2, 0, 1)[:, :, None]


def grain(img, amt=0.012, seed=0):
    rng = np.random.default_rng(seed)
    n = rng.normal(0, 255 * amt, img.shape[:2]).astype(np.float32)[:, :, None]
    return img + n


def blit(dst, layer, x, y, alpha=1.0):
    h, w = layer.shape[:2]
    x, y = int(x), int(y)
    sx0, sy0 = max(0, -x), max(0, -y)
    dx0, dy0 = max(0, x), max(0, y)
    ww = min(w - sx0, dst.shape[1] - dx0); hh = min(h - sy0, dst.shape[0] - dy0)
    if ww <= 0 or hh <= 0: return
    a = layer[sy0:sy0 + hh, sx0:sx0 + ww, 3:4] / 255 * alpha
    dst[dy0:dy0 + hh, dx0:dx0 + ww] = dst[dy0:dy0 + hh, dx0:dx0 + ww] * (1 - a) + layer[sy0:sy0 + hh, sx0:sx0 + ww, :3] * a


def label_badge(ctx, img, clip, t):
    """左上角效果名徽标：编号 + 英文名 + 中文名 + 镜内进度线。
    clip: {"label": "01 / TEXT3D", "label_sub": "金属字入场 · 光扫", "dur": ...}
    只在 clip 带 label 时生效，其它 clip 完全不受影响。
    """
    name = clip.get("label")
    if not name:
        return img
    sub = clip.get("label_sub", "")
    f1 = int(ctx.h * 0.040)
    f2 = int(ctx.h * 0.027)
    t1 = ctx.text(name, f1, stroke=0, pad=4)
    t2 = ctx.text(sub, f2, fill=(198, 168, 110), stroke=0, pad=4) if sub else None
    pad = int(ctx.h * 0.020)
    gap = int(ctx.h * 0.008)
    tw = max(t1.shape[1], t2.shape[1] if t2 is not None else 0)
    th = t1.shape[0] + ((t2.shape[0] + gap) if t2 is not None else 0)
    w, h = tw + pad * 2, th + pad * 2

    pil = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(pil)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=int(ctx.h * 0.010), fill=(10, 12, 18, 208))
    d.rectangle([0, 0, max(3, int(ctx.w * 0.005)), h - 1], fill=(110, 168, 198, 255))
    panel = np.array(pil)[:, :, [2, 1, 0, 3]].astype(np.float32)

    a = ease_out(clamp(t / 0.40))
    x = int(ctx.w * 0.052) - int(56 * (1 - a))
    y = int(ctx.h * 0.068)
    blit(img, panel, x, y, alpha=a)
    blit(img, t1, x + pad, y + pad, alpha=a)
    if t2 is not None:
        blit(img, t2, x + pad, y + pad + t1.shape[0] + gap, alpha=a)
    # 镜内进度线
    pw = int((w - pad * 2) * clamp(t / max(clip.get("dur", 1.0), 0.01)))
    if pw > 2 and a > 0:
        y2 = y + h - max(3, int(pad * 0.45))
        hh = max(3, int(ctx.h * 0.004))
        seg = img[y2:y2 + hh, x + pad:x + pad + pw]
        seg[:] = seg * 0.45 + np.array([110, 168, 198], np.float32) * 0.55 * a
    return img


def subtitle(ctx, img, txt, y=None, size=None):
    """字幕。字号默认按画布高度 7.2%，但若整行超过画布宽度 92%，自动缩小到能放下。
    竖屏（1080×1920）下 7.2% 高度 = 138px，9 个字就会顶出画面，这里兜住。"""
    size = size or int(ctx.h * 0.072)
    l = ctx.text(txt, size, stroke=5, pad=26)
    lim = int(ctx.w * 0.92)
    for _ in range(6):
        if l.shape[1] <= lim or size <= 10:
            break
        size = max(10, int(size * 0.94))
        l = ctx.text(txt, size, stroke=5, pad=26)
    # 字幕按"块底边"定位：底边落在 93% 高度，保证任何字体行高都不出画
    y = (int(ctx.h * 0.93) - l.shape[0]) if y is None else y
    y = max(0, min(y, ctx.h - l.shape[0]))
    x = (ctx.w - l.shape[1]) // 2
    for off, a in ((6, 0.5), (2, 0.35)):
        sh = l.copy(); sh[:, :, :3] = 0; sh[:, :, 3] *= a
        blit(img, sh, x + 3, y + off)
    blit(img, l, x, y)


def chroma_shift(img, dx, dy=0):
    b, g, r = cv2.split(img)
    r2 = cv2.warpAffine(r, np.array([[1, 0, dx], [0, 1, dy]], np.float32),
                        (img.shape[1], img.shape[0]), borderMode=cv2.BORDER_REPLICATE)
    b2 = cv2.warpAffine(b, np.array([[1, 0, -dx], [0, 1, dy]], np.float32),
                        (img.shape[1], img.shape[0]), borderMode=cv2.BORDER_REPLICATE)
    return cv2.merge([b2, g, r2])


def scanlines(img, amt=0.3, period=4):
    k = np.where((np.arange(img.shape[0]) % period) < period // 2, 1 - amt, 1.0).astype(np.float32)[:, None, None]
    return img * k


def glitch_blocks(img, rng, strength, n=10):
    out = img.copy()
    H = img.shape[0]
    for _ in range(n):
        if rng.random() > strength: continue
        y = int(rng.integers(0, H - 40)); hh = int(rng.integers(8, 70))
        s = int(rng.integers(-int(120 * strength) - 2, int(120 * strength) + 2))
        out[y:y + hh] = np.roll(out[y:y + hh], s, axis=1)
    return out


def zoom_center(im, z):
    h, w = im.shape[:2]
    nw, nh = int(w / z), int(h / z)
    x0, y0 = (w - nw) // 2, (h - nh) // 2
    return cv2.resize(im[y0:y0 + nh, x0:x0 + nw], (w, h), interpolation=cv2.INTER_LINEAR)


def finish(img, ctx, seed=0, vig=0.45, grain_amt=0.012):
    img = vignette(img, vig)
    img = grain(img, grain_amt, seed)
    return np.clip(img, 0, 255)
