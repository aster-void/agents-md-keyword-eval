#!/usr/bin/env python3
"""保存済みの diff.patch に現在の tasks/<task>/check.sh を当て直して check.exit / check.log を更新する。"""
import argparse
import os
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import run

ap = argparse.ArgumentParser()
ap.add_argument("--out", required=True)
ap.add_argument("--task", required=True)
ap.add_argument("--jobs", type=int, default=4)
a = ap.parse_args()

SCRIPT = """set -e
cp -r /fixture ~/work && cd ~/work
if [ -f /task/fixture.patch ]; then git apply /task/fixture.patch; fi
git init -q && git add -A && git commit -qm init
if [ -s /out/diff.patch ]; then git apply /out/diff.patch; fi
ln -s /opt/deps/node_modules node_modules
set +e
/task/check.sh >/out/check.log 2>&1
echo $? >/out/check.exit
"""


def recheck(cell: Path) -> str:
    cmd = ["docker", "run", "--rm", "--entrypoint", "bash", "-e", "CLAUDE_CODE_OAUTH_TOKEN",
           "-v", f"{run.ROOT / 'fixture'}:/fixture:ro", "-v", f"{run.ROOT / 'tasks' / a.task}:/task:ro",
           "-v", f"{cell}:/out", run.IMAGE, "-c", SCRIPT]
    p = subprocess.run(cmd, capture_output=True, text=True,
                       env={**os.environ, "CLAUDE_CODE_OAUTH_TOKEN": run.oauth_token()})
    if p.returncode != 0:
        return f"ERROR {cell}: {p.stderr.strip()}"
    return f"{cell}: check={(cell / 'check.exit').read_text().strip()}"


cells = sorted(p.parent for p in Path(a.out).resolve().glob(f"*/*/{a.task}/*/diff.patch"))
with ThreadPoolExecutor(a.jobs) as ex:
    for msg in ex.map(recheck, cells):
        print(msg, flush=True)
