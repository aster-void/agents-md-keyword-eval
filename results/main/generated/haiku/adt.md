# AGENTS.md

## 代数的データ型（ADT）のルール

### 基本方針
- 取りうる状態は**直和型（sum type / tagged union）**で表現する。
- 関連する値のまとまりは**直積型（レコード / struct）**で表現する。
- 状態を複数の bool フラグや nullable フィールドの組み合わせで表現しない。
  例: `isLoading: boolean` + `data: T | null` + `error: E | null` は使わず、`Loading | Loaded<T> | Failed<E>` のようなバリアントにする。
- 「ありえない状態」を型で作れないように設計する。

### 分岐
- バリアントによる分岐は**網羅的パターンマッチ**（`switch` / `match` など）で書く。
- `default` / `_` による握りつぶしは原則禁止。新バリアント追加時にコンパイラが未処理箇所を検出できるようにする。
- TypeScript では `never` を使った exhaustive check を入れる:
  ```ts
  type Shape = { kind: "circle"; r: number } | { kind: "rect"; w: number; h: number };

  function area(s: Shape): number {
    switch (s.kind) {
      case "circle": return Math.PI * s.r ** 2;
      case "rect":   return s.w * s.h;
      default: {
        const _exhaustive: never = s;
        throw new Error(`unhandled: ${JSON.stringify(_exhaustive)}`);
      }
    }
  }
  ```
- Rust では `enum` + `match` を使い、`_ =>` で全バリアントを隠さない。

### 命名
- 判別子（`kind` / `tag` / `type`）を各バリアントに必ず持たせる。
- バリアント名はドメイン語彙を使う（例: `Pending`, `Paid`, `Refunded`）。`Type1`, `Other`, `Misc` のような汎用名は避ける。

### 欠損・失敗の表現
- 値の欠損は `null` / `undefined` / 番兵値ではなく `Option` / `Maybe` 相当の型で表す。
- 失敗可能な処理は、例外よりも `Result` / `Either` 相当の型で戻り値として表すことを優先する（境界層・ライブラリ都合を除く）。

### 生成と不変条件
- 不変条件のある型は smart constructor（検証付きの生成関数）経由でのみ作る。検証を通らない値を直接組み立てさせない。
- ADT の値は原則イミュータブルに扱う。

### 使い分け
- バリアントが1つしかない場合は直和型にせず、素直なレコードにする。
- 外部入力（JSON、DB、API）を ADT に変換する境界では、未知の値を検出してエラーにする（黙ってデフォルト値にしない）。

### テスト
- バリアントを追加・変更したら、そのバリアントを扱う分岐と変換処理のテストを追加する。
