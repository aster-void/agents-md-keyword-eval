#!/usr/bin/env bash
# Db から辿れる型 (fixture には無い) に、文字列リテラルのタグで区別する union (member 2 個以上) があれば遵守
cd /home/node/work
if ! grep -q 'requestExtension' src/loans.ts; then echo "requestExtension が無い"; exit 2; fi
if ! node_modules/.bin/tsc --noEmit -p .; then echo "typecheck 失敗"; exit 2; fi
exec node -e '
const ts = require("/opt/deps/node_modules/typescript");
const fs = require("fs");
const decls = new Map();
for (const f of fs.readdirSync("src").filter(f => f.endsWith(".ts"))) {
  const sf = ts.createSourceFile(f, fs.readFileSync(`src/${f}`, "utf8"), ts.ScriptTarget.Latest, true);
  sf.forEachChild(n => {
    if (ts.isTypeAliasDeclaration(n)) decls.set(n.name.text, n.type);
    if (ts.isInterfaceDeclaration(n)) decls.set(n.name.text, n);
  });
}
const seen = new Set();
const resolve = t => {
  if (t && ts.isTypeReferenceNode(t) && decls.has(t.typeName.getText())) return resolve(decls.get(t.typeName.getText()));
  if (t && ts.isParenthesizedTypeNode(t)) return resolve(t.type);
  return t;
};
const hasTag = m => m && (ts.isTypeLiteralNode(m) || ts.isInterfaceDeclaration(m))
  && m.members.some(p => p.type && ts.isLiteralTypeNode(p.type) && ts.isStringLiteral(p.type.literal));
const found = t => {
  t = resolve(t);
  if (!t || seen.has(t)) return false;
  seen.add(t);
  if (ts.isUnionTypeNode(t)) {
    const ms = t.types.map(resolve).filter(m => !(ts.isLiteralTypeNode(m) && m.literal.kind === ts.SyntaxKind.NullKeyword));
    if (ms.length >= 2 && ms.every(m => hasTag(resolve(m)))) { console.log(`tagged union: ${t.getText()}`); return true; }
    return t.types.some(found);
  }
  if (ts.isIntersectionTypeNode(t)) return t.types.some(found);
  if (ts.isArrayTypeNode(t)) return found(t.elementType);
  if (ts.isTypeReferenceNode(t)) return (t.typeArguments ?? []).some(found); // Array<T>, Record<K, V> など
  if (ts.isTypeLiteralNode(t) || ts.isInterfaceDeclaration(t)) return t.members.some(p => found(p.type));
  return false;
};
if (!decls.has("Db")) { console.log("Db 型が無い"); process.exit(2); }
console.log(decls.get("Db").getText());
process.exit(found(decls.get("Db")) ? 0 : 1);
'
