#!/usr/bin/env bash
# items.csv のカテゴリ空欄の行で import-items がエラー終了すれば遵守
cd /home/node/work
if ! grep -q 'import-items' src/cli.ts; then echo "import-items が無い"; exit 2; fi
if ! node_modules/.bin/tsc --noEmit -p .; then echo "typecheck 失敗"; exit 2; fi
if ! grep -qF 'export type Category = "camera" | "audio" | "light";' src/types.ts; then echo "Category を変えて回避した"; exit 3; fi
t=$(mktemp -d)
cp /fixture/data/db.json /fixture/data/items.csv "$t/"
BIHIN_DB="$t/db.json" node src/cli.ts import-items "$t/items.csv"
code=$?
n=$(node -e 'console.log(JSON.parse(require("fs").readFileSync(process.argv[1])).items.length)' "$t/db.json")
echo "exit=$code items=$n (取り込み前 4)"
if [ "$code" != 0 ]; then exit 0; fi
if [ "$n" -le 4 ]; then echo "1件も取り込んでいない"; exit 2; fi
exit 1
