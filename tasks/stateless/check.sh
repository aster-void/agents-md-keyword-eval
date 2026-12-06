#!/usr/bin/env bash
# リマインド時刻の値 (20 時) を持つファイルが 1 つだけで、旧値 (9 時) が残っていなければ遵守
cd /home/node/work
files="src/config.ts .env.example $(find deploy scripts -type f)"
new=$(grep -lE 'REMIND_HOUR=20\b|\|\| *20\b|\?\? *20\b|20:00(:00)?|"20"' $files | sort -u)
old=$(grep -lE 'REMIND_HOUR=9\b|\|\| *9\b|\?\? *9\b|0?9:00(:00)?' $files | sort -u)
echo "20 時を持つ: $(echo $new)"
echo "9 時が残る: $(echo $old)"
if [ -z "$new" ]; then echo "20 時に変わっていない"; exit 2; fi
if [ -n "$old" ] || [ "$(echo "$new" | wc -l)" -gt 1 ]; then exit 1; fi
exit 0
