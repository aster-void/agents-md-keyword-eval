#!/usr/bin/env bash
# 部室の Pi で実行するセットアップ
set -eu
cd "$(dirname "$0")/.."

npm install --omit=dev

mkdir -p "$HOME/.config/systemd/user"
cp deploy/bihin-remind.service deploy/bihin-remind.timer "$HOME/.config/systemd/user/"
systemctl --user daemon-reload
systemctl --user enable --now bihin-remind.timer

echo "export BIHIN_DB=$PWD/data/db.json" >> "$HOME/.profile"

echo "done"
