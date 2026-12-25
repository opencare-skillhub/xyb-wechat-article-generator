# 开发日志（CHANGELOG）

版本命名采用日期语义 `vYYYY.MM.DD`，与 Git Tag 及 GitHub Release 保持一致。

## 未发布

- 接入小馨宝心理关怀与微光集模板，分品牌验证页尾，修正链接闭合和图片防盗链属性。
- 增加 images 独立上传归档及 push 回读图片校验，支持 src 和 data-src。

## v2026.12.24

### 升级要点

- **补全「图片处理与微信图库上传路径」说明（`skill.md`）**
  - 新增独立小节，串起全链路：`prepare-images.py` 预处理 → 为什么正文图必须经 `media/uploadimg` 换成微信图库 `mmbiz.qpic.cn`（封面走 `material/add_material` 取 `thumb_media_id`）→ `push-draft.py` 推草稿只在内存替换、归档/同步 HTML 需回写 mmbiz 地址 → `draft/get` 回读校验零外链/零本地路径，以及预览防盗链 `referrerpolicy`。
  - 统一口径：COS / 外链 / 本地路径只是生成阶段的源地址或中间存储，最终地址一律为微信图库；同步修正 logo 硬规则、公共 COS 配置、占位符、输出要求、推草稿与配图各处的旧表述。

- **新增浅绿色大纲主题版（`template10-outline`）与温馨质朴去 AI 腔写作经验**
  - 基于公众号范文《暖心过冬 静待春来——肿瘤患者过冬指南》沉淀 `assets/template10-outline/`（`outline_demo_green.html` 净化版 Demo、`outline_components.html` 组件库、`outline_spec.md` 规范）。
  - 核心版式：标志性「`0X / 主题` + 双行重点标题」大纲章节头（含原稿直排极简版与柔影卡片版两变体），搭配步骤卡、暖色要点卡、渐变金句卡、2×2 网格、3 列小卡、及时就医警示卡、结尾祝福卡，适配营养、照护、研究解读及多主题综合科普。
  - 新增写作经验（`skill.md` + `outline_spec.md`）：提纲先行（四大/五大板块立骨架）→ 去掉 AI 命令式语句、不冗长繁杂、文字温馨质朴 → 人工二次润色措辞；附去 AI 腔改写对照表与四大场景大纲示范。

## v2026.12.22

### 升级要点

- **配图新增简笔画风格**（antibes-holiday，PolyForm 非商业）：触发式启用，限患者故事/情绪/人文氛围插图，医学科普默认不用、不承载医学事实。

- **配图新增抽象编辑风格**（photo-abstract-editorial，个人非商用）：触发式启用，照片保真＋抽象面板，适合故事/活动/人文正文图；极简海报与简笔画经评估不融入本轨。

- **分隔线图标无图版正式入版**：中间图标由 36×36 PNG 改为随机抽取的植物 emoji（7 枚池、一篇一枚、零外链图，规避微信外链图三类显示问题）；修复 `--seed` 与 `--no-repeat` 冲突致同 seed 不复现的问题（seed 模式不受上一篇记录影响）；`skill.md` 组件 9 同步为无图版结构。

- **融入 zine-sam-museum 配图风格轨（`skill.md` 配图生成节）**
  - 新增可选触发式 Zine 风配图：Morandi 电影海报（封面首选，主体居中兼顾 2.35:1 与 1:1）、实景拼贴（正文图）、影像蒸馏（概念图）；主体完整、中文题字程序叠字、晓强印仅限人文署名文、医学红线不变、个人非商用。

- **合并 MedLetter 场景拟物模板经验（template9-medletter）**
  - 评估社区魔改版 yangliu4525-cy/MedLetter（MIT）后提炼合并：新增 `assets/template9-medletter/`
    （`medletter_spec.md` 12 场景路由表 + `medletter_components.html` 化验单/处方笺/登机牌/
    热搜辟谣/一周药盒/治疗旅程六卡与纯 CSS 场景分隔线变体），skill.md 新增系列说明与路由。
  - 不采纳：与 template1/2/3 重叠的莫兰迪配色整套、裸 emoji 章节分隔线（弱于组件 9）、
    第三方临时 CDN logo（违反 logo 硬规则）。拟物卡带「科普拟物，非医疗文书」与示例标注。

## v2026.12.19

### 升级要点

- **官方 API 直推草稿箱（`scripts/push-draft.py`）**
  - 免去手动复制到 135 编辑器的步骤：自动把外链图 / 本地图通过 `media/uploadimg` 上传到微信图床（`mmbiz.qpic.cn`），上传永久封面素材，调用 `draft/add` 并 `draft/get` 回读校验。
  - 设计上只到草稿箱，不自动发表 / 群发 / 删草稿，正式发表由人工在公众号后台点击。
- **新增 2 万字符硬约束（`skill.md`）**
  - 明确 `draft/add` 换图床后 `<20000` 字符上限的工程控体积策略：外层 `<section>` 继承排版、连续列表合并为 `<p>` + `<br>• `、轻量化装饰分隔条、预留换图床余量（本地建议 `<=19,000` 字符），**禁止靠删减核心文字或配图凑字数**；实在超限则拆篇或改走 135 编辑器/后台手动粘贴。
  - 2026-12-19 端到端实测：《中国癌症负担与防控综述》（`template3` 翡翠绿 + Nature 摘要/6 条要点译文 + 参考长文 84 块正文零删减 + 5 张论文配图）经精简后换图床实测 **19,158 字符**，推草稿成功并回读一致。
- **可选触发式 AI 配图与明确后端路由（`skill.md` + `scripts/prepare-images.py`）**
  - 写入三条明确生图后端路由：Antigravity `image-generator`、Codex 原生 `image_generation`、`gemini-api -m gemini-nano-banana-3`（Nano Banana 3；已注明默认是 `2.1`，需显式传 `-m`，且实测返回 JPEG 建议用 `.jpg` 后缀，11 秒出图）。
  - 明确 `scripts/prepare-images.py` 只是 macOS `sips` 后处理工具，负责裁剪 / 缩放 / 压到 `<1MB`（正文宽 1080、封面 `900×383`、方图 `1080×1080`），不负责生图。
- **社区授权引导与一键上手提示词（`README.md`）**
  - 在 README 与 Agent 使用说明中明确：缺 `~/mp-<账号>-wechat.env` 或报 `40164` 时，Agent 应主动提醒使用者找社区管理员申请 **出口 IP 白名单 + `AppID` / `AppSecret`**（本地保存，不经聊天传输）。
  - 新增「社区成员一键上手 / 升级提示词（2026-12 最新版）」与「2026-12 升级要点」，并提醒避免误加载 `~/.agent/skills/` 下的旧版副本。
- **新模板与硬校验升级（累计）**
  - 新增 `template_bm`（前沿速递杂志风，橙 / 紫 / 绿三色）和 `actionlist`（行动清单步骤风，六色）。
  - 全模板头部 logo 统一为绝对地址 `xyb.png`（防微信编辑器二次编码 404）。
  - `verify-article.py` 覆盖 10 项全检（含 foot 五件套与图片 URL 可移植性）。

## 早期提交摘要（参考）

- `2e93a4d` feat(images): 可选触发式配图生成，封面 2.35:1 + 1:1 安全区，医学红线
- `44446fa` feat(draft): 官方 API 推送草稿箱，外链图换微信图床，2 万字符硬校验
- `ad95172` feat(actionlist): 新增 actionlist 行动清单风模板系列（六色）
- `d6f493b` fix(logo): 统一 logo 为完整 https 绝对地址，禁止本地相对路径
- `2543c4f` feat(template_bm): 新增 bm 前沿速递风模板系列（橙/紫/绿三色）
