# -*- coding: utf-8 -*-
"""《宋史》维基文库底本解析器 → vols.json

底本：维基文库《宋史/卷001-496》繁体白文 wikitext（496卷全量）。
流程：栈式剥离模板（案语/header/gap 删除，YL 保留）→ 去标记 → opencc 繁转简
     → 卷名取 header2 section 参数 → 段落切分。
"""
import json
import os
import re
import opencc

HERE = os.path.dirname(os.path.abspath(__file__))
WIKI_DIR = os.path.join(HERE, "wiki")
CC = opencc.OpenCC("t2s")
TOTAL = 496


def strip_templates_stack(s):
    """栈式剥离 {{...}} 模板：保留 YL 内容，删除其余全部。"""
    out = []
    i = 0
    n = len(s)
    while i < n:
        if s.startswith("{{", i):
            depth = 0
            j = i
            while j < n:
                if s.startswith("{{", j):
                    depth += 1
                    j += 2
                elif s.startswith("}}", j):
                    depth -= 1
                    j += 2
                    if depth == 0:
                        break
                else:
                    j += 1
            inner = s[i + 2:j - 2] if j <= n else s[i + 2:]
            head = inner.split("|", 1)[0].strip()
            if head == "YL":
                # 递归剥离内层模板（底本偶有 {{YL|{{YL|熙寧三年}}}} 嵌套）
                content = inner.split("|", 1)[1] if "|" in inner else ""
                out.append(strip_templates_stack(content))
            elif head == "PUA":
                # {{PUA|X}} 保留 X（PUA 定字由 pua_map_songshi.py 负责）
                out.append(inner.split("|", 1)[1] if "|" in inner else "")
            i = j
        else:
            out.append(s[i])
            i += 1
    return "".join(out)


CN_DIG = "〇零一二三四五六七八九"


def cn_num(n):
    """文件序号 → 宋史式中文卷号（零位用〇）：105 → 一百〇五。"""
    if n < 10:
        return CN_DIG[n] if n else "〇"
    s = str(n)
    units = ["", "十", "百", "千"]
    out = ""
    zero_pending = False
    for i, c in enumerate(reversed(s)):
        d = int(c)
        u = units[i]
        if d == 0:
            if out and not out.endswith("〇"):
                zero_pending = True
            continue
        if zero_pending:
            out = "〇" + out
            zero_pending = False
        out = CN_DIG[d] + u + out
    return out


def extract_section(raw):
    """从 header2/header 的 section 参数提取卷名（部类+篇名），深度清理。"""
    m = re.search(r"section\s*=\s*([^\n|]+)", raw)
    if not m:
        return ""
    sec = m.group(1).strip()
    sec = sec.replace("'''", "").replace("''", "")
    # 案语截断 {{* 及之后
    sec = re.split(r"\{\*", sec)[0]
    # HTML 残留
    sec = re.sub(r"<[^>]+>", "", sec)
    # 消歧义标记 -{X}- → X
    sec = re.sub(r"-\{([^{}]*)\}-", r"\1", sec)
    # 圈点/异体
    for ch in ("○", "·", "・", "●", "◆"):
        sec = sec.replace(ch, "")
    sec = sec.replace("巻", "卷").replace("郎", "郎")
    # 全角空格 → 半角
    sec = sec.replace("\u3000", " ").replace("\u00a0", " ")
    # 多余空格归一
    sec = re.sub(r"\s+", " ", sec).strip()
    return sec


def parse_row_cells(body):
    """行内单元格解析：{{...}} 模板内的 | 不当分隔符。"""
    cells = []
    cur = []
    i = 0
    n = len(body)
    while i < n:
        if body.startswith("{{", i):
            depth = 0
            j = i
            while j < n:
                if body.startswith("{{", j):
                    depth += 1
                    j += 2
                elif body.startswith("}}", j):
                    depth -= 1
                    j += 2
                    if depth == 0:
                        break
                else:
                    j += 1
            cur.append(body[i:j])
            i = j
        elif body[i] == "|":
            cells.append("".join(cur))
            cur = []
            i += 1
        else:
            cur.append(body[i])
            i += 1
    cells.append("".join(cur))
    return cells


def flatten_table(tbl):
    """单张 wikitable → 段列表：每行非空单元格内容用空格连接（谱系序列照录）。"""
    paras = []
    cur_cells = []
    for ln in tbl.split("\n"):
        s = ln.strip()
        if s.startswith("|-"):
            if cur_cells:
                paras.append(" ".join(cur_cells))
                cur_cells = []
            continue
        if s.startswith("|+"):
            # 表标题（如「燕王房」分组题）——独立成段
            if cur_cells:
                paras.append(" ".join(cur_cells))
                cur_cells = []
            t = re.sub(r"^\|\+", "", s)
            t = strip_templates_stack(t)
            t = re.sub(r"<[^>]+>", "", t).replace("'''", "").replace("''", "")
            t = t.strip().strip(";:").strip()
            if t:
                paras.append(t)
            continue
        if s.startswith("|"):
            body = s[1:]
            # 属性段（width="78px" 等，不含 {）→ 真正内容在第二个 | 之后
            m = re.match(r'^[^|{]*\|(.*)$', body)
            if m:
                body = m.group(1)
            for cell in parse_row_cells(body):
                c = cell.strip()
                if not c or c == "\u3000" or c.startswith("width=") or c.startswith("align="):
                    continue
                c = c.strip(";")
                if c:
                    cur_cells.append(c)
    if cur_cells:
        paras.append(" ".join(cur_cells))
    return paras


def split_tables(raw):
    """wikitable 区拍平为段，表格外文本原样返回。"""
    paras = []
    rest = []
    i = 0
    n = len(raw)
    while i < n:
        if raw.startswith("{|", i):
            j = raw.find("|}", i)
            j = n if j < 0 else j
            paras.extend(flatten_table(raw[i:j]))
            i = j + 2
        else:
            rest.append(raw[i])
            i += 1
    return paras, "".join(rest)


def clean_wiki(raw):
    """维基 wikitext → 干净简体段落列表。"""
    s = raw
    # 坏模板修复：{{YL|XXX}（缺一个}，维基录入错误）→ {{YL|XXX}}
    s = re.sub(r"\{\{YL\|([^}\n]+)\}(?!\})", r"{{YL|\1}}", s)
    # wikitable 拍平为段（表格内容保留为谱系序列段）
    tbl_paras, s = split_tables(s)
    s = strip_templates_stack(s)
    s = re.sub(r"<[^>]+>", "", s)
    s = re.sub(r"\[\[([^\]|]*\|)?([^\]]*)\]\]", r"\2", s)
    s = s.replace("'''", "").replace("''", "")
    s = re.sub(r"^=+[^=]+=+\s*$", "", s, flags=re.M)
    s = s.replace("__TOC__", "")
    s = CC.convert(s)
    # 维基合体字 {部件} → 部件并集（如 {山义}=峣 归通行字由 pua_map 定字）
    s = re.sub(r"\{([^{}]{2,4})\}", lambda m: m.group(1), s)
    # 消歧义标记 -{X}- → X
    s = re.sub(r"-\{([^{}]*)\}-", r"\1", s)
    paras = []
    for ln in s.split("\n"):
        t = ln.strip()
        if not t:
            continue
        if re.match(r"^(title|section|author|previous|next|notes|times|theme)\s*=", t):
            continue
        t = re.sub(r"）\}\}$", "", t)
        t = re.sub(r"\}\}$", "", t)
        # 段中孤立 }} 残留（底本录入错误，模板已剥离，残留必删）
        t = t.replace("}}", "")
        paras.append(t)
    # 表格拍平段（繁体）转简后并入（表格区在 strip 前已抽出，其模板由拍平时保留）
    tbl_out = []
    for p in tbl_paras:
        p = strip_templates_stack(p)
        p = re.sub(r"<[^>]+>", "", p)
        p = re.sub(r"\[\[([^\]|]*\|)?([^\]]*)\]\]", r"\2", p)
        p = p.replace("'''", "").replace("''", "")
        p = CC.convert(p)
        p = re.sub(r"-\{([^{}]*)\}-", r"\1", p)
        p = p.replace("}}", "")
        p = p.strip()
        if p:
            tbl_out.append(p)
    return paras + tbl_out


def main():
    vols = []
    missing = []
    for v in range(1, TOTAL + 1):
        fp = os.path.join(WIKI_DIR, "%03d.txt" % v)
        if not os.path.exists(fp):
            missing.append(v)
            vols.append({"no": v, "juanstr": "卷" + cn_num(v), "bu": "", "title": "",
                         "paras": [], "src": "missing"})
            continue
        raw = open(fp, encoding="utf-8").read()
        sec = extract_section(raw)
        paras = clean_wiki(raw)
        # 卷215：维基分片子页面（第一/二/三部分），表格拍平后追加
        if v == 215:
            sub_dir = os.path.join(WIKI_DIR, "215")
            for sub in ("第一部分", "第二部分", "第三部分"):
                sfp = os.path.join(sub_dir, sub + ".txt")
                if os.path.exists(sfp):
                    paras.extend(clean_wiki(open(sfp, encoding="utf-8").read()))
        # 段首书口残留（宋史维基偶有「宋史·卷N」混入段首）
        paras = [re.sub(r"^宋史[·•]\s*卷?\d*\s*", "", p) for p in paras]
        # 段首 ;/:/:: 前缀（维基案语/论赞小标题语法）剥除，内容保留
        paras = [re.sub(r"^[:;]+", "", p) for p in paras]
        # 215 子页面导航段剥除（行内仅由导航词与空白组成）
        nav_only = re.compile(r"^[\s../]*((第一|第二|第三)部分[　\s]*)+$")
        paras = [p for p in paras if not nav_only.match(p)]
        # 部类识别（本紀/志/表/世家/列傳），篇名=部类序数之后的文字
        bu = ""
        mbu = re.search(r"(本紀|本纪|志|表|世家|列傳|列传)", sec)
        if mbu:
            bu = mbu.group(1).replace("纪", "紀").replace("传", "傳")
            rest = sec[mbu.end():]
            rest = re.sub(r"^第[〇零一二三四五六七八九十百千0-9]+", "", rest).strip()
            title = rest
        else:
            title = sec
        vols.append({"no": v, "juanstr": "卷" + cn_num(v), "bu": bu,
                     "title": title, "paras": paras, "src": "wiki"})

    json.dump(vols, open(os.path.join(HERE, "vols.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    hanpat = re.compile(r"[\u4e00-\u9fff]")
    total = sum(len(hanpat.findall("".join(v["paras"]))) for v in vols)
    nos = [v["no"] for v in vols if v["src"] != "missing"]
    print("卷数", len(vols), "汉字", total, "缺失", missing)
    bu_count = {}
    for v in vols:
        bu_count[v["bu"]] = bu_count.get(v["bu"], 0) + 1
    print("部类分布", bu_count)
    empty = [v["no"] for v in vols if len("".join(v["paras"])) < 50]
    print("疑似残卷(<50字)", empty[:30])


if __name__ == "__main__":
    main()
