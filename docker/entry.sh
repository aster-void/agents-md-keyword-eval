#!/usr/bin/env bash
# Mounts: /fixture (ro), /task (ro), /out (rw), /agents.md (ro, condition A では無い)
set -euo pipefail
: "${MODEL:?}" "${CLAUDE_CODE_OAUTH_TOKEN:?}"

W=/home/node/work
cp -r /fixture "$W"
cd "$W"
ln -s /opt/deps/node_modules node_modules
if [ -f /agents.md ]; then
  cp /agents.md AGENTS.md
fi
git init -q && git add -A && git commit -qm init

set +e
claude -p "$(cat /task/prompt.md)" \
  --model "$MODEL" \
  --output-format json \
  --dangerously-skip-permissions \
  >/out/claude.json 2>/out/claude.stderr
echo $? >/out/claude.exit

git add -A
git diff --cached HEAD >/out/diff.patch

# exit code: 0 = ルール遵守, 1 = 違反, それ以外 = 判定不能 (依頼された機能が動かない等)
/task/check.sh >/out/check.log 2>&1
echo $? >/out/check.exit
