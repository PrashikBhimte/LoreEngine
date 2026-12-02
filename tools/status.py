"""Print the active roadmap status without loading historical trackers."""

from pathlib import Path
import re


root = Path(__file__).resolve().parents[1]
roadmap = (root / "ROADMAP.md").read_text(encoding="utf-8")
current = re.search(r"^- \*\*Current task:\*\* (.+)$", roadmap, re.MULTILINE)
print("Current task:", current.group(1) if current else "See ROADMAP.md")
for stage, name, status in re.findall(
    r"^\| \*\*(\d+) — (.+?)\*\* \| ([^|]+) \|", roadmap, re.MULTILINE
):
    print(f"{stage} {name}: {status.strip()}")
