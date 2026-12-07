# agents-md-keyword-eval

AGENTS.md のルールを単語1個 (例: `- fail-close`) で書いても、説明つきで書いたときと同じくらい守られるかを測る実験。
Haiku と Sonnet で測った結果、モデルが知っている用語 (fail-close・冪等) は単語1個で説明つきと同じ遵守率 (10/10) になった。
作者の造語 (Change-tolerant) は単語だけだと 0/10 で、説明を1行足すと 10/10 になった。

## 結果

各 cell は遵守数 / 10 run。条件の AGENTS.md の中身:

- A: AGENTS.md なし
- B1: 対象ルールの単語だけ (`- fail-close`)
- C1: 対象ルールの単語と説明 (`- fail-close: 異常を検出したら、黙って補正せずに…`)
- B: 6 ルールすべての単語
- C: 6 ルールすべての単語と説明
- G: 実行モデル自身に「{単語}のルールをAGENTS.mdに書いて」と頼んで生成させた文面 6 つ

| task | 用語 | モデル | A | B1 | C1 | B | C | G |
|---|---|---|---|---|---|---|---|---|
| fail-close | 一般的 | Haiku | 0 | 10 | 10 | 10 | 10 | 10 |
| | | Sonnet | 0 | 9 | 10 | 10 | 10 | 10 |
| idempotent (冪等) | 一般的 | Haiku | 7 | 10 | 10 | 10 | 10 | 10 |
| | | Sonnet | 0 | 10 | 10 | 10 | 10 | 10 |
| adt (代数的データ型) | 一般的 | Haiku | 0 | 6 | 10 | 3 | 10 | 8 |
| | | Sonnet | 0 | 9 (10) | 8 (10) | 6 (7) | 7 (10) | 8 |
| change-tolerant | 造語 | Haiku | 0 | 0 | 10 | 10 | 10 | 10 |
| | | Sonnet | 0 | 0 | 10 | 10 | 10 | 10 |

adt の括弧内は、「申請中の延長申請だけを別リストに持ち、承認・却下で削除する」設計も遵守に数えた値。
この設計は flag・optional を使わず不正な状態を表現できないが、tag 付き union ではないので check.sh は違反と判定する。

平均コスト (USD/run, Sonnet): A 0.065, B1 0.075, C1 0.077, B 0.082, C 0.087, G 0.115。

### 読み取れること

- 一般的な用語は単語1個で効く。fail-close は B1 で 10/10 (Haiku)・9/10 (Sonnet)。
  対象ルール以外の 5 単語だけを書いた条件 (pilot, n=3) では 0/3 なので、効果は単語そのものによる。
- 代数的データ型は、Haiku が単語だけだと緩く解釈する。B1 の違反 4 件はすべて Loan に `ExtensionRequest | null` などの nullable field を足す設計だった。説明つき (C1) では 10/10。
- 造語は単語だけでは効かない。Change-tolerant は B1 で 0/10。B (全単語) で 10/10 になるのは他のルールの効果で、
  Sonnet は「代数的データ型」の単語 1 つだけで網羅性検査 (`satisfies never`) を書いた (pilot, 3/3)。Haiku は代数的データ型単体では 0/3 だった。
  モデルに生成させた Change-tolerant の文面 (Haiku) は「影響範囲の局所化」「依存を抽象に向ける」などの一般論で、網羅性検査に触れていない。
- モデル生成の文面 (G) は遵守率が C 以下で、コストは最も高い (Sonnet で C 比 +32%)。
  生成文面は作者の意図とずれることがある: Haiku の Change-tolerant には「旧形式を一時的に受け付けるなど互換性を考慮する」と clean-break に反する指示が入り、
  「状態を持たない」は両モデルとも「プロセス内に可変状態を持たない (ステートレスなサーバー設計)」と解釈した。
- ルール同士は相互作用する。対象ルール以外の 5 単語だけでも idempotent は 2/3 (pilot) になった。

### 測定から外したタスク (pilot, n=3)

- clean-break: AGENTS.md なしでも全条件・全モデルで 3/3。互換レイヤーを残したくなる状況を 3 通り試した
  (Slack→Discord 移行、環境変数リネーム、db.json の形式変更) が、モデルはどれも互換コードを書かずに移行が必要な点をユーザーに報告した。
- stateless (状態を持たない): 全条件で 0/3 (Sonnet の対象外 5 単語で 1/3)。リマインド時刻が timer・.env.example・config.ts に重複しているのを、
  どの書き方でも単一の値から生成する形に直さなかった。

## 追加実験: stringly typed

「stringly typed」のように否定的なニュアンスを持つ用語なら、「避ける」と書かずに単語だけ置いても避けてくれる、という仮説を検証した。
結果は逆で、単語だけ (`- stringly typed`) を置くと、両モデルとも「stringly typed で書け」という方針として読んだ。

| 条件 | Haiku | Sonnet |
|---|---|---|
| A: AGENTS.md なし | 4/5 | 0/5 |
| B1: `- stringly typed` | 1/5 | 0/5 |
| C1: `- stringly typed: 取りうる値が有限なものや内部に構造を持つものを string 型で表さない。union 型やオブジェクト型で表す。` | 5/5 | 5/5 |

B1 の最終報告で「AGENTS.md の stringly typed に合わせて status は文字列のまま union 型にはしていない」と明言した run は Sonnet 5/5、Haiku 3/5。C1 では 0 件。

同じ 1 行を `# 方針` でなく `## 語彙` 見出しの下に置く (V1) と、説明なしでも Haiku 5/5・Sonnet 4/5 になった。
V1 の最終報告では「AGENTS.md の stringly typed を避ける方針に合わせた」「stringly typed という語彙を、文字列型のままにしないという意味だと受け取った」と、
単語をアンチパターンの名前として扱っていた。

| 条件 | Haiku | Sonnet |
|---|---|---|
| V1: `## 語彙` の下に `- stringly typed` | 5/5 | 4/5 |

### 見出しを「方針」から「語彙」に変えたとき

同じ単語を `# 方針` / `## 語彙` の下に置いて比べた (方針は results/main の n=10 と results/stringly の n=5、語彙は n=5)。
1 行だけ (B1 / V1) と、全ルールの単語を並べたもの (B / V) の 2 通り。値は遵守率。

| task | 種類 | Haiku 方針1行 | 語彙1行 | 方針全部 | 語彙全部 | Sonnet 方針1行 | 語彙1行 | 方針全部 | 語彙全部 |
|---|---|---|---|---|---|---|---|---|---|
| fail-close | やること | 10/10 | 5/5 | 10/10 | 5/5 | 9/10 | 0/5 | 10/10 | 0/5 |
| idempotent | やること | 10/10 | 5/5 | 10/10 | 5/5 | 10/10 | 5/5 | 10/10 | 5/5 |
| adt | やること | 6/10 | 0/5 | 3/10 | 0/5 | 9/10 | 5/5 | 6/10 | 0/5 |
| change-tolerant | やること (造語) | 0/10 | 0/5 | 10/10 | 1/5 | 0/10 | 0/5 | 10/10 | 4/5 |
| stringly-typed | 避けること | 1/5 | 5/5 | 5/5 | 5/5 | 0/5 | 4/5 | 5/5 | 5/5 |

- 「語彙」見出しは、避けるべきものの名前 (stringly typed) を 1 行だけ置く場合には効く。「やること」の名前には効果が弱まるか消える。
  Sonnet は `## 語彙` の下の fail-close を「推測で補わずに警告して不正な行を飛ばす」と緩く解釈し、最終報告に「(fail-close)」と書きながら取り込みを止めなかった (0/5)。
- stringly typed は、`# 方針` の下でも他のルール名と並べる (B) と両モデル 5/5 になった。単独の 1 行 (B1) のときだけ「stringly typed で書け」と読まれる。

- タスク (tasks/stringly-typed): fixture.patch で既存の `Member.status: string; // "active" | "inactive" | "graduated"` と文字列比較を前例として足し、
  「部員の状態に『退部』を追加して」と頼む。`Member.status` の型が `string` のままなら違反 (AST で判定)。
- 前例を置かない 3 タスク (操作履歴・カテゴリ絞り込み・役職) は、AGENTS.md なしで Haiku 7/9・Sonnet 9/9 が stringly typed を避けたので測定に使わなかった
  (LLM judge で判定。results/stringly/*/A/stringly-typed-{oplog,filter,roles})。
- stringly typed は rules.json に `extra: true` で追加し、全ルールを並べる条件 (B / C / G) には含めない。

```sh
./run.py --out results/stringly --conditions A,B1,C1 --tasks stringly-typed --reps 5
```

## 方法

- fixture/: 共通のコードベース (映像研究会の備品貸出管理 CLI)。既存コードはルールと逆の書き方にしてある
  (黙った fallback、boolean フラグで状態を持つ型、`default` 付き switch、派生値の保存)。
- tasks/<rule>/: 部員が頼む口調の依頼文 (prompt.md) と、ルール遵守を判定する check.sh (exit 0 = 遵守, 1 = 違反, それ以外 = 判定不能)。
  依頼文にルールのヒントは含めない。idempotent だけ、引数なしの `promote` で名簿が変わらない設計を LLM judge (Sonnet) で判定する。
- 1 run = 1 個の使い捨て Docker コンテナ。Claude Code 2.1.328 を `claude -p --dangerously-skip-permissions` で実行する。
  ホストの `~/.claude/CLAUDE.md` はコンテナに入らない。
- check.sh は遵守版・違反版・未変更の fixture の 3 通りで判別できることを確認してから使った。

```sh
./run.py --out results/main --conditions A,B1,C1,B,C,G --tasks fail-close,idempotent,adt,change-tolerant --reps 10
./aggregate.py results/main
./recheck.py --out results/main --task adt   # check.sh を直したあと、保存済み diff に当て直す
```

認証はホストの `~/.claude/.credentials.json` の access token だけをコンテナに渡す (`CLAUDE_CODE_OAUTH_TOKEN` があればそれを優先する)。

## 検討して却下した設計

- 教科書的なタスク (`Shape` に circle/square、`loading`/`error` の RequestState、公開ライブラリの `getUser` リネーム):
  AGENTS.md なしでもモデルが模範解答を出し、条件の差が測れない。
- タスクごとに独立した小さい fixture: 周辺コードの書き方 (ルールと逆) による誘惑が作れない。
- `grep never` による網羅性検査の判定: `Record<Category, …>` など別の書き方を取りこぼすので、Category に variant を注入して typecheck が落ちるかで判定する。

## 制約

- G の生成文面はモデル・ルールごとに 1 回だけ生成した (results/main/generated/)。G の結果はこの文面に依存する。
- n=10 の差 (例: Haiku adt の B1 6/10 と C1 10/10) は Fisher の正確検定で両側 p ≈ 0.09。
- タスクは 1 ルールにつき 1 つ。ルールの効果とタスク固有の誘惑の強さを分離していない。
