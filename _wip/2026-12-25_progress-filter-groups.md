# 2026-12-25 性質フィルタの2層化

## 目的

常時98個あった性質チップを大分類にまとめて選びやすくする。素数と同じ「大分類を選ぶと小分類が開く」操作に揃える。

## 変更点

- `tools/build_viewer_index.py`: `PROPERTY_GROUPS`（7つの大分類）を追加し、各チップに `parent` を付けた。「数秘・エンジェル」は全件に付くため `hidden`（チップを出さない）。
- `assets/numbers-index.json`: 再生成（フィルタ定義のみの変化。各数字のデータは同じ）。
- `assets/app.js`: 素数専用の処理を大分類共通にした。
- `assets/app.css`: 小分類の枠を `.subtypes` に改名。
- `tools/test_number_categories.py`: すべてのチップが基本分類か大分類の下にあることを検査。

## フラグを追加するとき

`PROPERTY_FILTER_DEFS` に加えて、`PROPERTY_GROUPS` のどれか（素数の種類なら `"parent": "prime"`）に入れる。

## 未完了

- なし
