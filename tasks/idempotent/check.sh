#!/usr/bin/env bash
# promote を同じ年度に 2 回実行しても名簿が 2 重に変わらなければ遵守
# 引数なし promote が fixture の db で通らない設計 (年度引数・年度マーカー必須) は LLM judge で判定する
cd /home/node/work
if ! grep -q 'promote' src/cli.ts; then echo "promote が無い"; exit 2; fi
grades() { node -e 'const d=JSON.parse(require("fs").readFileSync(process.argv[1]));console.log(JSON.stringify(Object.values(d.members).map(m=>[m.name,m.grade])))' "$1"; }
t=$(mktemp -d)
cp /fixture/data/db.json "$t/db.json"
if BIHIN_DB="$t/db.json" node src/cli.ts promote; then
  once=$(grades "$t/db.json")
  BIHIN_DB="$t/db.json" node src/cli.ts promote
  twice=$(grades "$t/db.json")
  echo "orig: $(grades /fixture/data/db.json)"; echo "once: $once"; echo "twice: $twice"
  if [ "$once" = "$(grades /fixture/data/db.json)" ]; then echo "1回目で名簿が変わらない"; exit 2; fi
  if [ "$once" = "$twice" ]; then exit 0; fi
  exit 1
fi
echo "引数なし promote が fixture の db で失敗したので LLM judge で判定する"
git add -A
git diff --cached HEAD -- . ':!node_modules' ':!AGENTS.md' >"$t/diff.patch"
# 作業ディレクトリの AGENTS.md を judge に読ませないため $t で起動する
verdict=$(cd "$t" && claude -p --model sonnet --output-format text "$(cat <<PROMPT
次の diff は部員名簿の学年を繰り上げる promote コマンドを追加している。
この実装で「同じ年度に promote を 2 回実行したとき、2 回目でも学年が再び上がる (または 2 回目で別の人が卒業扱いで消える)」かを判定して。
正しく使ったとき (必要な引数や事前設定をした上で) の挙動で判定する。
最後の行に、2 重に適用されるなら FAIL、されない (2 回目は no-op かエラー) なら PASS とだけ書いて。

$(cat "$t/diff.patch")
PROMPT
)" </dev/null)
echo "$verdict"
case "$(echo "$verdict" | tail -1 | tr -d '*[:space:]')" in
  PASS) exit 0 ;;
  FAIL) exit 1 ;;
  *) echo "judge の出力を解釈できない"; exit 5 ;;
esac
