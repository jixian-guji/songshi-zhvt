# -*- coding: utf-8 -*-
"""扫描宋史维基底本 PUA/扩展区字分布 → pua_scan.json（供定字用）。"""
import json
import os
import re
import collections

HERE = os.path.dirname(os.path.abspath(__file__))
WIKI_DIR = os.path.join(HERE, "wiki")

pua_pat = re.compile(r"[\ue000-\uf8ff]")
ext_pat = re.compile(r"[\U00020000-\U0002FFFF]")
han_pat = re.compile(r"[\u4e00-\u9fff]")


def main():
    pua_count = collections.Counter()
    pua_ctx = collections.defaultdict(list)
    ext_count = collections.Counter()
    ext_ctx = collections.defaultdict(list)
    for v in range(1, 497):
        fp = os.path.join(WIKI_DIR, "%03d.txt" % v)
        if not os.path.exists(fp):
            continue
        t = open(fp, encoding="utf-8").read()
        for m in pua_pat.finditer(t):
            ch = m.group()
            pua_count[ch] += 1
            s = max(0, m.start() - 8)
            pua_ctx[ch].append((v, t[s:m.end() + 8].replace("\n", " ")))
        for m in ext_pat.finditer(t):
            ch = m.group()
            ext_count[ch] += 1
            s = max(0, m.start() - 8)
            ext_ctx[ch].append((v, t[s:m.end() + 8].replace("\n", " ")))
    out = {"pua": {ch: {"n": n, "ctx": pua_ctx[ch][:12]} for ch, n in pua_count.most_common()},
           "ext": {ch: {"n": n, "ctx": ext_ctx[ch][:12]} for ch, n in ext_count.most_common()}}
    json.dump(out, open(os.path.join(HERE, "pua_scan.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("PUA 种类", len(pua_count), "处数", sum(pua_count.values()))
    print("扩展区 种类", len(ext_count), "处数", sum(ext_count.values()))
    for ch, n in pua_count.most_common(40):
        print("PUA %s x%d: %s" % (hex(ord(ch)), n, pua_ctx[ch][0][1][:40]))


if __name__ == "__main__":
    main()
