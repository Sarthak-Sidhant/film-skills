#!/usr/bin/env python3
"""Run before you push: looks for keys, personal paths, e-mail addresses, broken links and invalid skill headers.
python3 tools/scan.py [extra words that must not appear ...]"""
import re, sys
from pathlib import Path
R = Path(__file__).resolve().parent.parent; bad = []
RULES = {'key': r'(sk[-_][A-Za-z0-9_-]{16,}|ghp_\w{20,}|github_pat_\w{20,}|AKIA[A-Z0-9]{16}|AIza[\w-]{30,}|-----BEGIN [A-Z ]*PRIVATE KEY|xi-api-key["\']?\s*[:=]\s*["\'][\w]{16,})', 'home folder': r'(/Users/|/home/|C:\\Users\\)[A-Za-z0-9._-]+', 'e-mail': r'[\w.+-]+@[\w-]+\.(com|in|org|net|io)\b'}
if sys.argv[1:]: RULES['private word'] = '(?i)' + '|'.join(map(re.escape, sys.argv[1:]))
for f in sorted(p for p in R.rglob('*') if p.is_file() and '.git' not in p.relative_to(R).parts):
    rel = f.relative_to(R)
    if f.stat().st_size > 20e6: bad.append(f'{rel}: {f.stat().st_size / 1e6:.0f} MB, too big for git')
    if f.name in ('.DS_Store', '.env') or f.suffix == '.pyc': bad.append(f'{rel}: should not be here')
    try: s = f.read_text()
    except UnicodeDecodeError: continue
    if rel.as_posix() != 'tools/scan.py':
        for k, rx in RULES.items():
            for m in re.finditer(rx, s): bad.append(f'{rel}:{s[:m.start()].count(chr(10)) + 1}: {k}')
    if f.suffix == '.md':
        for m in re.finditer(r'\]\((?!https?:|#|mailto:)([^)#\s]+)', s):
            if not (f.parent / m[1]).exists(): bad.append(f'{rel}: link to {m[1]} leads nowhere')
        for m in re.finditer(r'\$\{CLAUDE_SKILL_DIR\}/([\w./-]+)', s):
            if rel.parts[0] == 'skills' and not (R / 'skills' / rel.parts[1] / m[1]).exists(): bad.append(f'{rel}: uses {m[1]}, which the skill does not have')
    if f.name == 'SKILL.md':
        h = re.match(r'---\nname: (\S+)\ndescription: (.+)\n(?:license: .+\n)?---\n', s)
        if not h or h[1] != f.parent.name or len(h[2]) > 1024: bad.append(f'{rel}: header is wrong (name must equal the folder, description up to 1024 characters)')
print('\n'.join(bad) or 'clean'); sys.exit(1 if bad else 0)
