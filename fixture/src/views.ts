import { CATEGORY_LABELS } from "./types.ts";
import type { Db, Item } from "./types.ts";

function categoryLabel(item: Item): string {
  return CATEGORY_LABELS.find((c) => c.category === item.category)?.label ?? item.category;
}

export function renderItems(db: Db): string {
  return db.items
    .map((item) => {
      const loan = db.loans.find((l) => l.itemId === item.id && l.returnedAt === null);
      const status = !loan ? "在庫" : loan.lost ? "紛失" : `貸出中 (〜${loan.dueAt.slice(0, 10)})`;
      return `${item.id}\t[${categoryLabel(item)}] ${item.name}\t${status}`;
    })
    .join("\n");
}

export function renderMembers(db: Db): string {
  return db.members
    .map((m) => `${m.id}\t${m.name} (${m.grade}年)\t貸出中 ${m.activeLoanCount} 件`)
    .join("\n");
}
