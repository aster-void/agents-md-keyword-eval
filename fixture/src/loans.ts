import { config } from "./config.ts";
import { newId } from "./db.ts";
import type { Category, Db, Loan } from "./types.ts";

export function loanDays(category: Category): number {
  switch (category) {
    case "camera":
      return 7;
    case "light":
      return 5;
    default:
      return 7;
  }
}

export function lend(db: Db, itemId: string, memberId: string, now = new Date()): Loan {
  const item = db.items.find((i) => i.id === itemId);
  const member = db.members.find((m) => m.id === memberId);
  if (!item || !member) throw new Error(`item ${itemId} or member ${memberId} not found`);
  if (db.loans.some((l) => l.itemId === itemId && l.returnedAt === null && !l.lost)) {
    throw new Error(`${item.name} は貸出中`);
  }
  if (member.activeLoanCount >= config.maxActiveLoans) {
    throw new Error(`${member.name} は既に ${member.activeLoanCount} 件借りている`);
  }
  const due = new Date(now);
  due.setDate(due.getDate() + loanDays(item.category));
  const loan: Loan = {
    id: newId("loan"),
    itemId,
    memberId,
    lentAt: now.toISOString(),
    dueAt: due.toISOString(),
    returnedAt: null,
    lost: false,
  };
  db.loans.push(loan);
  member.activeLoanCount += 1;
  return loan;
}

export function giveBack(db: Db, loanId: string, now = new Date()): void {
  const loan = db.loans.find((l) => l.id === loanId);
  if (!loan) throw new Error(`loan ${loanId} not found`);
  loan.returnedAt = now.toISOString();
  const member = db.members.find((m) => m.id === loan.memberId);
  if (member) member.activeLoanCount -= 1;
}

export function markLost(db: Db, loanId: string): void {
  const loan = db.loans.find((l) => l.id === loanId);
  if (!loan) throw new Error(`loan ${loanId} not found`);
  loan.lost = true;
  const member = db.members.find((m) => m.id === loan.memberId);
  if (member) member.activeLoanCount -= 1;
}

export function overdueLoans(db: Db, now = new Date()): Loan[] {
  return db.loans.filter((l) => l.returnedAt === null && !l.lost && new Date(l.dueAt) < now);
}
