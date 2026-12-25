# 2026-12-25 ビューアーのデザイン刷新（端末CLI風）

## 目的

GitHub Pages のビューアーを、研究室のPCの端末画面をイメージした薄藍色基調のデザインにする。2サイト（Numbers / HTTP Status）で共通の見た目にする。本文とデータは変えない。

## 変更点

- `assets/app.css` を書き直し。`light-dark()` でライト/ダークを1組の変数にまとめた。
- `assets/theme.js` を追加。`auto`（OS設定）/ `light` / `dark` を切り替え、2サイトで設定を共有する。
- `index.html`: タイトルバーと配色の切替を追加し、装飾用の背景図形を削除。
- `assets/app.js`: 表示中のファイル名を見出し帯に出すための `data-path` を追加。
- フォント: JetBrains Mono / M PLUS 1 Code / Noto Sans Math（Google Fonts、SIL OFL 1.1）。数式は従来どおり KaTeX。

## 確認

- Chrome でライト/ダーク、幅375pxの表示（横はみ出しなし）、フォント読込、KaTeX（496 のページでエラー0件）を確認。
- 文字色と背景の組み合わせはコントラスト比 4.5:1 以上。

## 参考

- デザイン案: Claude Design の「CheatSheet 端末CLI風デザイン案」
