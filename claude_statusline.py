#!/usr/bin/env python3
"""Statusline for Claude Code, modeled on the Antigravity statusline.

Claude Code pipes a JSON payload to stdin; we print a single formatted line.
"""
import json
import os
import re
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

RST = '\033[0m'
DIM = '\033[90m'
ANSI_RE = re.compile(r'\033\[[0-9;]*[a-zA-Z]')


def strip_ansi(s):
    return ANSI_RE.sub('', s)


def get_git_info(cwd):
    try:
        res = subprocess.run(
            ['git', '-C', cwd, 'status', '--porcelain', '-b'],
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            text=True, timeout=0.6,
        )
        if res.returncode != 0:
            return None, False, ''
        lines = res.stdout.splitlines()
        if not lines:
            return None, False, ''
        header = lines[0]
        branch = header[3:].split('...')[0].strip()
        diff = ''
        m = re.search(r'ahead (\d+)', header)
        if m:
            diff += f'↑{m.group(1)}'
        m = re.search(r'behind (\d+)', header)
        if m:
            diff += f'↓{m.group(1)}'
        return branch, len(lines) > 1, diff
    except Exception:
        return None, False, ''


def get_worktree_name(cwd, data):
    wt = data.get('worktree')
    if isinstance(wt, dict) and wt.get('name'):
        return str(wt['name'])
    ws_wt = (data.get('workspace') or {}).get('git_worktree')
    if ws_wt:
        return str(ws_wt)
    try:
        res = subprocess.run(
            ['git', '-C', cwd, 'rev-parse', '--path-format=absolute', '--git-dir', '--git-common-dir', '--show-toplevel'],
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            text=True, timeout=0.6,
        )
        lines = res.stdout.splitlines()
        if res.returncode != 0 or len(lines) < 3:
            return ''
        git_dir, common_dir, top = lines[:3]
        if os.path.realpath(git_dir) != os.path.realpath(common_dir):
            return os.path.basename(top.rstrip('/'))
    except Exception:
        pass
    return ''


def get_workspace_repo_branches(cwd):
    repo_names = ('SQXTools', 'SQXTools.Desktop')
    for parent in (Path(cwd).resolve(), *Path(cwd).resolve().parents):
        repos = [parent / name for name in repo_names]
        if not all(repo.is_dir() for repo in repos):
            continue
        branches = []
        for label, repo in zip(('SQX', 'Desktop'), repos):
            branch, dirty, _ = get_git_info(str(repo))
            if branch:
                branches.append(f'{label}:{branch}' + ('*' if dirty else ''))
        return f'\033[35m↳ {" · ".join(branches)}{RST}' if branches else ''
    return ''


def get_account_email():
    base = os.environ.get('CLAUDE_CONFIG_DIR')
    paths = [Path(base) / '.claude.json'] if base else []
    paths.append(Path.home() / '.claude.json')
    for path in paths:
        try:
            email = json.loads(path.read_text()).get('oauthAccount', {}).get('emailAddress')
        except Exception:
            continue
        if email:
            return str(email)
    return ''


def get_rtk_stats():
    db_path = os.path.expanduser('~/.local/share/rtk/history.db')
    if not os.path.exists(db_path):
        return None
    try:
        con = sqlite3.connect(f'file:{db_path}?mode=ro', uri=True, timeout=0.3)
        row = con.execute('SELECT SUM(saved_tokens), SUM(input_tokens) FROM commands').fetchone()
        con.close()
        if row and row[0] and row[1]:
            return f'-{row[0] / row[1] * 100:.0f}% ({format_tokens(row[0])} tok)'
    except Exception:
        pass
    return None


def format_tokens(n):
    if not n:
        return '0'
    if n >= 1_000_000:
        return f'{n / 1_000_000:.1f}M'
    if n >= 1_000:
        return f'{n / 1_000:.1f}k'
    return str(int(n))


def make_bar(pct, width=10):
    pct = max(0.0, min(100.0, pct))
    filled = int(round(pct / 100.0 * width))
    return '▰' * filled + '▱' * (width - filled)


def format_duration(seconds):
    if seconds <= 0:
        return ''
    days, rem = divmod(int(seconds), 86400)
    hours, rem = divmod(rem, 3600)
    mins = rem // 60
    if days:
        return f'{days}d{hours}h'
    if hours:
        return f'{hours}h{mins:02d}m'
    return f'{mins}m'


def remaining_color(pct):
    if pct > 50:
        return '\033[92m'
    if pct >= 20:
        return '\033[93m'
    return '\033[91m'


def quota_str(label, bucket):
    """bucket: {used_percentage, resets_at(epoch s)} -> colored 'label: NN% ⏳t'."""
    if not isinstance(bucket, dict) or bucket.get('used_percentage') is None:
        return ''
    remaining = 100.0 - float(bucket['used_percentage'])
    out = f'{DIM}{label}:{RST} {remaining_color(remaining)}{remaining:.0f}%{RST}'
    resets = bucket.get('resets_at')
    if resets:
        t = format_duration(float(resets) - time.time())
        if t:
            out += f' ⏳{t}'
    return out


def main():
    try:
        data = json.loads(sys.stdin.read() or '{}')
    except Exception:
        data = {}

    model = data.get('model') or {}
    model_name = (model.get('display_name') or model.get('id') or 'Claude') if isinstance(model, dict) else str(model)
    effort = data.get('effort')
    effort = effort.get('level') if isinstance(effort, dict) else effort
    model_str = f'\033[1;97m{model_name}{RST}'
    if effort:
        model_str += f' {DIM}({effort}){RST}'

    ctx = data.get('context_window') or {}
    max_tokens = ctx.get('context_window_size')
    pct = ctx.get('used_percentage')
    cur = ctx.get('current_usage') or {}
    used = None
    if isinstance(cur, dict) and cur:
        used = (cur.get('input_tokens', 0) + cur.get('cache_creation_input_tokens', 0)
                + cur.get('cache_read_input_tokens', 0))
    if pct is None and used is not None and max_tokens:
        pct = used / max_tokens * 100.0
    if used is None and pct is not None and max_tokens:
        used = pct / 100.0 * max_tokens
    pct = float(pct or 0.0)

    bar_color = '\033[92m' if pct < 50 else '\033[93m' if pct < 80 else '\033[91m'
    ctx_str = f'{DIM}ctx{RST} {bar_color}{make_bar(pct)} {pct:.0f}%{RST}'
    if max_tokens:
        ctx_str += f' {DIM}({format_tokens(used)}/{format_tokens(max_tokens)}){RST}'

    ws = data.get('workspace') or {}
    cwd = ws.get('current_dir') or data.get('cwd') or os.getcwd()
    branch, dirty, diff = get_git_info(cwd)
    workspace_branches = get_workspace_repo_branches(cwd)
    git_str = ''
    if branch:
        git_str = f'\033[35m {branch}{RST}'
        if dirty:
            git_str += '\033[1;93m*' + RST
        if diff:
            git_str += f' \033[36m{diff}{RST}'
    wt_name = get_worktree_name(cwd, data)
    wt_str = f'\033[36m🌳 {wt_name}{RST}' if wt_name else ''
    dir_str = f'\033[34m📁 {os.path.basename(cwd.rstrip("/")) or cwd}{RST}'

    rl = data.get('rate_limits') or {}
    q5 = quota_str('⚡ 5h', rl.get('five_hour'))
    qwk = quota_str('Wk', rl.get('seven_day'))

    cost = (data.get('cost') or {}).get('total_cost_usd')
    cost_str = f'{DIM}${cost:.2f}{RST}' if cost else ''

    rtk = get_rtk_stats()
    rtk_str = f'\033[32m🛡 RTK: {rtk}{RST}' if rtk else ''

    cols = data.get('terminal_width') or 140
    loc = wt_str or dir_str
    top = {
        'model': f'\033[1;97m🤖 {model_name}{RST}' + (f' {DIM}· {effort}{RST}' if effort else ''),
        'loc': loc, 'git': git_str, 'repos': workspace_branches,
        'email': f'{DIM}✉ {get_account_email()}{RST}' if get_account_email() else '',
    }
    bottom = {
        'ctx': f'{ctx_str}', 'q5': q5, 'qwk': qwk, 'cost': cost_str, 'rtk': rtk_str,
    }
    sep = f' {DIM}┃{RST} '

    def fit(items, drop):
        for key in drop:
            if len(strip_ansi(sep.join(v for v in items.values() if v))) <= cols:
                break
            items[key] = ''
        return sep.join(v for v in items.values() if v)

    print(fit(top, ['email', 'repos', 'git']))
    print(fit(bottom, ['rtk', 'cost', 'qwk', 'q5']))


if __name__ == '__main__':
    main()
