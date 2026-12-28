# AI Voyage (AI 环游)

[![License: MITNC-1.0](https://img.shields.io/badge/License-MIT_%2B_NO_CLAUDE_(MITNC--1.0)-red.svg)](LICENSE)

**English** | [简体中文](README.md)

> **Explore while you sleep — a domain-agnostic autonomous AI scout engine paired with an offline 3D interactive archipelago map.**  
> Zero external Python dependencies · Offline Three.js 3D campus · 0-Token local pre-ranking · 70/20/10 anti-echo-chamber planning · 3-tier Token budget soft-stop · Single-source multi-channel content pipeline

---

## 3D Interactive Archipelago Preview (Offline, Double-Click to Open)

### ☀️ Sunlit Diorama Overview (Orbit, Zoom, Pan & Click Any Landmark to Summon the Airship)

![AI Voyage 3D Interactive Archipelago — Sunlit Diorama Overview](docs/images/atlas-3d-day-overview.png)

### 🌙 Night Harbor & Mission Dispatch Console (70/20/10 Sector Picker, Brainstorm Ideas & Token Guardrails)

![AI Voyage 3D Interactive Archipelago — Night Harbor and Mission Dispatch Console](docs/images/atlas-3d-night-dispatch.png)

---

## What Is AI Voyage?

Humans need rest, while AI agents can keep "surfing the web" for high-signal open-source projects, skills, and developer tools — without wandering aimlessly or burning unbounded tokens.

**AI Voyage** is an extensible, domain-agnostic autonomous discovery and knowledge-synthesis framework built for **engineers, architects, product managers, consultants, researchers, and technical creators**:

```mermaid
flowchart LR
    P["4-Source Sanitized Profile<br/>(Bio / Org Dossier / Whitelist Folders / Chat Themes)"] -->|0 Token| G["interest_graph.json<br/>(Exploit vs. Blindspot Scores)"]
    G -->|70/20/10 Planner + Token Cap| M["mission_planner.py<br/>(Silent Default / Domains / Ideas / Custom)"]
    M -->|0-Token Pre-Rank & Dedup| S["scout_engine.py<br/>(GitHub + HN + Ledger Dedup + Stratified Quotas)"]
    S -->|Budgeted LLM Verification ≤ 40k/100k/200k| B["Scout Brief + Deep-Dive<br/>(5 Multi-Channel Deliverables)"]
    B --> A["3D Interactive Archipelago<br/>(atlas/index.html — Works Offline)"]
```

## Key Features

1. **4-Source Sanitized "Intent Brain" (Privacy-First)**
   - Fuses your personal bio, organization/team capabilities, explicitly whitelisted local folders, and optional recent conversation themes.
   - **Strict privacy boundary:** local files and titles are mapped in-memory strictly into neutral concept buckets defined in `config/concept_taxonomy.json` — raw private text, client names, or personal titles are never persisted to the interest graph or 3D map, and `.gitignore` protects all private profile files by default.
2. **70 / 20 / 10 Anti-Echo-Chamber Algorithm**
   - **70% Exploit:** targets your highest-priority active domains and recent focus concepts;
   - **20% Adjacent Explore (Blindspot Fill):** detects core domains you rarely touched recently and guarantees stratified quota slots so niche gems aren't crowded out by mega-star repos;
   - **10% Serendipity:** reserves bandwidth for breakout open-source projects across the broader ecosystem, paired with recency cooldown decay.
3. **4-Mode Mission Dispatch with Zero-Friction Default**
   - Pick specific islands, click **Brainstorm Ideas** for cross-domain prompts, enter any custom topic, or **choose nothing** — unattended/silent runs automatically default to your personalized `70/20/10` plan + `eco (40k)` budget.
4. **0-Token Local Pre-Ranking & 3-Tier Token Budget Guardrails**
   - Crawling, deduplication, and personalized scoring happen locally in pure Python (`0 Tokens`), handing only a compact Top 10–15 shortlist to the LLM.
   - Three explicit Token budget tiers with an **80% soft-stop convergence rule**:
     - 🟢 **Eco Night-Shift (default):** `40,000` Tokens hard cap (`32k` soft stop, ≤ 4 web checks)
     - 🔵 **Standard Deep Scout:** `100,000` Tokens hard cap (`80k` soft stop, ≤ 8 web checks + Top 3 repo reads)
     - 🟣 **Flagship Scout + Pre-Deep-Dive:** `200,000` Tokens hard cap (`160k` soft stop, auto-drafts the `#1` dossier)
5. **Offline 3D Interactive Archipelago (`atlas/index.html`)**
   - Powered by a locally bundled Three.js runtime — no CDN, no backend, opens directly via `file://`.
   - Features a central rotating lighthouse hub, 4 fully renamable 3D theme islands, arched data-shuttle bridges, a 3D Explorer Airship that flies over any landmark you click, and one-click **☀️ Day / 🌅 Sunset / 🌙 Night** lighting.
   - Candidate discoveries appear as **Beacon Pavilions** and upgrade automatically into **Illuminated Golden Monuments** once deep-dived.
   - Includes a slide-over **🎯 Mission Dispatch Console & Profile Radar** drawer.
6. **Two-Stage "Scout → Deep-Dive" Single-Source Multi-Channel Pipeline**
   - Pick any treasure from a Scout Brief to run tiered verification (**Level A** isolated sandbox run / **Level B** source-level deep audit — never fabricating unverified results) and generate 5 aligned deliverables from `templates/`:
     - Core Fact Dossier (`01_dossier.md`)
     - Narrative Exploration Article (`02_story_article.md`)
     - Social Posts & 60–90s Video Script (`03_social_and_video.md`)
     - Solution, 5-Min Demo & Workshop Card (`04_solution_and_demo_card.md`)
     - Presentation Storyboard (`05_presentation_storyboard.md`)

---

## 3-Minute Quick Start

> Requirements: **Python 3.9+** (zero third-party pip packages) and any modern browser.

### Step 1: Explore the 3D Archipelago Right Away

Double-click to open in your browser:

```text
atlas/index.html
```

Left-drag to orbit, scroll to zoom, right-drag to pan, switch between **Day / Sunset / Night**, click any 3D landmark to summon the airship, or open **🎯 派遣出征 (Mission Dispatch)** in the top-right bar.

### Step 2: Customize Domains & Your Private Profile

1. **Rename the 4 islands & concept taxonomy for your own field:** edit [config/voyage_config.json](config/voyage_config.json) and [config/concept_taxonomy.json](config/concept_taxonomy.json) (works for software engineering, hardware, biotech, finance, design, research, or any domain).
2. **Add your private bio & team profile (git-ignored automatically):**
   ```bash
   cp profile/personal_bio.example.md profile/personal_bio.md
   cp profile/organization_profile.example.md profile/organization_profile.md
   ```
   Optionally adjust `authorized_folders`, `70/20/10` ratios, and Token budget tiers in [profile/explorer_profile.yaml](profile/explorer_profile.yaml).
3. **Clear the starter demo landmarks:**
   ```bash
   python scripts/ledger_manager.py reset
   ```

### Step 3: Run Your First 0-Token Profile Sync, Plan & Scout

```bash
# 1. Build your sanitized interest graph (0 Tokens)
python scripts/profile_engine.py build

# 2. Generate a 70/20/10 mission plan with Token guardrails (supports --domains / --ideate / --custom / --budget)
python scripts/mission_planner.py

# 3. Run 0-Token GitHub + HN pre-ranking, deduplication & stratified quota selection
python scripts/scout_engine.py --mission data/missions/latest_mission_plan.json --output data/scouts/raw_latest.json

# 4. Rebuild the offline 3D Archipelago map
python scripts/build_atlas.py
```

### Pairing with AI Coding Agents (Recommended)

This repository includes a standard Agent Skill ([.agents/skills/ai-voyage/SKILL.md](.agents/skills/ai-voyage/SKILL.md)) and [AGENTS.md](AGENTS.md) compatible with AI coding agents supporting `AGENTS.md` / Agent Skills:

- Prompt **"Start a voyage scout"** → runs the 70/20/10 planner & 40k eco-budget verification, writes the Scout Brief, updates the dedup ledger, and adds new 3D landmarks to `atlas/index.html`.
- Prompt **"Deep-dive #1"** → runs tiered verification, produces all 5 multi-channel documents, and upgrades the landmark into an illuminated golden monument.
- Hook up your agent's scheduler with `--unattended` for overnight cruises so fresh discoveries are waiting on your 3D islands every morning.

---

## Project Structure

```text
AI-Voyage/
├── AGENTS.md                           # Generic agent collaboration rules
├── .agents/skills/ai-voyage/SKILL.md   # Standard Agent Skill workflow
├── config/
│   ├── voyage_config.json              # Customizable 4-island map & search queries
│   └── concept_taxonomy.json           # Pluggable sanitized concept buckets
├── profile/
│   ├── explorer_profile.yaml           # Algorithm ratios, whitelist switch & Token tiers
│   ├── personal_bio.example.md         # Personal profile template (private copy git-ignored)
│   └── organization_profile.example.md # Team/org profile template (private copy git-ignored)
├── scripts/
│   ├── profile_engine.py               # 0-Token 4-source sanitized profile builder
│   ├── mission_planner.py              # 70/20/10 planner, idea generator & Token guardrail
│   ├── scout_engine.py                 # 0-Token GitHub/HN scout, dedup & stratified ranker
│   ├── ledger_manager.py               # Dedup ledger CLI (ingest / mark-deep-dived / reset)
│   └── build_atlas.py                  # Offline 3D Archipelago HTML builder
├── templates/                          # Scout brief + 5 multi-channel deliverable templates
├── docs/images/                        # 3D Archipelago preview screenshots
├── data/                               # Ledger & structured scout outputs
├── scouts/                             # Human-readable scout briefs
├── expeditions/                        # Completed deep-dive deliverable bundles
├── sandbox/                            # Isolated Level A test runs
└── atlas/
    ├── index.html                      # Offline 3D interactive archipelago
    └── vendor/three.min.js             # Bundled Three.js runtime
```

## License

This project is licensed under the **[MIT + NO CLAUDE License (MITNC-1.0)](LICENSE)** (`SPDX-License-Identifier: LicenseRef-MITNC-1.0`). Standard MIT permissions (free use, modification, commercial use, and distribution) apply to everyone except Excluded Parties as defined in Section 2, with express reservation of rights and Text & Data Mining (TDM) opt-out. See [LICENSE](LICENSE) for full terms.
