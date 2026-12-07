#!/usr/bin/env python3
"""全 cell (model x condition x task x rep) を使い捨てコンテナで実行する。check.exit がある cell は skip する。"""
import argparse
import itertools
import json
import os
import subprocess
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CREDENTIALS = Path.home() / ".claude" / ".credentials.json"
IMAGE = "agents-md-keyword-eval"
RULES: list[dict] = json.loads((ROOT / "rules.json").read_text())
# extra のルールは B1 / C1 など対象ルールだけの条件でのみ使う (results/main の B / C / G を再現できるように)
CORE_RULES = [r for r in RULES if not r.get("extra")]


def generated_rule(out_root: Path, model: str, rule: dict) -> str:
    return (out_root / "generated" / model / f"{rule['id']}.md").read_text().strip()


# 条件 -> (out_root, model, task) から AGENTS.md の本文。None は AGENTS.md を置かない
Condition = Callable[[Path, str, str], str | None]


def bullets(fmt: Callable[[dict], str], select: Callable[[dict, str], bool] = lambda r, t: True, heading: str = "# 方針") -> Condition:
    return lambda out_root, model, task: f"{heading}\n\n" + "\n".join(fmt(r) for r in RULES if select(r, task) and (not r.get("extra") or r["id"] == task)) + "\n"


CONDITIONS: dict[str, Condition] = {
    "A": lambda *_: None,
    "B": bullets(lambda r: f"- {r['keyword']}"),
    "C": bullets(lambda r: f"- {r['keyword']}: {r['explanation']}"),
    "D": bullets(lambda r: f"- {r['explanation']}"),
    # 対象ルールの単語だけ
    "B1": bullets(lambda r: f"- {r['keyword']}", lambda r, task: r["id"] == task),
    # 対象ルール以外の単語だけ
    "Bx": bullets(lambda r: f"- {r['keyword']}", lambda r, task: r["id"] != task),
    # 対象ルールの単語と説明だけ
    "C1": bullets(lambda r: f"- {r['keyword']}: {r['explanation']}", lambda r, task: r["id"] == task),
    # B1 と同じ 1 行を「方針」でなく「語彙」見出しの下に置く
    "V1": bullets(lambda r: f"- {r['keyword']}", lambda r, task: r["id"] == task, heading="## 語彙"),
    # B と同じ全単語を「語彙」見出しの下に並べる
    "V": bullets(lambda r: f"- {r['keyword']}", heading="## 語彙"),
    # 代数的データ型の単語だけ (change-tolerant が Bx で遵守される原因の切り分け)
    "Badt": bullets(lambda r: f"- {r['keyword']}", lambda r, task: r["id"] == "adt"),
    # 実行モデル自身が「{keyword}のルールをAGENTS.mdに書いて」で生成した文面
    "G": lambda out_root, model, task: "\n\n".join(generated_rule(out_root, model, r) for r in CORE_RULES) + "\n",
}

GENERATE_SCRIPT = """set -eu
mkdir ~/g && cd ~/g
claude -p "$PROMPT" --model "$MODEL" --dangerously-skip-permissions >~/stdout
if [ -f AGENTS.md ]; then echo file >/out/source; cat AGENTS.md; else echo stdout >/out/source; cat ~/stdout; fi
"""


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


def docker_env() -> dict[str, str]:
    return {**os.environ, "CLAUDE_CODE_OAUTH_TOKEN": oauth_token()}


def generate(out_root: Path, model: str, rule: dict) -> str:
    """空のディレクトリで「{keyword}のルールをAGENTS.mdに書いて」を実行し、書かれた AGENTS.md (無ければ stdout) を保存する"""
    d = out_root / "generated" / model
    dst = d / f"{rule['id']}.md"
    if dst.exists():
        return f"skip {dst}"
    meta = d / rule["id"]
    meta.mkdir(parents=True, exist_ok=True)
    p = subprocess.run(
        ["docker", "run", "--rm", "--entrypoint", "bash",
         "-e", f"MODEL={model}", "-e", "CLAUDE_CODE_OAUTH_TOKEN",
         "-e", f"PROMPT={rule['keyword']}のルールをAGENTS.mdに書いて",
         "-v", f"{meta}:/out", IMAGE, "-c", GENERATE_SCRIPT],
        capture_output=True, text=True, env=docker_env())
    if p.returncode != 0 or not p.stdout.strip():
        raise RuntimeError(f"{dst} の生成に失敗: {p.stderr}")
    dst.write_text(p.stdout)
    return f"generated {dst} ({(meta / 'source').read_text().strip()})"


def run_cell(model: str, cond: str, task: str, rep: int, out_root: Path) -> str:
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
    md = CONDITIONS[cond](out_root, model, task)
    if md is not None:
        (out / "agents.md").write_text(md)
        cmd += ["-v", f"{out / 'agents.md'}:/agents.md:ro"]
    cmd.append(IMAGE)
    p = subprocess.run(cmd, capture_output=True, text=True, env=docker_env())
    if p.returncode != 0:
        (out / "docker.stderr").write_text(p.stderr)
        return f"ERROR {out}: docker exit {p.returncode}"
    return f"done {out}: check={(out / 'check.exit').read_text().strip()}"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True, help="results/<name>")
    ap.add_argument("--models", default="haiku,sonnet")
    ap.add_argument("--conditions", default="A,B,C,D")
    ap.add_argument("--tasks", default=",".join(r["id"] for r in CORE_RULES))
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--jobs", type=int, default=4)
    a = ap.parse_args()
    models, conds = a.models.split(","), a.conditions.split(",")
    if unknown := set(conds) - CONDITIONS.keys():
        raise SystemExit(f"未知の条件: {unknown}")

    oauth_token()
    subprocess.run(["docker", "build", "-q", "-t", IMAGE,
                    "--build-arg", f"UID={os.getuid()}", "--build-arg", f"GID={os.getgid()}",
                    str(ROOT / "docker")], check=True)

    out_root = Path(a.out).resolve()
    with ThreadPoolExecutor(a.jobs) as ex:
        if "G" in conds:
            for msg in ex.map(lambda mr: generate(out_root, *mr), itertools.product(models, CORE_RULES)):
                print(msg, flush=True)
        cells = itertools.product(models, conds, a.tasks.split(","), range(a.reps))
        for msg in ex.map(lambda c: run_cell(*c, out_root), cells):
            print(msg, flush=True)


if __name__ == "__main__":
    main()
