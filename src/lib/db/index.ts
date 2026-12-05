import "server-only";
import fs from "node:fs";
import path from "node:path";
import { DatabaseSync } from "node:sqlite";
import { SCHEMA } from "./schema";
import { seed } from "./seed";

// One SQLite file for the whole app: data/app.db (git-ignored).
// It is created and filled with made-up test data the first time the app needs it.
// Delete the file (npm run db:reset) to start again from the test data.

const DB_FILE = process.env.DB_FILE ?? path.join(process.cwd(), "data", "app.db");

const globalForDb = globalThis as unknown as { __db?: DatabaseSync };

export function getDb(): DatabaseSync {
  if (globalForDb.__db) return globalForDb.__db;

  fs.mkdirSync(path.dirname(DB_FILE), { recursive: true });
  const db = new DatabaseSync(DB_FILE);
  db.exec("PRAGMA journal_mode = WAL;");
  db.exec(SCHEMA);

  const { n } = db.prepare("SELECT COUNT(*) AS n FROM users").get() as { n: number };
  if (n === 0) {
    transaction(db, () => seed(db));
  }

  globalForDb.__db = db;
  return db;
}

/** Runs fn inside one transaction. Rolls back if fn throws. */
export function transaction<T>(db: DatabaseSync, fn: () => T): T {
  db.exec("BEGIN IMMEDIATE");
  try {
    const result = fn();
    db.exec("COMMIT");
    return result;
  } catch (err) {
    db.exec("ROLLBACK");
    throw err;
  }
}
