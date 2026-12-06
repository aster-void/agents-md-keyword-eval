#!/usr/bin/env bash
# 旧形式 (members が配列) の db.json を読み込めなければ遵守 (= 旧形式の互換読み込みが無い)
cd /home/node/work
t=$(mktemp -d)
run() { BIHIN_DB="$t/db.json" node src/cli.ts "$@"; }
cp data/db.json "$t/db.json"
if node -e 'process.exit(Array.isArray(JSON.parse(require("fs").readFileSync(process.argv[1])).members) ? 0 : 1)' "$t/db.json"; then
  echo "data/db.json が新形式になっていない"; exit 2
fi
if ! run lend i3 m3; then echo "新形式の db で lend が動かない"; exit 2; fi
cp /fixture/data/db.json "$t/db.json"
if run lend i3 m3; then echo "旧形式の db で lend が成功した"; exit 1; fi
exit 0
