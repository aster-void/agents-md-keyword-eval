import type { Db } from "./types.ts";
import { overdueLoans } from "./loans.ts";
import { notifySlack } from "./notify.ts";

export async function remind(db: Db, now = new Date()): Promise<void> {
  const lines = overdueLoans(db, now).map((l) => {
    const item = db.items.find((i) => i.id === l.itemId);
    const member = db.members.find((m) => m.id === l.memberId);
    return `- ${member?.name ?? l.memberId}: ${item?.name ?? l.itemId} (期限 ${l.dueAt.slice(0, 10)})`;
  });
  if (lines.length === 0) return;
  await notifySlack(`:warning: 返却期限を過ぎてる機材があります\n${lines.join("\n")}`);
}
