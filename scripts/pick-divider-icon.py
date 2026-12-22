#!/usr/bin/env python3
"""分隔线图标随机抽取器（小胰宝全站共用组件，2026-10-03 起为「无图版」）。

分隔线 = 4 段渐变横线 + 中间**文字图标（emoji）** + 4 段镜像横线。
2026-10-03 起取消图片嵌入：微信外链图有防盗链 / 二次编码 / 临时 CDN 过期三类不确定性，
emoji 是文字，粘贴必显示。旧图片方案（assets/icons/ 的 SVG/PNG）退役留档。

规则：每篇稿件开稿前**随机抽一个**图标，整篇 6～10 条分隔线统一用它，中途不换；
`--no-repeat` 默认避开上一篇用的。

用法：
    python scripts/pick-divider-icon.py                       # 真随机抽一枚
    python scripts/pick-divider-icon.py --seed 2026-10-03     # 同 seed 必得同一枚（可复盘）
    python scripts/pick-divider-icon.py --icon clover4        # 指定用某个
    python scripts/pick-divider-icon.py --list                # 看图标池
    python scripts/pick-divider-icon.py --tone purple         # 分隔线配色（紫系稿）
    python scripts/pick-divider-icon.py --apply out/xxx.html  # 整篇统一换（兼容旧图片稿）
"""
import argparse
import json
import os
import random
import re
import sys

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE = os.path.join(SKILL, ".last_divider_icon.json")

# 图标池：纯 emoji，加新图标 = 追加一行即可（无需渲图 / 传图床）
POOL = [
    # id,        中文名,     emoji,  气质/适用
    ("sprout",   "萌芽",     "🌱",  "通用首选，双叶+顶芽，最稳"),
    ("leaf",     "单片叶",   "🌿",  "柔和，适合用药/科普长文"),
    ("clover3",  "三叶草",   "☘️",  "完整期/希望主题，绿色系最搭"),
    ("clover4",  "四叶草",   "🍀",  "幸运、转机类主题（2026-10-03 用户选定）"),
    ("seedling", "圆胖幼苗", "🍃",  "圆润亲和，适合病友向"),
    ("tree",     "小树苗",   "🌲",  "深绿沉稳，适合治疗阶段/长期"),
    ("grass",    "小草",     "🌾",  "轻盈、章节多时用"),
]

TONES = {
    "green":  ("#E4F2EA", "#D3EBDE", "#A8D9BF", "#7FBF9F"),
    "purple": ("#EFE9F7", "#DED4EE", "#C6B5E0", "#A48FCC"),
    "warm":   ("#F7EFE6", "#EEDCC8", "#E0C3A4", "#C99A6B"),
}


def emoji_of(icon_id):
    for i in POOL:
        if i[0] == icon_id:
            return i[2]
    sys.exit("图标池里没有 %s，看 --list" % icon_id)


def divider_html(icon_id, tone="green"):
    """打印用：横线 1px 细线版（老打印格式）；正文实际用 4px 圆角短线，见 rebuild_section。"""
    c1, c2, c3, c4 = TONES[tone]
    span = lambda c: '<span style="flex:1;height:4px;border-radius:4px;background:%s;"></span>' % c
    icon = ('<span style="flex:0 0 auto;font-size:22px;line-height:1;'
            'margin:0 10px;">%s</span>' % emoji_of(icon_id))
    return ('<section style="display:flex;align-items:center;margin:0 20px 20px">'
            + span(c1) + span(c2) + span(c3) + span(c4) + icon
            + span(c4) + span(c3) + span(c2) + span(c1) + '</section>')


def rebuild_section(icon_id, tone):
    """标准分隔线：4 段渐变短线 + emoji 图标 + 4 段镜像（横线由外到内四色）。"""
    c1, c2, c3, c4 = TONES[tone]
    s = lambda w, c: '<span style="flex:%s;height:4px;border-radius:4px;background:%s;"></span>' % (w, c)
    icon = ('<span style="flex:0 0 auto;font-size:22px;line-height:1;'
            'margin:0 10px;">%s</span>' % emoji_of(icon_id))
    return ('<section style="display:flex;align-items:center;margin:0 20px 20px">'
            + s("1", c1) + s("0 0 9px", c2) + s("0 0 9px", c3) + s("0 0 9px", c4)
            + icon
            + s("0 0 9px", c4) + s("0 0 9px", c3) + s("0 0 9px", c2) + s("1", c1)
            + '</section>')


def pick(args):
    if args.icon:
        return args.icon
    ids = [i[0] for i in POOL]
    seed = args.seed or os.environ.get("DIVIDER_SEED")
    if seed:
        rnd = random.Random(seed)          # 同日期多篇稿件抽到同一枚，便于复盘
    else:
        rnd = random.Random()
    # seed 模式必须可复现：同 seed 必得同一枚，不受上一篇记录影响；
    # --no-repeat 只作用于真随机抽取
    if seed:
        return rnd.choice(ids)
    last = None
    if os.path.exists(STATE) and args.no_repeat:
        last = json.load(open(STATE, encoding="utf-8")).get("last")
    choices = [i for i in ids if i != last] or ids
    return rnd.choice(choices)


def apply_icon(path, icon_id, tone):
    if not os.path.exists(path):
        sys.exit("文件不存在：%s" % path)
    html = open(path, encoding="utf-8").read()
    # 分隔线 section：标准样式签名（兼容编辑器塞了 data-* 属性的变体）
    pattern = re.compile(
        r'<section style="display:flex;align-items:center;margin:0 20px 20px;"[^>]*>[\s\S]*?</section>')
    if not pattern.search(html):
        sys.exit("没找到分隔线 section（样式签名 display:flex;align-items:center;margin:0 20px 20px），跳过")
    html, n = pattern.subn(lambda m: rebuild_section(icon_id, tone), html)
    open(path, "w", encoding="utf-8").write(html)
    json.dump({"last": icon_id}, open(STATE, "w", encoding="utf-8"))
    print("已重建 %s 中 %d 条分隔线 -> %s（%s）" % (path, n, icon_id, emoji_of(icon_id)))
    return n


def main():
    ap = argparse.ArgumentParser(description="分隔线图标随机抽取（无图版，emoji）")
    ap.add_argument("--list", action="store_true", help="列出图标池")
    ap.add_argument("--icon", help="指定图标 id")
    ap.add_argument("--tone", default="green", choices=list(TONES), help="分隔线配色")
    ap.add_argument("--seed", help="用固定字符串抽取（同 seed 必得同一枚）")
    ap.add_argument("--no-repeat", action="store_true", default=True,
                    help="自动避开上一篇用的图标（默认开）")
    ap.add_argument("--apply", metavar="HTML", help="把该文件的分隔线整条重建为新抽到的图标")
    args = ap.parse_args()

    if args.list:
        print("  %-11s %-9s %-4s %s" % ("id", "中文名", "emoji", "说明"))
        for i in POOL:
            print("  %-11s %-9s %-4s %s" % (i[0], i[1], i[2], i[3]))
        print("\n  无图版：中间图标是 emoji 文字，不嵌 <img>（规避微信外链图三类显示问题）")
        print("  --tone: %s" % "/".join(TONES))
        return

    icon_id = pick(args)
    if args.apply:
        apply_icon(args.apply, icon_id, args.tone)
        return
    json.dump({"last": icon_id}, open(STATE, "w", encoding="utf-8"))
    meta = next(i for i in POOL if i[0] == icon_id)
    print("# 抽中：%s（%s %s）— %s" % (icon_id, meta[1], meta[2], meta[3]))
    print("# tone：%s" % args.tone)
    print()
    print(divider_html(icon_id, args.tone))


if __name__ == "__main__":
    main()
