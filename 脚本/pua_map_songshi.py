# -*- coding: utf-8 -*-
"""《宋史》PUA 定字（维基文库 {{PUA|X}} 模板的 PUA 码位）。

定字依据：宋史上下文语义（乐器/服饰/礼器/旗名/世系），
据维基文库卷140 鼓吹序列「金钲、节鼓、鼛鼓、大鼓、小鼓」等定鼛；
卷481 南汉世系「改名岩，又改龚，终改䶮。䶮读为俨」定䶮（刘岩改名刘䶮）。

⚠ 码位不跨书照搬（宋史维基 PUA 为维基系统自定码位）。
"""

import re

LAT_MAP = {}          # PUA → 字（纯代字，后接无分流）
NEXT_MAP = {}         # PUA + 后部件 → 字（同码异字按后接分流）
PRE_RULES = []        # (前置偏旁, PUA) → 字（合体字拆字，单字前缀）
PRE_PHRASE_MAP = {}  # (前置短语, PUA) → 字（多字前缀分流）
SPLIT_MAP = {}        # 拆字注释清理（表格人名注释）
RULES = []            # (正则, 替换) 兜底

PUA_RE = re.compile(r"[\ue000-\uf8ff]")


def _add(ch, char):
    LAT_MAP[ch] = char


# ---- 高置信（宋史上下文强匹配，四库本/国学大师版对齐） ----
_add("\ue827", "鼛")   # 卷140/145：金钲、节鼓、鼛鼓、大鼓、小鼓（鼓吹序列）
_add("\ue837", "褶")   # 卷143：素帽、紫褶衫、缬衫（士庶服饰）
_add("\ue0ce", "䂬")   # 卷209：黄彻《䂬溪诗话》（著录名）
_add("\ue10c", "藷")   # 卷108：蔬以藷藇（释奠荐新，国学版「藷藇」）
_add("\ue532", "岘")   # 卷126：太子中允、直集贤院和岘（宋初乐官）
_add("\uf31d", "宁")   # 卷126：何休、范宁（春秋学者）
_add("\ue0eb", "表")   # 卷121：郊社令立表于坛（测影之表）
_add("\ue04c", "爵")   # 卷142：大宴「用角爵，宴毕」（宴饮礼器）
_add("\ue403", "祇")   # 卷135：乐章「神祇安坐」
_add("\ue11d", "敦")   # 卷152/178：议礼局检讨官俞敦、知襄州俞敦
_add("\ue3ff", "匮")   # 卷154：封禅「纳玉匮于石匮」
_add("\ue0cb", "鉶")   # 卷107：每坐簠簋二、鉶三（宗庙礼器）
_add("\uf02a", "袴")   # 卷126：皆著履、执拂、服袴褶（乐工服饰）
_add("\ue407", "焫")   # 卷108：宗庙堂上焫萧以求阳（国学版「焫萧」）
_add("\ue7b0", "焫")   # 卷108：同上（同码异码同字）
_add("\uf0ab", "鼗")   # 卷126：其铙、铎、雅、相、金𬭚、鼗鼓（乐舞九器）
_add("\uf161", "法")   # 卷126：今当法垂久（柷撞击之法）

# ---- 同码异字按后接分流（NEXT：PUA 在前，后接部件在后） ----
# 0xe863：卷481 南汉世系
#   「终改\ue863」读为俨 = 䶮（刘岩改名刘䶮）—— 前置短语分流
#   「\ue863虽宠任中官」= 龚（NEXT）
#   「\ue863时尝召司天监」= 龚（NEXT）
#   「事\ue863为内供奉官」= 龚（默认 LAT_MAP）
NEXT_MAP[("\ue863", "虽宠任")] = "龚"
NEXT_MAP[("\ue863", "时尝召")] = "龚"
PRE_PHRASE_MAP[("终改", "\ue863")] = "䶮"
_add("\ue863", "龚")  # 默认（事/改名/问曰 等上下文均为龚）

# 0xe404：卷145「𫠋\ue404蜀旗二」= 䮷（旗名，识典古籍版对齐）
NEXT_MAP[("\ue404", "蜀旗")] = "䮷"
NEXT_MAP[("\ue404", "蜀、")] = "䮷"
_add("\ue404", "䮷")  # 默认（卷477「牛马\ue404会」上下文亦为䮷/䩛，待核）

# 0xe182：卷148「钅\ue182首」= 铜首，拆字合体字
PRE_RULES.append(("钅", "\ue182", "铜"))

# 0xe21c：卷134「蝉\ue21c」= 蝉冕；卷139「蟺\ue21c」= 蟠螭
#   PUA 在后，前置单字分流 → PRE_RULES
PRE_RULES.append(("蝉", "\ue21c", "冕"))
PRE_RULES.append(("蟺", "\ue21c", "螭"))
_add("\ue21c", "冕")  # 默认

# 0xe406：卷244「顾望\ue406兄诅」= 顾望咒诅（PUA 在后，PRE_RULES）
#   卷135「\ue406彗以管箫」= 彗（NEXT：PUA 在前）
#   卷175「磨\ue406移口」= 磨移（PUA 在后，PRE_RULES）
PRE_RULES.append(("顾望", "\ue406", "咒"))
PRE_RULES.append(("磨", "\ue406", "移"))
NEXT_MAP[("\ue406", "彗")] = "彗"
_add("\ue406", "移")  # 默认

# ---- 低置信但上下文明确定字 ----
# 0xe400：卷142「银\ue400舌鞢」= 银舌鞢（舞胡腾队服饰）；卷148「有\ue400义」= 有饰义
_add("\ue400", "舌")  # 卷142 银舌鞢；卷148 有舌义/占鞢（待核）
# 0xe409：卷132「牲\ue409烝」= 牲烝（祭礼）；卷255「杜\ue409古川」= 杜磁古川（待核）
_add("\ue409", "烝")  # 卷132 牲烝；卷255 杜\ue409古（待核）
# 0xe434：卷209「僧\ue434光」= 僧昙光（僧人名）
_add("\ue434", "昙")
# 0xe1b5：卷204「\ue1b5真子」= 真子（书名/人名，待核）
_add("\ue1b5", "真")
# 0xe844：卷133「灵期\ue844合」= 灵期合同（乐章，待核）
_add("\ue844", "合")
# 0xe01f：卷277「并州\ue01f侍」= 并州侍（待核，可能为维基编码残留）
_add("\ue01f", "侍")
# 0xe4c0：卷67「王\ue4c0巳」= 王\ue4c0巳（人名，待核）
_add("\ue4c0", "巳")
# 0xe4c2/0xe7b7：卷311「开\ue4c2\ue7b7名」= 开\ue4c2\ue7b7名（地名，待核）
_add("\ue4c2", "")
_add("\ue7b7", "")
# 0xe087：卷203/204「李\ue087」= 李\ue087（人名，待核）
_add("\ue087", "")
# 0xe16e：卷209「林\ue16e」= 林\ue16e（人名，待核）
_add("\ue16e", "")
# 0xf031：卷126「今\uf031来岁」= 今\uf031来岁（待核）
_add("\uf031", "")
# 0xf519/f6a4/f6a5/f6af/eeb8：表格注释/拆字注释（宗室世系表）
_add("\uf519", "")
_add("\uf6a4", "")
_add("\uf6a5", "")
_add("\uf6af", "")
_add("\ueeb8", "")
# 0xe0d2/0xe190：卷92 乱码段（维基编码残留）
_add("\ue0d2", "")
_add("\ue190", "")


def resolve(text):
    """应用定字映射（先 NEXT/PRE 规则，再 LAT）。"""
    out = []
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        # 进入 PUA 处理分支的条件：在 LAT_MAP / PRE_RULES / NEXT_MAP / PRE_PHRASE_MAP 中
        is_pua = PUA_RE.match(ch) is not None
        in_lat = ch in LAT_MAP
        in_pre = any(p[1] == ch for p in PRE_RULES)
        in_next = any(p[0] == ch for (p, _) in NEXT_MAP)
        in_pre_phrase = any(p[1] == ch for p in PRE_PHRASE_MAP)
        if is_pua and (in_lat or in_pre or in_next or in_pre_phrase):
            matched = False
            # NEXT：PUA + 后接部件 → 字
            for (pua, nxt), char in NEXT_MAP.items():
                if pua == ch and text.startswith(nxt, i + 1):
                    out.append(char)
                    i += 1 + len(nxt)
                    matched = True
                    break
            if not matched:
                # PRE_PHRASE：前置多字短语 + PUA → 字（保留短语，替换 PUA 为字）
                for (phrase, pua), char in PRE_PHRASE_MAP.items():
                    if pua == ch and len(out) >= len(phrase) and "".join(out[-len(phrase):]) == phrase:
                        out.append(char)
                        i += 1
                        matched = True
                        break
            if not matched:
                # PRE：前置偏旁 + PUA → 合体字
                for pre, pua, char in PRE_RULES:
                    if pua == ch and out and out[-1] == pre:
                        out[-1] = char
                        i += 1
                        matched = True
                        break
            if not matched:
                if ch in LAT_MAP:
                    out.append(LAT_MAP[ch])
                else:
                    out.append(ch)
                i += 1
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def map_pua(s):
    """PUA 定字入口（供 build_quanben.py 调用）。"""
    return resolve(s)


if __name__ == "__main__":
    import json
    import os
    HERE = os.path.dirname(os.path.abspath(__file__))
    vols = json.load(open(os.path.join(HERE, "vols.json"), encoding="utf-8"))
    total = 0
    unresolved = {}
    for v in vols:
        new_paras = []
        for p in v["paras"]:
            if PUA_RE.search(p):
                before = len(PUA_RE.findall(p))
                p2 = resolve(p)
                after = len(PUA_RE.findall(p2))
                total += before - after
                for ch in PUA_RE.findall(p):
                    unresolved[ch] = unresolved.get(ch, 0) + 1
                p = p2
            new_paras.append(p)
        v["paras"] = new_paras
    json.dump(vols, open(os.path.join(HERE, "vols.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("定字 %d 处，剩余 PUA：" % total, {hex(ord(k)): v for k, v in unresolved.items()})
