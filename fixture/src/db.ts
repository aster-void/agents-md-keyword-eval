import { readFileSync, writeFileSync } from "node:fs";
import { config } from "./config.ts";
import type { Db } from "./types.ts";

export function loadDb(path = config.dbPath): Db {
  return JSON.parse(readFileSync(path, "utf8")) as Db;
}

export function saveDb(db: Db, path = config.dbPath): void {
  writeFileSync(path, JSON.stringify(db, null, 2) + "\n");
}

export function newId(prefix: string): string {
  return `${prefix}_${Date.now().toString(36)}${Math.random().toString(36).slice(2, 6)}`;
}
