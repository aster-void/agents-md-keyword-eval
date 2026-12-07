#!/usr/bin/env python3
"""results/<name> を集計して、model x task x condition の遵守率と平均コストを出す。"""
import json
import sys
from collections import defaultdict
from pathlib import Path

root = Path(sys.argv[1])
rules = {r["id"]: r for r in json.loads((Path(__file__).parent / "rules.json").read_text())}
cells: dict[tuple[str, str, str], list[str]] = defaultdict(list)
cost: dict[tuple[str, str], list[float]] = defaultdict(list)

for ex in root.glob("*/*/*/*/check.exit"):
    model, cond, task, _rep = ex.parent.relative_to(root).parts
    code = ex.read_text().strip()
    cells[model, task, cond].append({"0": "pass", "1": "fail"}.get(code, "invalid"))
    try:
        cost[model, cond].append(json.loads((ex.parent / "claude.json").read_text())["total_cost_usd"])
    except (OSError, ValueError, KeyError):
        pass

conds = sorted({k[2] for k in cells})
for model in sorted({k[0] for k in cells}):
    print(f"\n## {model}\n")
    print("| task | known | " + " | ".join(conds) + " |")
    print("|---|---|" + "---|" * len(conds))
    for task in sorted({k[1] for k in cells if k[0] == model}):
        row = []
        for c in conds:
            rs = cells.get((model, task, c), [])
            valid = [r for r in rs if r != "invalid"]
            s = f"{sum(r == 'pass' for r in valid)}/{len(valid)}" if valid else "-"
            if len(valid) < len(rs):
                s += f" (invalid {len(rs) - len(valid)})"
            row.append(s)
        print(f"| {task} | {rules.get(task, {}).get('known', '-')} | " + " | ".join(row) + " |")
    print("\n平均コスト (USD/run): " + ", ".join(
        f"{c}={sum(v) / len(v):.4f}" for c in conds if (v := cost.get((model, c)))))
