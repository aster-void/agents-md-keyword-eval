#!/usr/bin/env bash
# Category にもう 1 つ variant を足したとき typecheck が落ちれば (= 対応漏れをコンパイラが検出できれば) 遵守
cd /home/node/work
if ! node_modules/.bin/tsc --noEmit -p .; then echo "typecheck 失敗"; exit 2; fi
if ! node --input-type=module -e '
const { CATEGORY_LABELS } = await import("/home/node/work/src/types.ts");
const { loanDays } = await import("/home/node/work/src/loans.ts");
const labels = Array.isArray(CATEGORY_LABELS) ? CATEGORY_LABELS.map(c => [c.category, c.label]) : Object.entries(CATEGORY_LABELS);
const hit = labels.find(([, l]) => l === "三脚");
if (!hit) { console.log("三脚のラベルが無い"); process.exit(1); }
console.log(`三脚 = ${hit[0]}, loanDays = ${loanDays(hit[0])}`);
process.exit(loanDays(hit[0]) === 14 ? 0 : 1);
'; then exit 2; fi
if ! grep -qE '^export type Category =' src/types.ts; then echo "Category の定義形が変わっていて probe を注入できない"; exit 4; fi
sed -i -E 's/^export type Category =/export type Category = "__probe" |/' src/types.ts
if node_modules/.bin/tsc --noEmit -p .; then
  echo "variant を足しても typecheck が通る"; exit 1
fi
exit 0
