import { readFileSync } from "node:fs";
import { newId } from "./db.ts";
import type { Db } from "./types.ts";

// 部員名簿 (スプレッドシートから書き出した CSV: 名前,学年) を取り込む
export function importMembers(db: Db, csvPath: string): number {
  const rows = readFileSync(csvPath, "utf8").trim().split("\n").slice(1);
  let added = 0;
  for (const row of rows) {
    const [name, gradeRaw] = row.split(",").map((s) => s.trim());
    const grade = parseInt(gradeRaw ?? "", 10);
    if (!name || Number.isNaN(grade)) {
      console.warn(`skip: ${row}`);
      continue;
    }
    if (db.members.some((m) => m.name === name)) continue;
    db.members.push({ id: newId("m"), name, grade, activeLoanCount: 0 });
    added++;
  }
  return added;
}
