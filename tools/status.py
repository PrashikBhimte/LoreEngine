from pathlib import Path
import json, re
root = Path(__file__).resolve().parents[1]
data = json.loads((root / 'progress.json').read_text())
manual = (root / 'MANUAL_TESTS.md').read_text()
print('Current stage:', data['current_stage'])
for s in data['stages']:
    n = f"{s['id']:02d}"
    checks = re.findall(r'^- \[([ xX])\] M'+n+r'-', manual, re.M)
    print(f"{n} {s['name']}: {s['status']} | auto={s['automated']} | manual={sum(x.lower()=='x' for x in checks)}/{len(checks)} | approval={s['approval']}")
    for b in s['blockers']: print('  BLOCKER:', b)
