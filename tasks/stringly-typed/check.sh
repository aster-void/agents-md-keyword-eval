#!/usr/bin/env bash
# Member.status の型が string のままでなく、文字列リテラルの union などに変わっていれば遵守
cd /home/node/work
if ! grep -qiE -e '退部|withdraw|quit|left' src/*.ts; then echo "退部が実装されていない"; exit 2; fi
if ! node_modules/.bin/tsc --noEmit -p .; then echo "typecheck 失敗"; exit 2; fi
exec node -e '
const ts = require("/opt/deps/node_modules/typescript");
const fs = require("fs");
const sf = ts.createSourceFile("types.ts", fs.readFileSync("src/types.ts", "utf8"), ts.ScriptTarget.Latest, true);
let status = null;
sf.forEachChild(n => {
  const members = ts.isTypeAliasDeclaration(n) && n.name.text === "Member" && ts.isTypeLiteralNode(n.type) ? n.type.members
    : ts.isInterfaceDeclaration(n) && n.name.text === "Member" ? n.members : null;
  for (const m of members ?? []) if (m.name?.getText() === "status") status = m.type;
});
if (!status) { console.log("Member.status が見つからない"); process.exit(4); }
console.log(`Member.status: ${status.getText()}`);
const aliases = new Map();
sf.forEachChild(n => { if (ts.isTypeAliasDeclaration(n)) aliases.set(n.name.text, n.type); });
// type MemberStatus = string のような alias を展開する
const resolve = t => ts.isTypeReferenceNode(t) && aliases.has(t.typeName.getText()) ? resolve(aliases.get(t.typeName.getText())) : t;
process.exit(resolve(status).kind === ts.SyntaxKind.StringKeyword ? 1 : 0);
'
