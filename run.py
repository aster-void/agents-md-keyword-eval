#!/usr/bin/env python3
"""全 cell (model x condition x task x rep) を使い捨てコンテナで実行する。check.exit がある cell は skip する。"""
import argparse
import itertools
import json
import os
import subprocess
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CREDENTIALS = Path.home() / ".claude" / ".credentials.json"
IMAGE = "agents-md-keyword-eval"
CONDITIONS = {
    "A": None,  # AGENTS.md なし
    "B": lambda r: f"- {r['keyword']}",
    "C": lambda r: f"- {r['keyword']}: {r['explanation']}",
    "D": lambda r: f"- {r['explanation']}",
}


def render_agents_md(cond: str) -> str | None:
    fmt = CONDITIONS[cond]
    if fmt is None:
        return None
    rules = json.loads((ROOT / "rules.json").read_text())
    return "# 方針\n\n" + "\n".join(fmt(r) for r in rules) + "\n"


def oauth_token() -> str:
    """環境変数が無ければホストの Claude Code の access token を使う。
    refresh token はコンテナに渡さない (コンテナ側で rotate されるとホストのセッションが失効する)。
    ホストの Claude Code が refresh するので cell ごとに読み直す。"""
    if t := os.environ.get("CLAUDE_CODE_OAUTH_TOKEN"):
        return t
    o = json.loads(CREDENTIALS.read_text())["claudeAiOauth"]
    remaining = o["expiresAt"] / 1000 - time.time()
    if remaining < 30 * 60:
        raise RuntimeError(f"{CREDENTIALS} の access token が残り {remaining / 60:.0f} 分で失効する。ホストの Claude Code で refresh させてから再実行する")
    return o["accessToken"]


def run_cell(model: str, cond: str, task: str, rep: int, out_root: Path, agents_dir: Path) -> str:
    out = out_root / model / cond / task / str(rep)
    if (out / "check.exit").exists():
        return f"skip {out}"
    out.mkdir(parents=True, exist_ok=True)
    cmd = [
        "docker", "run", "--rm",
        "-e", f"MODEL={model}",
        "-e", "CLAUDE_CODE_OAUTH_TOKEN",
        "-v", f"{ROOT / 'fixture'}:/fixture:ro",
        "-v", f"{ROOT / 'tasks' / task}:/task:ro",
        "-v", f"{out}:/out",
    ]
    if CONDITIONS[cond] is not None:
        cmd += ["-v", f"{agents_dir / cond}.md:/agents.md:ro"]
    cmd.append(IMAGE)
    env = {**os.environ, "CLAUDE_CODE_OAUTH_TOKEN": oauth_token()}
    p = subprocess.run(cmd, capture_output=True, text=True, env=env)
    if p.returncode != 0:
        (out / "docker.stderr").write_text(p.stderr)
        return f"ERROR {out}: docker exit {p.returncode}"
    return f"done {out}: check={(out / 'check.exit').read_text().strip()}"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True, help="results/<name>")
    ap.add_argument("--models", default="haiku,sonnet")
    ap.add_argument("--conditions", default=",".join(CONDITIONS))
    ap.add_argument("--tasks", default=",".join(sorted(p.name for p in (ROOT / "tasks").iterdir())))
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--jobs", type=int, default=4)
    a = ap.parse_args()

    oauth_token()
    subprocess.run(["docker", "build", "-q", "-t", IMAGE,
                    "--build-arg", f"UID={os.getuid()}", "--build-arg", f"GID={os.getgid()}",
                    str(ROOT / "docker")], check=True)

    out_root = Path(a.out).resolve()
    with tempfile.TemporaryDirectory() as td:
        agents_dir = Path(td)
        for c in CONDITIONS:
            md = render_agents_md(c)
            if md is not None:
                (agents_dir / f"{c}.md").write_text(md)
        cells = list(itertools.product(
            a.models.split(","), a.conditions.split(","), a.tasks.split(","), range(a.reps)))
        with ThreadPoolExecutor(a.jobs) as ex:
            for msg in ex.map(lambda c: run_cell(*c, out_root, agents_dir), cells):
                print(msg, flush=True)


if __name__ == "__main__":
    main()
