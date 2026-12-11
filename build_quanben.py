# -*- coding: utf-8 -*-
"""《宋史》竖排全本生成器：496卷分十一册（元·脫脫等撰）。

册次（按部类对齐，单册 33.9–61.1 万字）：
  一 本紀     卷1–47
  二 志一     卷48–83
  三 志二     卷84–126
  四 志三     卷127–167
  五 志四·表  卷168–241
  六 列傳一   卷242–282
  七 列傳二   卷283–323
  八 列傳三   卷324–366
  九 列傳四   卷367–410
  十 列傳五   卷411–453
  十一 列傳六 卷454–496

体例仿《史记》zhvt-classic：卷首「卷N 部类第N」一列、书口鱼尾下
「宋史＋卷名」、论赞（论曰/赞曰）随文接排、每册独立目录。

用法：
  python build_quanben.py gen          # 生成十一册 tex（有 aux 则带真实目录页码）
  python build_quanben.py gen 1        # 只生成第 1 册
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from pua_map_songshi import map_pua  # noqa: E402
from ext_map_songshi import map_ext  # noqa: E402

VOLS = os.path.join(HERE, "vols.json")

# ============ 一、十一册配置 ============
BOOKS = [
    (1, "本紀",     list(range(1, 48)),    "songshi_1_benji"),
    (2, "志一",     list(range(48, 84)),   "songshi_2_zhi1"),
    (3, "志二",     list(range(84, 127)),  "songshi_3_zhi2"),
    (4, "志三",     list(range(127, 168)), "songshi_4_zhi3"),
    (5, "志四·表",  list(range(168, 242)), "songshi_5_zhi4"),
    (6, "列傳一",   list(range(242, 283)), "songshi_6_lie1"),
    (7, "列傳二",   list(range(283, 324)), "songshi_7_lie2"),
    (8, "列傳三",   list(range(324, 367)), "songshi_8_lie3"),
    (9, "列傳四",   list(range(367, 411)), "songshi_9_lie4"),
    (10, "列傳五",  list(range(411, 454)), "songshi_10_lie5"),
    (11, "列傳六",  list(range(454, 497)), "songshi_11_lie6"),
]

# ============ 二、标点与字符处理 ============
JU_OUT = "。"
DOU_OUT = "、"

PUNCT = {
    "，": DOU_OUT, "；": DOU_OUT, "：": DOU_OUT,
    "！": JU_OUT, "？": JU_OUT,
    "“": "﹁", "”": "﹂",
    "‘": "﹃", "’": "﹄",
    "《": "︽", "》": "︾",
    "（": "︵", "）": "︶",
    "【": "︻", "】": "︼",
    "…": "︙", "—": "︱",
}

FW = {chr(0x30 + i): chr(0xFF10 + i) for i in range(10)}
FW.update({chr(0x41 + i): chr(0xFF21 + i) for i in range(26)})
FW.update({chr(0x61 + i): chr(0xFF41 + i) for i in range(26)})

TEX_ESC = {"\\": r"\textbackslash{}", "{": r"\{", "}": r"\}",
           "$": r"\$", "&": r"\&", "#": r"\#", "^": r"\^{}",
           "_": r"\_", "%": r"\%", "~": r"\textasciitilde{}"}

CN_DIGIT = "〇一二三四五六七八九"


def cn_num(n):
    """阿拉伯数字 → 中文数字（目录页码）。"""
    if n <= 0:
        return "〇"
    if n < 10:
        return CN_DIGIT[n]
    if n < 20:
        return "十" + (CN_DIGIT[n % 10] if n % 10 else "")
    if n < 100:
        s = CN_DIGIT[n // 10] + "十"
        return s + (CN_DIGIT[n % 10] if n % 10 else "")
    if n < 1000:
        s = CN_DIGIT[n // 100] + "百"
        r = n % 100
        if r == 0:
            return s
        if r < 10:
            return s + "〇" + CN_DIGIT[r]
        return s + cn_num(r)
    s = CN_DIGIT[n // 1000] + "千"
    r = n % 1000
    if r == 0:
        return s
    if r < 100:
        return s + "〇" + cn_num(r)
    return s + cn_num(r)


def norm_punct(s):
    out = []
    for ch in s:
        if ch in PUNCT:
            out.append(PUNCT[ch])
        elif ch in FW:
            out.append(FW[ch])
        else:
            out.append(ch)
    return "".join(out)


def clean(s):
    s = map_pua(s)
    s = map_ext(s)
    s = norm_punct(s)
    s = s.replace("\u3000", "").replace("\t", "").strip()
    return s


def tex_escape(s):
    return "".join(TEX_ESC.get(ch, ch) for ch in s)


MANUAL_BREAK = []


def tune_break(s):
    for a, b in MANUAL_BREAK:
        s = s.replace(a, b)
    return s


# 宋史论赞：论曰 206、赞曰 18，随文接排不另起叶
LUN_KW = r"(论曰|赞曰)"
LUN_RE = r"^(" + LUN_KW + r")[：:，,！!、]?"
LUN_CAP = LUN_RE

VERSE_STRIP = r"[，、；：。！？︽︾﹁﹂﹃﹄（）【】…—\s]"


def is_verse(s, ratio=0.8):
    body = re.sub(r"^(论曰|赞曰)[：:、，!！]?", "", s)
    cl = [x for x in re.split(r"[，、；：。！？]", body) if x.strip()]
    if not cl:
        return False
    short = sum(1 for x in cl if len(re.sub(VERSE_STRIP, "", x)) <= 5)
    return short / len(cl) >= ratio


def verse_columns(s, max_chars=20):
    body = re.sub(r"^(论曰|赞曰)[：:、，!！]?", "", s)
    units = [x for x in re.split(r"(?<=[。，、；：])", body) if x.strip()]
    cols, cur, n = [], [], 0
    for u in units:
        k = len(re.sub(r"[，、；：！？]", "", u))
        if cur and n + k > max_chars:
            cols.append("".join(cur))
            cur, n = [], 0
        cur.append(u)
        n += k
    if cur:
        cols.append("".join(cur))
    return cols


# ============ 三、导言 ============
PREAMBLE = r"""\documentclass{zhvt-classic}

\usepackage{xcolor}
\usepackage{tikz}
\definecolor{sealbrown}{HTML}{874434}
\ExplSyntaxOn
\color_set:nnn { sealbrown } { HTML } { 874434 }
\ExplSyntaxOff

\zhvtset{
  grid color       = sealbrown,
  main font        = GenRyuMin2TW-SB,
  main font path   = C:/Users/Administrator/texmf/fonts/opentype/public/GenRyuMin2TW/,
  jiazhu font      = GenRyuMin2TW-M,
  jiazhu font path = C:/Users/Administrator/texmf/fonts/opentype/public/GenRyuMin2TW/,
  shukou page number chars = 5,
  shukou title chars = 4,
}

% 封面标题倍数：宋史册名最宽 6 字（「宋史·志四·表」），
% 2.2 倍（59.8pt）8 字约 479pt，内框宽 591.5pt，入框。
\title{宋史}[宋史·@@CE@@][2.2]
\author{元·脫脫等　撰}
\maker{闲叟漫记·重製}

\ExplSyntaxOn
\AtBeginDocument{
  \dim_set:Nn \l__zhvt_shukou_chapter_title_start_dim
    { \l__zhvt_shukou_title_height_dim + \l__zhvt_font_size_dim * 2 }
  \dim_set:Nn \l__zhvt_shukou_page_number_start_dim
    { \l__zhvt_shukou_chapter_title_start_dim + \l__zhvt_shukou_chapter_title_height_dim }
}
\ExplSyntaxOff

% 论赞题头：黑体竖排 + 圆角棕框反白
\newCJKfontfamily{\shuzanfont}[Path=C:/Windows/Fonts/,RawFeature={vertical:+vert}]{simhei.ttf}
\newCJKfontfamily{\shuzanbody}[Path=C:/Windows/Fonts/,RawFeature={vertical:+vert}]{simfang.ttf}
\newcommand{\shuzanheadw}[2]{%
  \begin{tikzpicture}[baseline={(0,2)}]
    \fill[sealbrown, rounded corners=6pt]
      (-#1pt,-15pt) rectangle (#1pt,15pt);
    \node[text=white, inner sep=0pt, anchor=center] at (0pt,8.2pt)
      {\shuzanfont\fontsize{23}{23}\selectfont #2};
  \end{tikzpicture}%
}

% 换叶防御
\newcommand{\znpage}{%
  \ifnum\value{thisframe}=2 \newpage\newpage \else \clearpage \fi}

\begin{document}
% 阙文方框 / 小节圈 / 志书小节横线 归 CJK 字类
\xeCJKDeclareCharClass{CJK}{"25A1}
\xeCJKDeclareCharClass{CJK}{"25A0}
\xeCJKDeclareCharClass{CJK}{"25CB}
\xeCJKDeclareCharClass{CJK}{"25CE}
\xeCJKDeclareCharClass{CJK}{"2500}
\xeCJKDeclareCharClass{CJK}{"2506}
\xeCJKDeclareCharClass{CJK}{"3013}
\xeCJKDeclareCharClass{CJK}{"3016,"3017}
\xeCJKDeclareCharClass{CJK}{"3005}

\ExplSyntaxOn
\NewDocumentCommand { \juanj } { mmm } {
	\znpage
	\tl_set:Nn \l__zhvt_chapter_title_tl { #1 }
	\skip_horizontal:n { \l__zhvt_font_size_dim * 4 }
	#2 \label { jp:#3 }
	\par
	\thispagestyle { empty }
}
\cs_set_protected:Npn \__zhvt_set_shukou_content: {
	\setstaticcontents * { title } {
		\vbox_to_ht:nn { \l__zhvt_baseline_skip_dim } {
			\vskip 14.2pt
			\hbox_to_wd:nn { \l__zhvt_shukou_title_height_dim } {
				\hfil
				\rotatebox [ origin = c ] { 90 } { \includegraphics [ width = 7mm , height = 33.8mm ] { yshs.png } }
				\hfil
			}
		}
	}
	\setdynamiccontents * { chapter }
	{ \color{sealbrown} \vbox { \vskip 8.2pt \hbox to \l__zhvt_shukou_chapter_title_height_dim
		{ \hfil \fontsize{18pt}{18pt}\selectfont \l__zhvt_title_str \quad \l__zhvt_chapter_title_tl \hfil } } }
	\setdynamiccontents * { page~number }
	{ \color{sealbrown} \vbox { \vskip 9.2pt \hbox to \l__zhvt_shukou_chapter_title_height_dim
		{ \hfil \fontsize{16pt}{16pt}\selectfont \zhnum { page } \hfil } } }
}
\__zhvt_set_shukou_content:
\ExplSyntaxOff

\maketitle
"""


# ============ 四、单卷排版 ============
def emit_vol(v, collect=None):
    """生成一卷的 tex 片段；collect 非 None 时同步收集排版文本（供验收比对）。"""
    no = v["no"]
    short = map_pua(v["short"])
    juanstr = v["juanstr"]
    bu = v["bu"]
    title = map_pua(v["title"])
    paras = v["paras"]

    out = []
    out.append("\n%%%% ========== 卷%d %s·%s ==========\n" % (no, bu, short))
    out.append("\\juanj{%s}{%s~%s}{%d}\n" % (short, juanstr, title, no))

    body = []
    for i, p in enumerate(paras):
        p = clean(p)
        if not p:
            continue
        m = re.match(LUN_RE, p)
        if m:
            body.append(("lun", p, None))
            continue
        body.append(("para", p, None))

    for k, (kind, txt, flag) in enumerate(body):
        if collect is not None:
            if kind == "lun":
                kw = re.match(LUN_CAP, txt).group(1)
                collect.append(kw)
                collect.append(re.sub(LUN_RE, "", txt).strip())
            else:
                collect.append(txt)
        if kind == "lun":
            kw_m = re.match(LUN_RE, txt)
            kw = kw_m.group(1) if kw_m else "论曰"
            body_txt = txt[kw_m.end():].strip() if kw_m else txt
            out.append("{\\shuzanfont %s}\\hspace*{1em}%s\\par\n"
                       % (tex_escape(kw), tune_break(tex_escape(body_txt))))
        else:
            out.append("\\hspace*{2em}%s\\\\\n" % tune_break(tex_escape(txt)))

    # 卷末段改 \par
    for i in range(len(out) - 1, -1, -1):
        if out[i].startswith("\\hspace*{2em}") and out[i].endswith("\\\\\n"):
            out[i] = out[i][:-3] + "\\par\n"
            break
    return "".join(out)


# ============ 五、目录 ============
def read_labels(aux):
    """从 .aux 读 \newlabel{jp:N} 的页码。"""
    if not os.path.exists(aux):
        return {}
    s = open(aux, encoding="utf-8", errors="replace").read()
    out = {}
    for m in re.finditer(r"\\newlabel\{jp:(\d+)\}\{\{([^}]*)\}\{([^}]*)\}", s):
        try:
            out[int(m.group(1))] = int(m.group(3))
        except ValueError:
            pass
    return out


def emit_mulu(vols, labels, book_name):
    """册内目录：一条一卷，竖排一列；页码取锚点。"""
    vols = [dict(v, short=map_pua(v["short"]), title=map_pua(v["title"]),
                 juanstr=map_pua(v["juanstr"])) for v in vols]
    jw = max(len(v["juanstr"]) for v in vols)
    sw = max(len(v["short"]) for v in vols)
    pw = 5
    out = []
    out.append("\\clearpage\n")
    out.append("\\setcounter{page}{1}\n")
    out.append("\\ExplSyntaxOn\n")
    out.append("\\setdynamiccontents * { chapter } {\n")
    out.append("  \\color{sealbrown}\\vbox{\\vskip 8.2pt\\hbox to \\l__zhvt_shukou_chapter_title_height_dim\n")
    out.append("    {\\hfil\\fontsize{18pt}{18pt}\\selectfont \\l__zhvt_title_str \\quad 目錄\\hfil}}\n")
    out.append("}\n")
    out.append("\\setdynamiccontents * { page~number } {\n")
    out.append("  \\color{sealbrown}\\vbox{\\vskip 9.2pt\\hbox to \\l__zhvt_shukou_chapter_title_height_dim\n")
    out.append("    {\\hfil\\fontsize{16pt}{16pt}\\selectfont 目\\zhnum{page}\\hfil}}\n")
    out.append("}\n")
    out.append("\\ExplSyntaxOff\n")
    out.append("\\par \\hspace{3.5em}宋史%s目錄\n" % book_name)
    for v in vols:
        no = v["no"]
        pg = labels.get(no)
        pgs = cn_num(pg) if pg else "□"
        jpad = "　" * (jw - len(v["juanstr"]))
        npad = "　" * (sw - len(v["short"]))
        ppad = "　" * max(0, pw - len(pgs))
        out.append("\\par \\hspace{3.5em}%s%s　%s%s\\hspace{0.5em}%s%s\n"
                   % (v["juanstr"], jpad, v["short"], npad, ppad, pgs))
    out.append("\\clearpage\n")
    out.append("\\setcounter{page}{1}\n")
    out.append("\\ExplSyntaxOn\n")
    out.append("\\__zhvt_set_shukou_content:\n")
    out.append("\\ExplSyntaxOff\n")
    return "".join(out)


# ============ 六、单册组装 ============
def build_book(book, vols_all):
    idx, cname, rng, stem = book
    vols = [v for v in vols_all if v["no"] in rng]
    vols.sort(key=lambda v: v["no"])
    aux = os.path.join(HERE, stem + ".aux")
    labels = read_labels(aux)

    pre = PREAMBLE.replace("@@CE@@", cname)
    parts = [pre]
    if labels:
        parts.append(emit_mulu(vols, labels, cname))
    else:
        parts.append("\\clearpage\n\\setcounter{page}{1}\n")
    expect = []
    for v in vols:
        expect.append(map_pua(v["juanstr"]) + "~" + map_pua(v["title"]))
        parts.append(emit_vol(v, expect))
    parts.append("\n\\end{document}\n")
    tex = "".join(parts)

    path = os.path.join(HERE, stem + ".tex")
    open(path, "w", encoding="utf-8").write(tex)
    json.dump(expect, open(os.path.join(HERE, stem + ".expect.json"), "w",
                           encoding="utf-8"), ensure_ascii=False)

    han = sum(len(re.findall(r"[\u4e00-\u9fff]", "".join(v["paras"]))) for v in vols)
    return path, len(vols), han, len(labels)


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "gen"
    only = int(sys.argv[2]) if len(sys.argv) > 2 else None
    vols = json.load(open(VOLS, encoding="utf-8"))

    if mode != "gen":
        print("用法: python build_quanben.py gen [册号]")
        return

    total_v = total_h = 0
    for book in BOOKS:
        if only and book[0] != only:
            continue
        path, nv, han, nl = build_book(book, vols)
        total_v += nv
        total_h += han
        flag = "目录 %d 条" % nl if nl else "无 aux（首轮，目录待第二轮）"
        print("册%-2d %-6s %2d 卷 %7d 字  %-28s  %s"
              % (book[0], book[1], nv, han, os.path.basename(path), flag))
    if not only:
        print("合计 %d 卷 %d 字" % (total_v, total_h))


if __name__ == "__main__":
    main()
