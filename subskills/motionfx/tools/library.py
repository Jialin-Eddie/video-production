#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""素材库：给 spec 一个稳定的引用方式 `lib:<id>`，并把来源/授权记在案。

用法：
  python tools/library.py list
  python tools/library.py add <文件> --kind broll --tags office,night --license generated
  python tools/library.py add <文件> --kind ui --tags dashboard --license own
索引文件：assets/library/index.json
"""
import argparse
import json
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = os.path.join(ROOT, "assets", "library")
INDEX = os.path.join(LIB, "index.json")


def load():
    if not os.path.exists(INDEX):
        return {"items": []}
    return json.load(open(INDEX, encoding="utf-8"))


def save(d):
    os.makedirs(LIB, exist_ok=True)
    json.dump(d, open(INDEX, "w", encoding="utf-8"), ensure_ascii=False, indent=2)


def path_of(idx, item_id):
    return os.path.join(LIB, idx["items"][i]["file"]) if (i := next(
        (k for k, it in enumerate(idx["items"]) if it["id"] == item_id), None)) is not None else None


def resolve(ref, idx=None):
    """把 lib:xxx 解析成绝对路径；不是 lib: 前缀就原样返回。"""
    if not isinstance(ref, str) or not ref.startswith("lib:"):
        return ref
    idx = idx or load()
    p = path_of(idx, ref[4:])
    if not p or not os.path.exists(p):
        raise SystemExit("素材库里没有 %r（先 library.py list 看看）" % ref)
    return p


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list")
    a = sub.add_parser("add")
    a.add_argument("file")
    a.add_argument("--kind", default="broll")
    a.add_argument("--tags", default="")
    a.add_argument("--license", default="own", help="own / generated / licensed / public")
    a = sub.add_parser("get")
    a.add_argument("id")
    args = ap.parse_args()

    idx = load()
    if args.cmd == "list":
        if not idx["items"]:
            print("素材库为空")
            return
        for it in idx["items"]:
            print("%-12s %-8s %-24s %s" % (it["id"], it["kind"],
                                           ",".join(it.get("tags", [])), it["license"]))
    elif args.cmd == "get":
        print(path_of(idx, args.id) or "(不存在)")
    else:
        os.makedirs(LIB, exist_ok=True)
        name = os.path.basename(args.file)
        dst = os.path.join(LIB, name)
        if os.path.abspath(args.file) != os.path.abspath(dst):
            shutil.copy2(args.file, dst)
        item_id = os.path.splitext(name)[0]
        idx["items"] = [it for it in idx["items"] if it["id"] != item_id]
        idx["items"].append({"id": item_id, "file": name, "kind": args.kind,
                             "tags": [t for t in args.tags.split(",") if t],
                             "license": args.license})
        save(idx)
        print("已加入：%s -> assets/library/%s" % (item_id, name))


if __name__ == "__main__":
    main()
