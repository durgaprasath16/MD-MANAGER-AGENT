# MD-MANAGER-AGENT (v4.0)

**MD (Master Director & Project Team Lead)** — an autonomous, plug-and-play multi-agent manager & Antigravity plugin suite featuring **3 Daily-Updated Signature Inside Agents**, **12+ Connected Specialist Plugin Agents**, dynamic skill routing, and a **Compulsory ≥ 9.8 / 10.0 Dual-Rating Redo Loop** that independently evaluates **both MD and every subagent** on every process.

---

## Core Architecture

```text
                         ┌─────────────────────────────────────────┐
                         │         MD (Master Director)            │
                         │  Dynamic Skill Selection & Sectioning   │
                         │   Daily Live Web & Social Awareness     │
                         └───────────────────┬─────────────────────┘
                                             │
        ┌────────────────────────────────────┼────────────────────────────────────┐
        ▼                                    ▼                                    ▼
┌───────────────────────┐        ┌───────────────────────┐        ┌──────────────────────────────┐
│   Inside Agent 1      │        │   Inside Agent 2      │        │      Inside Agent 3          │
│  trend-edit-analyzer  │───────▶│ script-content-writer │───────▶│      master-checker-98       │
│ Daily Social Trends,  │        │ Daily Trending News,  │        │ COMPULSORY >= 9.8/10 GATE    │
│ B-Roll, Memes, FX,    │        │ Jokes, Current Affairs│        │ Rates BOTH MD (/10) AND      │
│ Captions & Soundtracks│        │ & Video Dialogues     │        │ Every Subagent (/10) -> REDO │
└──────────┬────────────┘        └───────────┬───────────┘        └──────────────┬───────────────┘
           │                                 │                                   │
           └────────────────────────┬────────┴───────────────────────────────────┘
                                    ▼
       ┌────────────────────────────────────────────────────────────────────────────┐
       │        12+ Connected Specialist Plugin Agents + 3 Core Primitives          │
       │  Engineering: architect, backend, frontend, security, qa-tester, devops,   │
       │               github-ops                                                   │
       │  Media & UI:  voice-audio, video-editor, animator-3d, visual-ui            │
       │  Expansion:   customization-agent (+ unlimited custom plugin slots)        │
       │  Primitives:  self, research, browser                                      │
       └────────────────────────────────────────────────────────────────────────────┘
```

---

## The 3 Non-Negotiable Laws of MD

1. **Daily Live Browsing & Social Media Awareness**: All 3 Inside Agents ground trends, B-roll, memes, captions, soundtracks, news/current affairs, and platform QA specs in fresh same-day live web/social search & browsing.
2. **Dynamic Skill Selection & Decision-Making**: MD inspects available skills dynamically (`programming-guy`, `web-app-development`, `security-audit-fix`, `voice-guy`, `video-editor-guy`, `vedio-man`, `avg-skill`, `github`, `env-setup`, `generative_ui`, `agy-customizations`, plus any future skill) and connects the exact right specialist agents in coordinated waves.
3. **Compulsory ≥ 9.8 / 10.0 Dual-Rating Redo Loop**: Every process is audited by `master-checker-98` with objective verification evidence, independently rating:
   - **MD (Master Director)**: `X.XX / 10.0`
   - **Subagent(s) Audited**: `X.XX / 10.0`
   - Any score `< 9.8 / 10.0` (or any Critical defect) triggers **`REDO_REQUIRED`** with root-cause fixes until **both MD and every subagent** genuinely clear `>= 9.8 / 10.0` (5-cycle hard-blocker circuit breaker; zero score inflation).

---

## Roster Overview (18 Ready Agents, Infinitely Expandable)

| Tier | Agents | Purpose |
| :--- | :--- | :--- |
| **3 Daily Inside Agents** | `trend-edit-analyzer`, `script-content-writer`, `master-checker-98` | Live social/edit trend blueprints, news/jokes scripts & dialogues, compulsory ≥ 9.8/10 dual QA gate |
| **3 Core Primitives** | `self`, `research`, `browser` | Sub-lead cloning, read-only deep codebase research, live web/UI browser verification |
| **7 Engineering Plugins** | `architect-agent`, `backend-agent`, `frontend-agent`, `security-agent`, `qa-tester-agent`, `devops-env-agent`, `github-ops-agent` | End-to-end architecture, backend/frontend builds, OWASP/RLS hardening, automated QA, environment setup, GitHub PR/CI |
| **4 Media & Visual Plugins** | `voice-audio-agent`, `video-editor-agent`, `animator-3d-agent`, `visual-ui-agent` | Multilingual voice/SFX/BGM (`voice-guy`), pro NLE/FFmpeg video (`video-editor-guy` / `vedio-man`), 3D Blender (`avg-skill`), interactive HTML (`generative_ui`) |
| **1 Meta Plugin** | `customization-agent` | Adds new skills, rules, hooks, or extra specialist plugin agents on demand |

---

## Installation & Usage

### 1. Use as a Native Antigravity Plugin
Clone this repository into your workspace's `.agents/plugins/` directory (or global `~/.gemini/config/plugins/`):

```bash
git clone https://github.com/durgaprasath16/MD-MANAGER-AGENT.git .agents/plugins/MD-MANAGER-AGENT
```

Antigravity automatically discovers:
- `plugin.json` — Plugin manifest
- `rules/AGENTS.md` — MD's core operating rules
- `skills/md-team-lead/SKILL.md` — Full MD v4.0 playbook
- `skills/md-team-lead/references/agent_plugins.json` — 18-agent plug-and-play registry
- `skills/md-team-lead/references/checker_rubrics.md` — Master Checker ≥ 9.8/10 technical & media QC rubrics

### 2. Run the Python CLI & Validator (Zero External Dependencies, Python 3.10+)

```bash
# Install standard package (works from any directory) or editable (-e .)
pip install .

# List all 18 agents (3 Inside + 3 Built-in + 12 Specialist Plugins)
md-manager list-agents

# Validate the plugin registry schema & compulsory 9.8/10 rules
md-manager validate

# Route any project or video task to optimal skills & agents
md-manager route "Create a trending Tamil reel script with jokes, B-roll, captions and voiceover"

# Run a Compulsory >= 9.8/10 Dual Scorecard evaluation
# Exit codes: 0 = PASS, 1 = REDO_REQUIRED, 2 = BLOCKED_BELOW_9.8, 3 = Runtime/Input Error
md-manager evaluate \
  --process "Top 10 B-Roll Blueprint" \
  --subagent "trend-edit-analyzer" \
  --cycle 2 \
  --evidence "Verified 18/18 safe-zone pixel conversions" \
  --evidence "Verified all skill presets against upstream code" \
  --md-score "Freshness=9.9" --md-score "Skill Selection=9.9" --md-score "Gate=10.0" \
  --subagent-score "Correctness=9.9" --subagent-score "Craft=9.9" --subagent-score "Safety=9.9"
```

*(Pass `--defect "Owner|Severity|Location|RootCause|Fix"` to record defects; any `Critical` defect forces `REDO_REQUIRED`. You can also run without installing via `python3 -m md_manager <command>`.)*

### 3. Run the Automated Test Suite

```bash
python3 -m unittest discover -s tests -v
```

---

## Repository Structure

```text
MD-MANAGER-AGENT/
├── plugin.json                               # Native Antigravity plugin manifest
├── rules/AGENTS.md                           # Always-on MD rules when plugin is active
├── skills/md-team-lead/
│   ├── SKILL.md                              # MD v4.0 Master Director & Team Lead skill
│   └── references/
│       ├── agent_plugins.json                # 18-agent registry (expandable)
│       └── checker_rubrics.md                # Dual-rating >= 9.8/10 QA rubrics
├── md_manager/
│   ├── __init__.py                           # Public Python API
│   ├── __main__.py                           # `python3 -m md_manager` runner
│   ├── data/agent_plugins.json               # Bundled registry for wheel/pip installs
│   ├── registry.py                           # Registry loader, validator & skill/agent router
│   ├── checker.py                            # Compulsory >= 9.8/10 Dual Scorecard engine
│   └── cli.py                                # CLI interface
├── tests/test_md_manager.py                  # Automated unit & CLI tests
├── pyproject.toml                            # Package configuration
└── LICENSE                                   # MIT License
```

## License

MIT — see [LICENSE](LICENSE).
