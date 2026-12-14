# -*- coding: utf-8 -*-
"""宋史维基 PUA 定字：PUA 上下文（繁转简）→ 殆知阁版《宋史.txt》定位取字。"""
import json
import os
import re
import opencc

HERE = os.path.dirname(os.path.abspath(__file__))
CC = opencc.OpenCC("t2s")
DIAN = "C:/git/daizhigev20/史藏/正史/宋史.txt"
pua_pat = re.compile(r"[\ue000-\uf8ff]")

DIAN_Text = open(DIAN, encoding="utf-8-sig").read()
DIAN_Text = CC.convert(DIAN_Text)  # 殆知阁版转简体（应为简体，保险起见）
# 去空白便于跨行匹配
DIAN_FLAT = re.sub(r"\s+", "", DIAN_Text)

results = {}  # vol -> {pua_char: [候选字...]}
scan = json.load(open(os.path.join(HERE, "pua_scan.json"), encoding="utf-8"))

for vol_s in scan["pua"]:
    pass  # pua_scan 是原始 wikitext 扫描；改从 vols.json 取正文

vols = json.load(open(os.path.join(HERE, "vols.json"), encoding="utf-8"))
total = {}
for v in vols:
    t = "\n".join(v["paras"])
    for m in pua_pat.finditer(t):
        ch = m.group()
        s = max(0, m.start() - 14)
        e = min(len(t), m.end() + 14)
        ctx = t[s:e].replace("\n", "")
        ctx_s = CC.convert(ctx)
        # 殆知阁版定位：PUA 位置用通配（殆知阁版该字可能是本字/通行字/空）
        before = ctx_s[:14]
        after = ctx_s[15:]
        key = (before, after)
        # 在殆知阁版找 before+after 相邻（中间隔 0-2 字）
        cand = []
        for mm in re.finditer(re.escape(before) + r"(.{0,2}?)" + re.escape(after), DIAN_FLAT):
            mid = mm.group(1)
            if mid and len(set(mid)) <= 2:
                cand.append(mid)
        results.setdefault(ch, []).extend(cand)

out = {}
for ch, cands in sorted(results.items()):
    from collections import Counter
    c = Counter(cands)
    top = c.most_common(3)
    out[ch] = {"n": len(cands), "cands": top}
    print("%s x%d 候选: %s" % (hex(ord(ch)), sum(c.values()), top))

json.dump(out, open(os.path.join(HERE, "pua_align.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
print("PUA 种类", len(out))
