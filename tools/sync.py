#!/usr/bin/env python3
"""Each skill must work alone, so the shared tools are copied into every skill that uses them.
Edit files in shared/ only, then run:  python3 tools/sync.py        (--check only reports differences)"""
import filecmp, shutil, sys
from pathlib import Path
R = Path(__file__).resolve().parent.parent; PIC = ['shoot.py', 'motion.py', 'film.py', 'check.py', 'direction.py', 'sfx.py', 'mix.py']; bad = 0
USE = {'motion-studio': (PIC, ['kit.js', 'stage.html'], []), 'promo-film': (PIC, ['kit.js', 'stage.html'], ['noise.md', 'tools.md']), 'ai-shorts': (['check.py', 'sfx.py', 'mix.py'], [], []),
       'reels-3d': (PIC, ['kit.js'], ['noise.md', 'tools.md'])}
for skill, (scripts, assets, refs) in USE.items():
    for folder, names, src in (('scripts', scripts, R / 'shared'), ('assets', assets, R / 'shared'), ('references', refs, R / 'skills/motion-studio/references')):
        for n in names:
            a, b = src / n, R / 'skills' / skill / folder / n
            if b.exists() and filecmp.cmp(a, b, False): continue
            bad += 1; print(('differs: ' if '--check' in sys.argv else 'copied: ') + str(b.relative_to(R)))
            if '--check' not in sys.argv: b.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(a, b)
sys.exit(1 if '--check' in sys.argv and bad else 0)
