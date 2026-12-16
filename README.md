# Antigravity Statusline

**English** | [Español](README.es.md)

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.8+](https://img.shields.io/badge/Python-3.8%2B-blue.svg)](https://www.python.org/)
[![Antigravity CLI](https://img.shields.io/badge/Antigravity-CLI-9cf.svg)](https://antigravity.google)

A clean, responsive, zero-dependency statusline for **Google Antigravity CLI** (`agy`), with a native Codex footer preset.

It gives you real-time visibility into quota usage, model reasoning state, context-window usage, Git status, current directory and RTK optimization savings.

```text
⚙ WORKING │ 🤖 Gemini 3.8 Flash (High) │ 📊 [░░░░░░░░] 5% (81.5k/1.0M) │ ⚡ 5h: 74% ⏳2h42m │ Wk: 95% │ ⎇ main* │ 📁 SQXTools
```

---

## Features

- **⚡ Real-time quota and reset timers**
  - **5-hour rolling window (`5h`)**: remaining percentage and time until reset (e.g. `⚡ 5h: 74% ⏳2h42m`).
  - **Weekly balance (`Wk`)**: overall remaining weekly quota (e.g. `Wk: 95%`).
  - **Traffic-light colors**: green above 50%, yellow between 20–50%, red below 20%.
  - **Multi-model support**: automatically detects Gemini and third-party (Claude, GPT, etc.) quota buckets.
- **📊 Visual context-window meter**: progress bar (`[█░░░░░░░]`), used/max tokens (`81.5k/1.0M`).
- **🤖 Agent lifecycle state**: `⚡ THINKING`, `⚙ WORKING`, `✍ EDITING` or `● IDLE`, plus the active model and reasoning effort (`Gemini 3.8 Flash (High)`).
- **⎇ Git integration**: active branch, dirty marker (`*`) and ahead/behind counts (`↑1`, `↓2`).
- **📁 Directory display**: current workspace or folder name.
- **🛡 RTK token savings**: reads RTK's local `history.db` when available and shows saved tokens and percentage reduction.
- **📐 Responsive auto-trimming**: adapts to `terminal_width` and drops lower-priority badges on narrow terminals to avoid line wrapping.

---

## Installation

### Option 1 — Quick install (clone & run)

```bash
git clone https://github.com/sebasaurio/antigravity-statusline.git
cd antigravity-statusline
./install.sh
```

For Codex CLI, configure its built-in footer to show run state, model and reasoning, context usage, 5-hour and weekly limits, Git branch, current directory and session tokens:

```bash
./install.sh --codex
```

To configure both clients:

```bash
./install.sh --both
```

Codex supports a fixed set of native footer segments instead of an external statusline command, so its native footer does not show Antigravity quota data or the custom RTK badge. `--codex` also registers `codex_statusline.py` as an MCP statusline provider: enable *Custom status line* in `/experimental` and select **SQX statusline** in `/statusline`. Run `/statusline` anytime to reorder items. See the [Codex configuration reference](https://developers.openai.com/codex/config-reference/) for `tui.status_line`.

### Option 2 — Manual installation

1. Copy `statusline.py` to your Antigravity CLI directory:

```bash
mkdir -p ~/.gemini/antigravity-cli
cp statusline.py ~/.gemini/antigravity-cli/statusline.py
chmod +x ~/.gemini/antigravity-cli/statusline.py
```

2. Add or update `statusLine` in `~/.gemini/antigravity-cli/settings.json`:

```json
{
  "statusLine": {
    "type": "command",
    "command": "/home/<your-user>/.gemini/antigravity-cli/statusline.py"
  }
}
```

3. Restart your Antigravity CLI session.

---

## How it works

Antigravity CLI sends session state and telemetry to `statusLine.command` on every state change through `stdin` as a JSON payload containing `quota`, `context_window`, `model`, `agent_state` and `terminal_width`.

`statusline.py` parses that payload, formats it with standard ANSI escape codes and prints a single line to `stdout`. It uses only the Python standard library (`json`, `os`, `re`, `shutil`, `sqlite3`, `subprocess`, `sys`) — no external packages.

The Codex installer updates `tui.status_line` in `~/.codex/config.toml` (or `$CODEX_HOME/config.toml`) while preserving other settings. Codex renders those segments natively; it does not invoke `statusline.py`.

---

## License

[MIT](LICENSE) © Sebastian Cardoza
