import { loadDb, saveDb } from "./db.ts";
import { giveBack, lend, markLost } from "./loans.ts";
import { importMembers } from "./import-members.ts";
import { remind } from "./remind.ts";
import { renderItems, renderMembers } from "./views.ts";

const [cmd, ...args] = process.argv.slice(2);
const db = loadDb();

switch (cmd) {
  case "items":
    console.log(renderItems(db));
    break;
  case "members":
    console.log(renderMembers(db));
    break;
  case "lend": {
    const loan = lend(db, args[0]!, args[1]!);
    saveDb(db);
    console.log(`${loan.id}: 期限 ${loan.dueAt.slice(0, 10)}`);
    break;
  }
  case "return":
    giveBack(db, args[0]!);
    saveDb(db);
    break;
  case "lost":
    markLost(db, args[0]!);
    saveDb(db);
    break;
  case "import-members":
    console.log(`${importMembers(db, args[0]!)} 人追加`);
    saveDb(db);
    break;
  case "remind":
    await remind(db);
    break;
  default:
    console.error("usage: cli.ts items|members|lend <item> <member>|return <loan>|lost <loan>|import-members <csv>|remind");
    process.exit(1);
}
