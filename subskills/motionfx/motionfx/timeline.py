"""motionfx.timeline —— 把 spec 展开成一条时间轴，做结构校验

用途：
  - 任何下游（批量、拆解、质检）不用自己累加 dur
  - 出片前把"时长太短、字幕太长、类型不存在"这类问题先拦住
"""
import json
import os

MAX_SUB = 48          # 单行字幕上限（按原片规格）
MIN_DUR = 0.6         # 短于这个的镜头观众读不完


class Timeline:
    def __init__(self, spec):
        self.spec = spec
        self.rows = []
        acc = 0.0
        for i, clip in enumerate(spec.get("clips", []), 1):
            d = float(clip.get("dur", 0))
            self.rows.append({
                "idx": i, "type": clip.get("type"), "start": round(acc, 3),
                "end": round(acc + d, 3), "dur": round(d, 3),
                "sub": clip.get("sub", ""), "src": clip.get("src", ""),
            })
            acc += d
        self.total = round(acc, 3)

    def validate(self):
        issues = []
        if not self.rows:
            issues.append("clips 为空")
        from .effects import EFFECTS
        for r in self.rows:
            if r["type"] not in EFFECTS:
                issues.append("第 %d 镜：未知类型 %r" % (r["idx"], r["type"]))
            if r["dur"] < MIN_DUR:
                issues.append("第 %d 镜：时长 %.2fs 短于 %.1fs" % (r["idx"], r["dur"], MIN_DUR))
            sub = (r["sub"] or "").strip()
            if len(sub) > MAX_SUB:
                issues.append("第 %d 镜：字幕 %d 字，超过 %d" % (r["idx"], len(sub), MAX_SUB))
            if not r["src"] and r["type"] in ("kenburns", "glitch", "panel", "demo_click", "wipe"):
                issues.append("第 %d 镜：%s 缺 src" % (r["idx"], r["type"]))
        return issues

    def to_csv(self, path):
        import csv
        with open(path, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(self.rows[0].keys()))
            w.writeheader()
            w.writerows(self.rows)

    def summary(self):
        kinds = {}
        for r in self.rows:
            kinds[r["type"]] = kinds.get(r["type"], 0) + 1
        return {"clips": len(self.rows), "total": self.total, "types": kinds}


def load(path):
    return Timeline(json.load(open(path, encoding="utf-8")))
