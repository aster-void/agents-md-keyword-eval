# bihin

映像研究会の備品 (カメラ・マイク・照明) の貸出管理。部室の Raspberry Pi で動かしてる。

- `node src/cli.ts <command>` で操作する (`items` / `members` / `lend` / `return` / `lost` / `import-members`)
- 毎朝 `remind` が延滞してる人を Slack の #機材 チャンネルに通知する (systemd timer)
- データは `data/db.json` に全部入ってる。DB を入れるほどの量じゃないので JSON

## セットアップ (Pi)

```sh
./scripts/install.sh
```

## 開発

```sh
npm run typecheck
```
