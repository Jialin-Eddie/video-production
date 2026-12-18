"""motionfx.render —— spec(json) → 逐帧 → mp4（含字幕、音效、编码）"""
import json, os, subprocess, sys, platform
import numpy as np, cv2
import multiprocessing as mp
from .core import Ctx, subtitle, label_badge, imwrite_safe
from .effects import EFFECTS
from .editorial import state, caption, feature, THEMES
import tempfile
from . import sfx as SFX

def clip_at(spec, t_global):
    """给定全片时间，返回 (clip, 镜内时间)。超出总长时停在最后一镜。"""
    acc = 0.0
    for clip in spec["clips"]:
        if t_global < acc + clip["dur"]:
            return clip, t_global - acc
        acc += clip["dur"]
    clip = spec["clips"][-1]
    return clip, t_global - (acc - clip["dur"])


def frame_image(ctx, spec, t_global):
    """渲染某一时刻的完整画面（含运动模糊、字幕、淡出）。确定性：只依赖 t。"""
    clip, t = clip_at(spec, t_global)
    explicit = "direction" in spec or "direction" in clip
    clip = state(clip,t)
    kind=clip["type"]
    if "theme" not in clip and "theme" in spec:clip["theme"]=spec["theme"]
    from .direction import choose, handoff
    from .editorial import palette
    clip.setdefault("direction",choose(spec))
    if clip["direction"] not in ("signal","press","play"):raise ValueError("invalid clip direction")
    if explicit:
        clip.setdefault("theme","dark" if clip["direction"]=="signal" else "light")
    designed=kind in ("typing","counter") and clip.get("theme") in THEMES
    fn = feature if designed else EFFECTS[kind]
    if designed and clip.get("style")!="plain":
        from .kinetic import plate as fn
    if kind=="cards" and len(clip["cards"])==2 and clip.get("theme") in THEMES and clip.get("style")!="plain":
        from .duet import cards as fn
        designed=True
    img = fn(ctx, t, clip)
    if clip.get("motion_blur"):
        # Causal shutter. Never mix states across an event or a cut.
        floor=max([0.0]+[ev['at'] for ev in clip.get('events',[]) if ev['at']<=t])
        img=img*.66
        for delay,weight in ((.22,.22),(.48,.12)):
            img+=fn(ctx,max(floor,t-delay/ctx.fps),clip)*weight
    if clip.get("label") and clip["type"]!="chart" and not designed:
        label_badge(ctx, img, clip, t)
    if clip.get("sub"):
        if designed or (kind=="chart" and clip.get("theme")!="classic"):
            caption(ctx,img,clip["sub"],clip.get("sub_size"),True,palette(clip)[1])
        else:caption(ctx,img,clip["sub"],clip.get("sub_size"),kind=="chart")
    if len(spec['clips'])>1 and (designed or kind=='chart') and clip.get('theme') in THEMES and clip.get('style')!='plain':
        handoff(img,ctx,spec,clip,t,t_global)
    if clip.get("fade_out"):
        img = img * min(1., max(0.0, 1 - (t - (clip["dur"] - 0.8)) / 0.8))
    return img


def _frame(args):
    """worker：渲染单帧并写盘（spawn 兼容，参数只有序列化友好的基础类型）"""
    i, frames_dir = args
    spec, ctx = _SPEC_G, _CTX_G
    img = frame_image(ctx, spec, i / ctx.fps)
    out = os.path.join(frames_dir, f"{i:04d}.jpg")
    imwrite_safe(out, np.clip(img, 0, 255).astype(np.uint8), 95)
    return i

_CTX_G = None
_SPEC_G = None

def _init_worker(spec_path, base, w, h, fps):
    """子进程自带上下文，兼容 Windows spawn"""
    global _CTX_G, _SPEC_G
    _SPEC_G = json.load(open(spec_path, encoding="utf-8"))
    _CTX_G = Ctx(w, h, fps, base=base)
    for clip in _SPEC_G["clips"]:
        if clip["type"] == "cards" and "direction" not in clip and "direction" not in _SPEC_G and clip.get("theme",_SPEC_G.get("theme")) not in THEMES:
            EFFECTS["cards"](_CTX_G, 0.0, clip)

def render(spec_path, out_mp4=None, workers=2, keep_frames=False):
    spec = json.load(open(spec_path, encoding="utf-8"))
    base = os.path.dirname(os.path.abspath(spec_path))
    w, h = spec.get("size", [1920, 1080]); fps = spec.get("fps", 30)
    ctx = Ctx(w, h, fps, base=base)
    # 预热卡片等重资产（父进程生成一次，fork 后共享）
    for clip in spec["clips"]:
        if clip["type"] == "cards" and "direction" not in clip and "direction" not in spec and clip.get("theme",spec.get("theme")) not in THEMES:
            EFFECTS["cards"](ctx, 0.0, clip)
    total_dur = sum(c["dur"] for c in spec["clips"])
    N = int(round(total_dur * fps))
    if not spec["clips"] or N<1 or w%2 or h%2 or min(w,h,fps)<=0:
        raise ValueError("需要有效时长、正帧率与偶数宽高")
    for c in spec["clips"]:
        if c["dur"]<=0 or c["type"] not in EFFECTS:raise ValueError("镜头时长或类型无效")
        prev=-1
        for event in c.get("events",[]):
            if not 0<=event["at"]<c["dur"] or event["at"]<prev or set(event)-{"at","sub","focus","compare","title"}:
                raise ValueError("事件必须按镜内时间排序且在镜头内，检查字段")
            prev=event["at"]
    frames_dir=tempfile.mkdtemp(prefix="motionfx-")
    try:
        print(f"[render] {N} frames @ {fps}fps, {w}x{h}, workers={workers}", flush=True)
        mpctx = mp.get_context("spawn" if platform.system() == "Windows" else "fork")
        with mpctx.Pool(workers, initializer=_init_worker,
                        initargs=(os.path.abspath(spec_path), base, w, h, fps)) as pool:
            for k, _ in enumerate(pool.imap_unordered(_frame, [(i, frames_dir) for i in range(N)], chunksize=8)):
                if k % 60 == 0: print(f"  {k}/{N}", flush=True)
    
        # 音效
        wav = os.path.join(frames_dir,"track.wav")
        if spec.get("audio", True):
            SFX.build(spec, wav, total_dur)
    
        out_mp4 = out_mp4 or os.path.join(base, spec.get("out", "out.mp4"))
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps),
               "-i", os.path.join(frames_dir, "%04d.jpg")]
        if spec.get("audio", True):
            cmd += ["-i", wav]
        cmd += ["-c:v", "libx264", "-crf", str(spec.get("crf", 18)), "-preset", "medium",
                "-pix_fmt", "yuv420p"]
        if spec.get("audio", True):
            cmd += ["-c:a", "aac", "-b:a", "192k", "-shortest"]
        cmd += [out_mp4]
        subprocess.run(cmd, check=True)
    finally:
        if keep_frames:print(frames_dir)
        else:
            import shutil
            shutil.rmtree(frames_dir,ignore_errors=True)
    print(f"[render] done -> {out_mp4}  {total_dur:.1f}s", flush=True)
    return out_mp4
