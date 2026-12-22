# 分隔线图标池（小胰宝全站共用组件，无图版）

> 元素规则正文见技能根目录 `skill.md` 的「9. 分隔线（全站共用组件）」，那里管**怎么排版、怎么随机抽**；
> 这个文件管**图标池本体**。

## 0. 2026-10-03 起为「无图版」

分隔线中间图标从 `<img>`（36×36 PNG）改为 **emoji 文字**。原因：微信外链图有三类不确定性——
防盗链（Referer 校验换占位图）、URL 二次编码（`%20`→`%2520` 图床 404）、第三方/临时 CDN 过期
（135/newrank 编辑器上传的图）。emoji 是文字，粘贴必显示，零外部依赖。

旧图片方案（`assets/icons/*.svg` + `*-384.png` + 各 COS 地址）**退役留档**，不再被
`pick-divider-icon.py` 引用；真要回图片方案时从这里取资产。

## 1. 图标池（7 枚 emoji，整篇只用一枚）

| id | 中文名 | emoji | 气质 / 什么时候用 |
|---|---|---|---|
| `sprout` | 萌芽 | 🌱 | 通用首选，双叶＋顶芽，最稳 |
| `leaf` | 单片叶 | 🌿 | 柔和，用药 / 科普长文 |
| `clover3` | 三叶草 | ☘️ | 完整期 / 希望主题，绿色系最搭 |
| `clover4` | 四叶草 | 🍀 | 幸运、转机类主题（2026-10-03 用户选定本方案时用的就是这枚） |
| `seedling` | 圆胖幼苗 | 🍃 | 圆润亲和，病友向 |
| `tree` | 小树苗 | 🌲 | 深绿沉稳，治疗阶段 / 长期管理 |
| `grass` | 小草 | 🌾 | 轻盈，章节特别多时用 |

## 2. 硬约束

- **一篇一封**：抽到哪枚就整篇用哪枚，通常 6～10 条分隔线，中途不换。
- **中间那枚只能是植物类 emoji**；`xyb-head-logo`（机器人头像）与分隔线无关。
- 图标写法固定：`<span style="flex:0 0 auto;font-size:22px;line-height:1;margin:0 10px;">🍀</span>`。
- 横线四色随 `--tone`：green（#E4F2EA→#7FBF9F）/ purple（#EFE9F7→#A48FCC）/ warm（#F7EFE6→#C99A6B）。

## 3. 加一枚新图标（一步）

`scripts/pick-divider-icon.py` 的 `POOL` 里追加一行 `(id, 中文名, emoji, 气质说明)` 即可——
emoji 是文字，不需要 SVG、渲图、传图床。

## 4. 相关脚本

| 脚本 | 干什么 |
|---|---|
| `scripts/pick-divider-icon.py` | 随机抽一枚，打印可直贴的分隔线 HTML；`--apply 稿件.html` 整篇重建（兼容旧图片稿） |
| `scripts/render-divider-icons.py` | （图片方案留档）把 `assets/icons/*.svg` 渲成 384 透明底 PNG |
| `scripts/verify-article.py` | 出稿校验（10 项），emoji 分隔线不影响任何检查 |

记账文件：技能根目录 `.last_divider_icon.json`（上次用过的 id，`--no-repeat` 靠它避重）。
