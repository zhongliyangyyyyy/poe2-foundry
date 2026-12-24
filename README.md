<p align="center">
  <img src="assets/poe2-foundry-readme-banner.jpg" alt="PoE2 Foundry (P2F) Banner" width="100%" />
</p>

<p align="center">
  <strong>English</strong> &nbsp;|&nbsp; <a href="README_ZH.md">简体中文</a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.9%2B-C29B61?style=flat-square&logo=python&logoColor=ECEEF2&labelColor=16181C" alt="Python 3.9+" height="22" />&nbsp;
  <img src="https://img.shields.io/badge/Dependencies-Zero%20Third--Party-5AB3AC?style=flat-square&labelColor=16181C" alt="Zero Dependencies" height="22" />&nbsp;
  <img src="https://img.shields.io/badge/Architecture-Domain%20Agent%20Harness-C29B61?style=flat-square&labelColor=16181C" alt="Domain Agent Harness" height="22" />&nbsp;
  <img src="https://img.shields.io/badge/Data-poe2db.tw%20EN%20%2B%20CN-8B92A0?style=flat-square&labelColor=16181C" alt="poe2db.tw EN + CN" height="22" />&nbsp;
  <img src="https://img.shields.io/badge/MCP-Stdio%20Server-5AB3AC?style=flat-square&labelColor=16181C" alt="MCP Stdio Server" height="22" />&nbsp;
  <img src="https://img.shields.io/badge/License-MIT-78B886?style=flat-square&labelColor=16181C" alt="MIT License" height="22" />
</p>

<p align="center">
  <strong>P2F (PoE2 Foundry)</strong> is a <strong>Local-First Domain Agent Harness &amp; Full Offline Atlas Workbench</strong> for <em>Path of Exile 2</em>.<br/>
  Zero third-party dependencies — powered purely by Python's standard library. Combines complete item modifiers, uniques, 1–40 skill level tables, an interactive passive tree planner, deterministic BFS pathfinding, crafting odds, and multi-specialist AI reasoning with instant <strong>EN / 中文</strong> global switching.
</p>

---

## Interface Preview (English Mode)

<table>
  <tr>
    <td width="50%" align="center">
      <img src="assets/screenshots/en-multi-expert-demo.jpg" alt="PoE2 Foundry Multi-Specialist Theorycrafting and Live Skill Linking" width="100%" /><br/>
      <sub><b>Multi-Specialist Synthesis + Live Atlas Linking</b>: 4 specialists query the local PoE2 DB in parallel (26 queries in 8.6s), auto-linking Uniques, Skills, Bases &amp; Passives directly to the right-hand detail card</sub>
    </td>
    <td width="50%" align="center">
      <img src="assets/screenshots/en-passive-planner.png" alt="Interactive PoE2 Passive Skill Tree Planner" width="100%" /><br/>
      <sub><b>Interactive Passive Tree Planner</b>: 5,400+ nodes with click-to-allocate BFS pathing, 123 passive + 8 ascendancy point counters, live stat aggregation, anoint markers, and JSON/#build sharing</sub>
    </td>
  </tr>
  <tr>
    <td width="50%" align="center">
      <img src="assets/screenshots/en-skills-atlas.png" alt="PoE2 Skills & Supports Atlas with Tag Filtering" width="100%" /><br/>
      <sub><b>Full Skills &amp; Supports Atlas</b>: 1,170+ active/support/spirit gems rendered smoothly with multi-tag AND filtering, 1–40 Level Effect tables, Recommended Supports, and Supported By links</sub>
    </td>
    <td width="50%" align="center">
      <img src="assets/screenshots/en-settings-center.png" alt="Harness Settings Center, Custom Providers & ChatGPT OAuth" width="100%" /><br/>
      <sub><b>Harness Settings Center</b>: Configure OpenAI-compatible providers, custom proxies/Ollama, official Sign in with ChatGPT OAuth, context window budget, and 18 hot-tunable agent limits</sub>
    </td>
  </tr>
</table>

---

## Key Features

- **Deterministic Agent Harness — Not Generic RAG**
  - PoE2 theorycrafting demands **100% recall** (never missing a build-enabling unique or modifier), **exact numeric ranking** (Level 20/40 skill multipliers & spell base damage), **graph shortest paths** (BFS passive routing), and **exact crafting roll probabilities** (including mutually exclusive mod families and shared Desecrated + Otherworldly weight pools).
  - P2F loads the entire structured JSONL/JSON database in memory and exposes **26 deterministic Python tools** with `require_tool_first` guardrails — eliminating PoE1 cross-contamination and number hallucination at the root.
- **Screenshot Vision Recognition & Opt-in Per-Image Review**
  - Attach, paste, or drag-and-drop up to 3 PoE2 screenshots (gear tooltips, character stats, skill gems, passive tree) directly into the chat composer.
  - Runs a single dedicated vision pass (OpenAI Chat Completions, OpenAI Responses / ChatGPT OAuth, or Anthropic Messages) with optional per-image review & local mod candidate matching before forwarding clean text evidence to the build specialists. Supports an optional dedicated Vision Base URL & API Key for text-only primary models like DeepSeek.
- **Native Bilingual Support (Global `EN / 中` Switching)**
  - Click **`EN`** in the top bar (or open `http://127.0.0.1:8765/?lang=en`) to switch the entire UI, all 9 offline atlas panels, passive tree, AI system prompt, specialist prompts, custom reasoning guide (`output/custom_logic.en.md`), and MCP Server to English **without restarting**.
  - Chinese community slang normalization is automatically bypassed in English mode so standard PoE2 terms are never altered.
- **Model-Agnostic AI & Multi-Specialist Engine**
  - **Single Agent**: Fast, precise lookup, mechanic Q&A, passive pathing, and crafting odds.
  - **Multi-Specialist Deep Build**: 4 parallel specialists (`Mechanics`, `Skills & Supports`, `Gear & Crafting`, `Passive Tree`) query the local database concurrently and synthesize a conflict-free build plan.
  - Works with **any OpenAI-compatible API** (OpenAI, DeepSeek, Qwen, SiliconFlow, custom proxies, local Ollama) with per-provider isolated API keys, optional **Fast Model** for sub-specialists, plus **official Sign in with ChatGPT (OAuth)** for Plus/Pro subscribers.
- **Built-in Local MCP Server (Claude Code / Cursor / Codex CLI)**
  - Expose all 26 deterministic PoE2 offline database tools over standard MCP stdio (JSON-RPC 2.0) with zero dependencies — run `python3 mcp_server.py --lang en` (or set `P2F_LANG=en`) to plug P2F directly into your favorite coding/AI client.
- **Three-Pane Obsidian Foundry Workbench**
  - **Left Rail**: Multi-conversation history (rename/switch/delete) + Settings Center (Models & API, optional Vision Settings, Search & Agent Limits, Data & Updates).
  - **Center Pane**: AI chat with screenshot upload, live elapsed timer, collapsible tool-call & specialist traces, one-click stop, Concise/Detailed toggle, and auto-linked clickable chips with full hover tooltips for every mentioned Unique, Skill, Base, and Passive node.
  - **Right Atlas**: Full offline encyclopedia (`Uniques` with instant hover full-card tooltips / `Modifiers` / `Bases` / `Crafting` / `Skills` / `Passive Tree` / `Ascendancy` / `Anoints` / `Endgame: Monster Mods, Pinnacle Bosses, Socketables, Atlas Passives, Spectres, Monster Stats 1–100, Catalysts, Quest Permanent Rewards, Waystones, Game Constants` / `Logic`).
- **Manual Release Checks & Desktop Shortcut**
  - Check upstream GitHub Releases on demand. This security-hardened fork disables in-app code replacement; review and update the fork through Git, then restart.
  - One-click desktop launcher generator for macOS, Windows, and Linux (`python3 shortcut.py`).

---

## Architecture

```mermaid
flowchart LR
    U[Three-Pane Web UI] --> M{Mode}
    M -->|Single Agent| S[Single Agent Tool Loop]
    M -->|Multi-Specialist| E[4 Parallel Specialists]
    E --> SYN[Lead Architect Synthesizer]

    S --> T[Deterministic Python Tools]
    E --> T

    subgraph T[Deterministic Tools & Guardrails]
      direction TB
      T1[search_mechanism Cross-Database Stacking/Conversion]
      T2[search_uniques / mods / bases / vaal / crafting]
      T3[rank_skills_by_level Level 1-40 Ranking]
      T4[shortest_passive_path Undirected BFS Routing]
      T5[calc_mod_probability Exact Weight Probability]
    end

    T --> DB[(Offline Bilingual DB: output/ & output/en/)]
    S --> LINK[Auto-Link Uniques / Skills / Bases / Passives]
    SYN --> LINK
    LINK --> U
```

---

## Built-in Offline English Database (`output/en/`)

All English datasets are structured from `poe2db.tw/us/` and the official PoE2 passive tree (`raw_tree_ggg.json`), sharing local icons/artwork with zero duplication:

| Module | Scale | Highlights |
| :--- | :--- | :--- |
| **Item Modifiers** | `23,539` rows (`81` categories) | Prefix/Suffix/Corrupted/Desecrated/Otherworldly/Essence/Socketable, iLvl, weight, mod family, tags |
| **Base Item Types** | `1,826` bases (`35` slots) | Sort by physical DPS, Armour, Evasion, ES, Ward, Crit, APS, Block, Spirit, plus implicits & granted skills |
| **Vaal Corrupted Enchants** | `343` enchants (`31` slots) | Shared Normal/Magic/Rare/Unique Vaal Orb corruption pools per slot |
| **Crafting Currencies** | `56` items & omens | Rarity upgrades, targeted affix manipulation, Desecration bones, and 27 Crafting Omens |
| **Unique Items** | `512` uniques + artwork | Full hover cards on list & chat links, Cultivated/mutated mod pools, and custom user tags |
| **Skills & Supports** | `1,106` gems + icons | Active/Support/Spirit/Item skills, `1–40` Level Effect tables, Recommended Supports, Lineage Support drop sources |
| **Passive Skill Tree** | `5,592` nodes / `6,604` edges | All 12 individual classes with class-specific start overrides, true `(x, y)` coordinates, BFS shortest path |
| **Ascendancies** | `27` ascendancies | Portraits, BFS-depth prerequisite trees, and 8-point planning |
| **Liquid Emotions & Anoints** | `27` emotions / `957` recipes | Full 3-emotion recipes with anoint-only notable markers |
| **Official Keyword Glossary** | `897` keywords | Instant hover tooltips across item and skill cards |
| **Endgame Encyclopedia** | `24` bosses / `591` monster mods / `100` monster stat levels / `262` spectres / `274` atlas passives / `26` catalysts | Pinnacle boss drop tables, Bind Spectre / Tame Beast spirit costs, Atlas 1.0 tree, Catalysts |
| **Quest Rewards, Waystones & Constants** | `80` quest rewards / `162` waystones / `530` game constants | Permanent campaign bonuses (+Res/+Spirit/+Life/+Charms), Waystone mods & resist penalties, core Game Constants & 1–100 XP table |

---

## Quick Start

### 1. Requirements
- **Python 3.9+** (Zero third-party dependencies — no `pip install` needed)

### 2. Clone & Launch
```bash
git clone https://github.com/zhongliyangyyyyy/poe2-foundry.git
cd poe2-foundry

# Option A (Recommended): Launch and open in English directly
python3 web_ui.py --no-browser
# Then open http://127.0.0.1:8765/?lang=en  (or click "EN" in the top bar)

# Option B: Double-click launcher
#   - macOS:   start.command
#   - Windows: start.bat

# Option C: Create a desktop shortcut icon
python3 shortcut.py
```

> Default port is `8765`. If busy, P2F automatically selects the next available port (up to 20 attempts) and prints the URL. You can also specify `PORT=9000 python3 web_ui.py`.

### 3. Configure AI Provider (Optional — Offline Atlas Works Without Any API Key)
- Click **Settings** (bottom-left) → **Models & API**:
  - Choose a preset provider (**OpenAI**, **DeepSeek**, **Qwen**, **SiliconFlow**), click **+ Add Provider** for any OpenAI-compatible proxy / **Ollama**, or use **Sign in with ChatGPT (Official OAuth)**.
  - Or copy `.env.example` to `.env` and set `API_KEY`, `BASE_URL`, and `MODEL`.
  - Keys entered in the UI are held in page memory, scoped to the selected provider and exact Base URL, and cleared on reload. Old browser-stored keys are removed. Rotate any keys previously used with an unpatched version.
  - For persistent configuration, use a local `.env` with an explicit HTTPS Base URL (HTTP is allowed only for loopback models). The loader sets Unix file permissions to 0600. `OPENAI_API_KEY` defaults to the official OpenAI endpoint unless `OPENAI_BASE_URL` is explicitly set.
  - Requests containing credentials reject redirects. AI requests still send your question, retrieved game data and any supplied screenshots to the selected model provider. Keep the service on loopback and use a dedicated limited key.


### 4. Use as an English MCP Server (Claude Code / Cursor / Codex CLI)
```bash
# Print ready-to-paste MCP client configuration
python3 mcp_server.py --print-config

# Run directly in English mode
python3 mcp_server.py --lang en
# Or via environment variable:
P2F_LANG=en python3 mcp_server.py
```

Example `mcp.json` for Claude Code / Cursor:
```json
{
  "mcpServers": {
    "poe2-foundry": {
      "command": "python3",
      "args": ["/absolute/path/to/poe2-foundry/mcp_server.py", "--lang", "en"]
    }
  }
}
```

---

## Refreshing Offline Data & Running Tests

### Refresh English Datasets (for New Leagues / Patches)
```bash
python3 scrape_poe2db_en.py                # Rebuild all English datasets into output/en/
python3 scrape_poe2db_en.py mods uniques   # Rebuild specific modules only
python3 scrape_poe2db_en.py --force        # Ignore local HTML cache and re-fetch
```

### Run Tests & Data Integrity Check
```bash
python3 -m unittest discover -s tests -t .
python3 data_health.py --quiet
```

---

## Project Structure

```text
poe2-foundry/
├── web_ui.py                 # Local HTTP server, bilingual DB pool & API routes
├── web_ui.html               # Three-pane Obsidian Foundry UI with instant ZH / EN switching
├── agent_demo.py             # Bilingual ModDatabase, 16 deterministic tools & single-agent loop
├── multi_agent.py            # 4-specialist parallel collaboration engine & synthesizer
├── mcp_server.py             # Zero-dependency MCP stdio server (--lang en / zh)
├── chatgpt_oauth.py          # Official Sign in with ChatGPT OAuth flow
├── scrape_poe2db_en.py       # Unified concurrent English scraper -> output/en/
├── scrape_poe2db_*.py        # Chinese dataset scrapers -> output/
├── data_health.py            # Offline database integrity checker
├── updater.py                # Zero-dependency GitHub Releases in-place updater
├── shortcut.py               # Cross-platform desktop shortcut generator
├── tests/                    # Zero-dependency regression test suite (unittest)
├── assets/                   # Banners, icons, and EN/CN UI screenshots
└── output/                   # Offline databases (output/ for ZH, output/en/ for EN)
```

---

## Changelog & License

- See [CHANGELOG.md](CHANGELOG.md) for release history.
- Source code is licensed under the [MIT License](LICENSE).
- **Game Data Notice**: All *Path of Exile 2* game text, stats, and artwork are the property of **Grinding Gear Games**. Offline data is structured from **[poe2db.tw](https://poe2db.tw/us/)** for personal theorycrafting and educational use only.
