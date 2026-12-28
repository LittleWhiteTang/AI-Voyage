# AI 环游（AI Voyage）

[![License: MITNC-1.0](https://img.shields.io/badge/License-MIT_%2B_NO_CLAUDE_(MITNC--1.0)-red.svg)](LICENSE)

**简体中文** | [English](README.en.md)

> **人歇 AI 游 · 领域无关的个性化自主探索引擎 + 3D 互动数字群岛图鉴**  
> 零外部 Python 依赖 · 本地离线 Three.js 3D 园区 · 0-Token 本地粗排 · 70/20/10 防茧房算法 · 三档 Token 预算软熔断 · 一源多出工作流

---

## 3D 互动群岛预览（离线双击即开）

### ☀️ 晴空微缩园区全景（支持旋转 / 缩放 / 点击建筑呼叫飞艇）

![AI 环游 3D 互动数字生态群岛 · 晴空微缩园区全景](docs/images/atlas-3d-day-overview.png)

### 🌙 星夜航道 & 任务派遣控制台（70/20/10 选版块 / 脑洞专题 / Token 护栏）

![AI 环游 3D 互动数字生态群岛 · 星夜航道与任务派遣控制台](docs/images/atlas-3d-night-dispatch.png)

---

## 这是什么？

人需要休息，但 AI 可以按你的目标持续替你“网上冲浪”——却又不该无目的地乱逛或无限烧 Token。

**AI 环游（AI Voyage）** 是一套开箱即用、可适配任意行业与岗位（研发、架构师、产品经理、咨询顾问、研究者、内容创作者）的 **AI Agent 自主探索与内容沉淀框架**：

```mermaid
flowchart LR
    P["四源脱敏画像<br/>(个人简介 / 团队档案 / 白名单目录 / 对话主题)"] -->|0 Token| G["interest_graph.json<br/>(精准分 vs 盲区补齐分)"]
    G -->|70/20/10 算法 + Token 护栏| M["mission_planner.py<br/>(默认静默 / 选版块 / 脑洞专题 / 自由输入)"]
    M -->|0 Token 粗排压缩| S["scout_engine.py<br/>(GitHub + HN + 账本去重 + 分层保底)"]
    S -->|受控 LLM 核查 ≤ 40k/100k/200k| B["侦察简报 + 翻牌深潜<br/>(一源多出 5 份多渠道文稿)"]
    B --> A["3D 互动生态群岛<br/>(atlas/index.html 离线秒开)"]
```

## 核心特性

1. **四源融合“意图大脑” + 严格隐私保护**：
   - 支持融合个人简介、组织/团队能力档案、显式授权的本地白名单目录以及近期对话主题。
   - **隐私铁律**：本地文档与对话仅在内存中映射为 `config/concept_taxonomy.json` 中定义的公开脱敏主题分，绝不将原始文本、客户名称或私人标题写入图谱或 3D 页面；`.gitignore` 默认屏蔽全部私人配置文件。
2. **70 / 20 / 10 防信息茧房探索算法**：
   - **70% 精准狙击（Exploit）**：紧扣你近期高频焦点与核心领域；
   - **20% 盲区补齐（Adjacent Explore）**：自动识别对你很重要但近期曝光偏低的互补领域，通过分层保底配额防止被超高星通用项目挤掉；
   - **10% 黑马破圈（Serendipity）**：捕捉全网近期破圈新物种；叠加时间衰减与跳过冷却。
3. **四态自由派遣 + 无人值守默认**：
   - 支持 **勾选探索版块 / 一键生成临时脑洞专题 / 自由输入方向 / 什么都不选直接按默认 70/20/10 跑**（完美适配深夜定时自动巡航）。
4. **0-Token 本地粗排 + 三档 Token 上限与 80% 软熔断**：
   - 抓榜、去重、画像匹配全部在本地 Python 完成（0 Token），仅将 Top 10–15 压缩摘要交给大模型核查；
   - 内置三档建议预算：**🟢 经济夜巡 `40k`**（夜间默认，最多 4 次联网核查）、**🔵 标准侦察 `100k`**、**🟣 旗舰预深潜 `200k`**，达到 80% 软熔断立即收敛落盘。
5. **离线 3D 互动生态群岛地图（`atlas/index.html`）**：
   - 内置离线 Three.js，无需 CDN、无需后端，直接双击打开；
   - 中央旋转灯塔母港 + 4 座完全可改名的 3D 主题岛屿 + 拱桥数据流 + 会自动飞往被点击建筑的 3D 领航飞艇 + **☀️ 晴空 / 🌅 日落 / 🌙 星夜** 三套光影切换；
   - 宝藏在待翻牌时为**探险信标亭**，完成深潜后自动升级为带金色光柱的**点亮纪念塔**；
   - 内置 **🎯 派遣出征 & 画像雷达** 侧边控制台，可视化查看精准/补盲双色权重并一键生成出征指令。
6. **两段式“侦察 → 翻牌深潜”一源多出**：
   - 选定心仪宝藏后执行分级实测（Level A 隔离沙箱试跑 / Level B 源码级深度体检，绝不编造结果），并基于 `templates/` 一次产出 5 份结构化交付物（核心事实档案、第一人称故事长文、社媒/短视频脚本、方案/Demo/培训卡、PPT 分页故事板）。

---

## 3 分钟快速上手

> 环境要求：仅需 **Python 3.9+**（零第三方 pip 依赖）与任意现代浏览器。

### 第 1 步：先逛逛 3D 生态群岛（含开箱示例）

直接用浏览器双击打开：

```text
atlas/index.html
```

你可以左键旋转、滚轮缩放、右键平移、切换 **晴空 / 日落 / 星夜**，点击任意 3D 建筑呼叫飞艇飞过去，或点击右上角 **🎯 派遣出征** 体验任务控制台与画像雷达。

### 第 2 步：定制你自己的领域地图与个人画像

1. **自定义 4 座岛屿与主题词典**：编辑 [config/voyage_config.json](config/voyage_config.json) 和 [config/concept_taxonomy.json](config/concept_taxonomy.json)，把岛屿名称、检索词、概念词典改成你所在的任意领域（AI、后端、前端、硬件、生物计算、金融、设计等皆可）。
2. **填入个人/团队背景（本地隐私，不会被 Git 提交）**：
   ```bash
   cp profile/personal_bio.example.md profile/personal_bio.md
   cp profile/organization_profile.example.md profile/organization_profile.md
   ```
   按需编辑 `profile/explorer_profile.yaml`（可选加入 `authorized_folders` 本地白名单目录、调整 70/20/10 比例与 Token 预算档位）。
3. **清空开箱示例数据**：
   ```bash
   python scripts/ledger_manager.py reset
   ```

### 第 3 步：运行 0-Token 画像刷新、任务规划与首次侦察

```bash
# 1. 0-Token 聚合画像并生成脱敏兴趣图谱
python scripts/profile_engine.py build

# 2. 生成 70/20/10 探索任务书与 Token 护栏（不传参即走默认；支持 --domains / --ideate / --custom / --budget）
python scripts/mission_planner.py

# 3. 0-Token 执行全网初筛、账本去重与 70/20/10 分层保底重排
python scripts/scout_engine.py --mission data/missions/latest_mission_plan.json --output data/scouts/raw_latest.json

# 4. 刷新 3D 互动生态群岛
python scripts/build_atlas.py
```

### 搭配 AI Coding Agent 使用（推荐）

本仓库内置标准 Agent Skill（[.agents/skills/ai-voyage/SKILL.md](.agents/skills/ai-voyage/SKILL.md)）与 [AGENTS.md](AGENTS.md)，兼容各类支持 `AGENTS.md` 与 Agent Skills 规范的 AI Agent 工具：

- 对 Agent 说 **“出发环游”** → 自动按默认 70/20/10 + 40k 经济档完成侦察、口碑核验并刷新 3D 地图；
- 对 Agent 说 **“深潜 #1”** → 自动完成分级实测并一次产出 5 份多渠道文稿，在 3D 岛上点亮金色纪念塔；
- 配合定时自动化功能（如每晚或每周一/三/五凌晨触发 `--unattended` 模式），即可真正实现 **“人歇 AI 游”**。

---

## 项目结构

```text
AI-Voyage/
├── AGENTS.md                         # 通用 Agent 协作约定
├── .agents/skills/ai-voyage/SKILL.md # 标准 Agent Skill 工作流
├── config/
│   ├── voyage_config.json            # 4 座岛屿名称、配色与检索策略配置（可完全自定义）
│   └── concept_taxonomy.json         # 可插拔脱敏概念词典（可替换为任意行业）
├── profile/
│   ├── explorer_profile.yaml         # 算法配比、白名单开关与三档 Token 护栏
│   ├── personal_bio.example.md       # 个人画像模板（正式版已入 .gitignore）
│   └── organization_profile.example.md # 团队/组织能力模板（正式版已入 .gitignore）
├── scripts/
│   ├── profile_engine.py             # 0-Token 四源脱敏画像计算器
│   ├── mission_planner.py            # 70/20/10 任务规划、脑洞专题与 Token 护栏器
│   ├── scout_engine.py               # 0-Token GitHub/HN 抓取、去重与分层配额重排
│   ├── ledger_manager.py             # 历史去重账本管理（ingest / mark-deep-dived / reset）
│   └── build_atlas.py                # 离线 3D 生态群岛园区构建脚本
├── templates/                        # 侦察简报 + 5 份一源多出标准模板
├── data/                             # 账本与侦察结构化数据
├── scouts/                           # 历次人类可读侦察简报
├── expeditions/                      # 每期翻牌深潜交付包
├── sandbox/                          # Level A 轻量隔离实测区
└── atlas/
    ├── index.html                    # 本地离线 3D 生态群岛（双击打开）
    └── vendor/three.min.js           # 离线 Three.js 运行时
```

## License

本项目采用 **[MIT + NO CLAUDE License (MITNC-1.0)](LICENSE)**（`SPDX-License-Identifier: LicenseRef-MITNC-1.0`）：对所有非排除方完全开放标准 MIT 许可权限（自由使用、修改、商用、分发），同时保留对 Excluded Party 的全部权利及文本与数据挖掘（TDM）退出声明。详情请见 [LICENSE](LICENSE)。
