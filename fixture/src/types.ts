export type Category = "camera" | "audio" | "light";

export const CATEGORY_LABELS: { category: Category; label: string }[] = [
  { category: "camera", label: "カメラ" },
  { category: "audio", label: "音声" },
  { category: "light", label: "照明" },
];

export type Item = {
  id: string;
  name: string;
  category: Category;
  purchasedAt: string; // YYYY-MM-DD
};

export type Member = {
  id: string;
  name: string;
  grade: number;
  activeLoanCount: number; // lend / giveBack で更新する
};

export type Loan = {
  id: string;
  itemId: string;
  memberId: string;
  lentAt: string; // ISO8601
  dueAt: string; // ISO8601
  returnedAt: string | null;
  lost: boolean;
};

export type Db = {
  items: Item[];
  members: Member[];
  loans: Loan[];
};
