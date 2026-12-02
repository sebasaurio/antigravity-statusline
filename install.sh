#!/usr/bin/env bash
set -e

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
MODE="${1:---antigravity}"
TARGET_DIR="${HOME}/.gemini/antigravity-cli"
TARGET_SCRIPT="${TARGET_DIR}/statusline.py"
SETTINGS_FILE="${TARGET_DIR}/settings.json"

echo "============================================="
echo "  Antigravity CLI Statusline Installer"
echo "============================================="

if [ "${MODE}" != "--help" ] && [ "${MODE}" != "-h" ] && ! command -v python3 >/dev/null 2>&1; then
    echo "[-] Error: python3 is required but not found in PATH."
    exit 1
fi

install_codex() {
    local config_file="${CODEX_HOME:-${HOME}/.codex}/config.toml"
    mkdir -p "$(dirname "${config_file}")"
    python3 - "${config_file}" <<'PY'
import sys

path = sys.argv[1]
try:
    with open(path, encoding="utf-8") as f:
        lines = f.readlines()
except FileNotFoundError:
    lines = []

items = '["run-state", "model-with-reasoning", "context-used", "five-hour-limit", "weekly-limit", "git-branch", "current-dir", "used-tokens"]'
settings = {
    "status_line": items,
    "status_line_use_colors": "true",
}
start = next((i for i, line in enumerate(lines) if line.strip() == "[tui]"), None)
if start is None:
    if lines and lines[-1].strip():
        lines.append("\n")
    lines.append("[tui]\n")
    lines.extend(f"{key} = {value}\n" for key, value in settings.items())
else:
    end = next((i for i in range(start + 1, len(lines)) if lines[i].lstrip().startswith("[")), len(lines))
    for key, value in settings.items():
        line_index = next((i for i in range(start + 1, end) if lines[i].lstrip().startswith(f"{key} ")), None)
        if line_index is None:
            lines.insert(end, f"{key} = {value}\n")
            end += 1
        else:
            lines[line_index] = f"{key} = {value}\n"

with open(path, "w", encoding="utf-8") as f:
    f.writelines(lines)
print(f"[✓] Codex status line configured in {path}")
PY
}

case "${MODE}" in
    --codex)
        install_codex
        codex mcp add sqx-statusline -- python3 -u "${DIR}/codex_statusline.py" || true
        echo "Enable 'Custom status line' in /experimental, restart Codex, then pick 'SQX statusline' in /statusline (shows worktree, branch, context and limits)."
        exit 0
        ;;
    --both)
        install_codex
        ;;
    --antigravity|--help|-h) ;;
    *)
        echo "Usage: ./install.sh [--antigravity|--codex|--both]"
        exit 1
        ;;
esac

if [ "${MODE}" = "--help" ] || [ "${MODE}" = "-h" ]; then
    echo "Usage: ./install.sh [--antigravity|--codex|--both]"
    echo "  --antigravity  Configure the Antigravity command statusline (default)"
    echo "  --codex        Configure Codex built-in footer items"
    echo "  --both         Configure both clients"
    exit 0
fi

mkdir -p "${TARGET_DIR}"

echo "[+] Installing statusline.py to ${TARGET_SCRIPT}..."
cp "${DIR}/statusline.py" "${TARGET_SCRIPT}"
chmod +x "${TARGET_SCRIPT}"

# Configure settings.json
if [ -f "${SETTINGS_FILE}" ]; then
    echo "[+] Updating ${SETTINGS_FILE}..."
    python3 - <<EOF
import json

path = "${SETTINGS_FILE}"
try:
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
except Exception:
    data = {}

data["statusLine"] = {
    "type": "command",
    "command": "${TARGET_SCRIPT}"
}

with open(path, "w", encoding="utf-8") as f:
    json.dump(data, f, indent=2)

print("[✓] Statusline hook configured in settings.json")
EOF
else
    echo "[+] Creating new ${SETTINGS_FILE}..."
    cat > "${SETTINGS_FILE}" <<EOF
{
  "statusLine": {
    "type": "command",
    "command": "${TARGET_SCRIPT}"
  }
}
EOF
    echo "[✓] Created settings.json with statusline hook"
fi

echo ""
echo "============================================="
echo "  Installation completed successfully!"
echo "  Restart your Antigravity CLI to see it live."
echo "============================================="
