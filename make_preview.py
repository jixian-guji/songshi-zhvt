# -*- coding: utf-8 -*-
"""出预览图：从宋史十一册成品中取代表性页面，渲染 PNG。"""
import io
import os
import re
import subprocess
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "预览")
os.makedirs(OUT, exist_ok=True)
HAN = re.compile(r"[\u4e00-\u9fff]")


def run(cmd):
    r = subprocess.run(cmd, capture_output=True)
    return r.stdout.decode("utf-8", "replace")


def pages(pdf):
    m = re.search(r"Pages:\s+(\d+)", run(["pdfinfo", pdf]))
    return int(m.group(1)) if m else 0


def text(pdf, p):
    return "".join(run(["pdftotext", "-f", str(p), "-l", str(p), pdf, "-"]).split())


def find(pdf, n, cond, lo=2, hi=None):
    for p in range(lo, (hi or n) + 1):
        if cond(text(pdf, p)):
            return p
    return None


def render(pdf, p, name, dpi=150):
    base = os.path.join(OUT, name)
    subprocess.run(["pdftoppm", "-f", str(p), "-l", str(p), "-r", str(dpi),
                    "-png", "-singlefile", pdf, base], capture_output=True)
    return base + ".png"


CN = ["一","二","三","四","五","六","七","八","九","十","十一"]
jobs = [
    ("songshi_%d_%s.pdf" % (no, stem), "册%s %s" % (CN[no - 1], name))
    for no, name, stem in [
        (1, "本紀", "benji"), (2, "志一", "zhi1"), (3, "志二", "zhi2"),
        (4, "志三", "zhi3"), (5, "志四·表", "zhi4"), (6, "列傳一", "lie1"),
        (7, "列傳二", "lie2"), (8, "列傳三", "lie3"),
        (9, "列傳四", "lie4"), (10, "列傳五", "lie5"), (11, "列傳六", "lie6"),
    ]
]

made = []
for pdf, label in jobs:
    if not os.path.exists(pdf):
        print("缺 %s" % pdf)
        continue
    n = pages(pdf)
    tag = os.path.splitext(pdf)[0]
    made.append((label + " 封面", render(pdf, 1, tag + "_01封面")))
    dp = find(pdf, n, lambda t: "目錄" in t, 2, 10)
    if dp:
        made.append((label + " 目录", render(pdf, dp, tag + "_02目录")))
    best, bn = None, 0
    for p in range(20, min(n, 60) + 1):
        c = len(HAN.findall(text(pdf, p)))
        if c > bn:
            best, bn = p, c
    if best:
        made.append((label + " 正文", render(pdf, best, tag + "_03正文")))
    zp = find(pdf, n, lambda t: "论曰" in t or "赞曰" in t, 10)
    if zp:
        made.append((label + " 论赞", render(pdf, zp, tag + "_04论赞")))

for label, p in made:
    print("%-14s %s" % (label, p))
print("共 %d 张，输出于 %s" % (len(made), OUT))
