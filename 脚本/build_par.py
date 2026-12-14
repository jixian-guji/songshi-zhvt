# -*- coding: utf-8 -*-
"""并行编译各册：阶段1 全部首轮取锚点 → 统一重新 gen → 阶段2 全部次轮写目录。"""
import concurrent.futures as cf
import glob
import json
import os
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from build_quanben import BOOKS, build_book  # noqa: E402

MAXPAR = int(sys.argv[1]) if len(sys.argv) > 1 else 8
vols = json.load(open(os.path.join(HERE, "vols.json"), encoding="utf-8"))


def run_one(book, rnd):
    idx, cname, rng, stem = book
    path, nv, han, nl = build_book(book, vols)
    t0 = time.time()
    r = subprocess.run(
        ["xelatex", "-interaction=nonstopmode",
         "-cnf-line=pool_size=30000000", "-cnf-line=save_size=10000000",
         "-jobname=" + stem, stem + ".tex"], cwd=HERE, capture_output=True)
    log = open(os.path.join(HERE, stem + ".log"), encoding="utf-8",
               errors="replace").read()
    pages = re.search(r"Output written on .*?\((\d+) pages", log)
    miss = len(re.findall("Missing character", log))
    over = len(re.findall(r"Overfull \\hbox", log))
    return (idx, cname, rnd, pages.group(1) if pages else "?", miss, over,
            nl, time.time() - t0, r.returncode)


def stage(rnd, label):
    print("===== %s =====" % label, flush=True)
    t0 = time.time()
    with cf.ThreadPoolExecutor(max_workers=MAXPAR) as ex:
        futs = [ex.submit(run_one, b, rnd) for b in BOOKS]
        for f in cf.as_completed(futs):
            idx, cname, r, pages, miss, over, nl, dt, rc = f.result()
            print("册%-2d %-6s 轮%d  %4s页 缺字%d 溢出%d 目录%s 用时%.0fs rc=%d"
                  % (idx, cname, r, pages, miss, over,
                     ("%d条" % nl) if nl else "—", dt, rc), flush=True)
    print("阶段耗时 %.0fs" % (time.time() - t0), flush=True)


# 清掉所有 aux，确保首轮统一无目录
for f in glob.glob(os.path.join(HERE, "songshi_*.aux")):
    os.remove(f)

stage(1, "首轮：取页码锚点（无目录）")
stage(2, "次轮：写目录（读首轮锚点）")
print("全部完成", flush=True)
