# AGENTS.md — CheatSheet of Numbers (0-1999)

> **このファイルが AI エージェント向け指示の SSOT（Single Source of Truth）です。**
> Codex（Desktop / IDE / CLI / Cloud）・GitHub Copilot（coding agent / VS Code / CLI）・Claude（Claude Code / Cowork / Desktop）・その他の AI ツールは、本ファイルの指示に従ってください。
> `.github/copilot-instructions.md` と `CLAUDE.md` は本ファイルへのポインタであり、内容の重複記載はしません。指示の追加・変更は **必ず本ファイルのみ** を編集してください。

## 前提条件（必読）

- 回答は必ず日本語でしてください。
- 変更量が 500 行を超える可能性が高い場合は、事前に「この指示では変更量が 500 行を超える可能性がありますが、実行しますか?」と確認してください。
- 大きい変更（多数ファイル生成、構成変更、ルール追加など）を加える場合、まず計画を提示し「このような計画で進めようと思います。」と提案してください。
- 大きい変更（複数ファイルにまたがる編集、目次の大幅更新、運用ルールの追加など）を行った場合は、公開可能な範囲で `_wip/` に進捗レポートを残してください。
  - 推奨ファイル名: `YYYY-MM-DD_progress.md`
  - 最低限入れる内容: 目的 / 変更点の要約 / 影響範囲（編集したファイル）/ 未完了タスク / 参考リンク
- 不確かな点がある場合は、既存ファイル（特に `index.md` と `numbers/`）を探索し、ユーザーに「こういう理解で合っていますか？」と確認してください。

## リポジトリ概要

0〜1999 の数字について、次をまとめたチートシート集です。

- 数学的な性質（素因数分解・約数・トーシェント関数・表記など）
- 科学・文化に関する一次情報への導線（主に Wikipedia 等へのリンク）

### 技術スタック

- 形式: Markdown（静的ドキュメント）
- ビルド: なし（ページ生成のための補助スクリプトを同梱）
- 依存: Python 標準ライブラリのみ（追加の `pip install` 不要）

## ディレクトリ構成と役割

```
./
├── AGENTS.md                # AI 向け指示の SSOT（このファイル）
├── CLAUDE.md                # Claude 用ポインタ（編集しない）
├── .github/
│   └── copilot-instructions.md  # Copilot 用ポインタ（編集しない）
├── index.md                 # 入口（0〜1999 目次）
├── index.html               # Numbers Lore Viewer（GitHub Pages の閲覧 UI）
├── assets/                  # ビューアーの JS/CSS と検索インデックス（numbers-index.json は生成物）
├── README.md                # リポジトリ概要
├── numbers/                 # 各数字の個別ページ（基本は 1 数字 = 1 ファイル）
│   ├── 0xx/                 # 000〜099
│   ├── 1xx/                 # 100〜199
│   ├── ...                  # 2xx/〜9xx/（200〜999）
│   └── 10xx/〜19xx/         # 1000〜1999
├── _template/               # 執筆テンプレート（number.md）
├── tools/                   # 生成・補助スクリプト
│   ├── generate_numbers.py  # メイン生成スクリプト
│   ├── number_range.py      # 収録上限と各数字のフォルダ名
│   ├── build_viewer_index.py    # ビューアー検索インデックス生成（フィルタ定義もここ）
│   ├── check_internal_links.py  # 内部リンク検査
│   ├── check_viewer_filters.py  # ページのフラグとビューアーのフィルタの同期検査
│   ├── wikipedia_ja.py      # Wikipedia（日本語）連携
│   ├── wikipedia_quote_math.py        # 引用中の数式の整形、旧キャッシュの欠損判定
│   ├── wikipedia_ja_verified_quotes_v1.json # 原文照合で復元した旧引用と出典の版番号
│   ├── check_wikipedia_katex.cjs      # 生成済みの引用をビューアーと同じKaTeXで検査
│   ├── wikidata_cc0.py      # Wikidata（CC0）連携
│   ├── wikipedia_ja_pins_v1.json                 # 引用ピン留め設定
│   ├── wikipedia_ja_importance_overrides_v1.json # 重要度閾値の上書き設定
│   ├── wolfram_enrichment_v1.json                # Wolfram Knowledgebase 由来の科学データ（元素/小惑星/NGC）
│   ├── science_notes_v1.json                     # 核種・波長・メシエ番号などの説明と出典
│   ├── number_math_notes_v1.json                 # 定数の近似・幾何・暦など、個別の数についての数学ノート
│   ├── real_constants_v1.json                    # 実数の定義・十進展開・出典。先頭桁と丸め値は生成時に算出
│   ├── number_lore_v1.json                       # 数秘・占術・名数など『文化的ないわれ』のキュレーションデータ
│   ├── oeis_comments_ja_v1.json                  # OEIS %C コメントの和訳（CC BY-SA 4.0、oeisdata ミラー由来）
│   └── _cache/              # 取得キャッシュ（通常 Git 管理しない）
├── _wip/                    # 作業途中メモ（公開してよい内容のみ）
├── .private/                # 非公開メモ（コミット対象外の下書き等）
└── LICENSE                  # CC BY-SA 4.0
```

## 執筆ルール（重要）

### 1ファイル=1数字

- 0〜999 は百ごとのフォルダに置き、ファイル名を3桁にゼロ埋めする（例: `numbers/0xx/031.md`、`numbers/4xx/496.md`）。
- 1000〜1999 も百ごとのフォルダに置き、4桁のファイル名を使う（例: `numbers/10xx/1000.md`、`numbers/19xx/1999.md`）。

### 生成物の扱い

- `numbers/` 配下と `index.md` / `README.md` は、原則として `tools/generate_numbers.py` で生成します。
- 内容やフォーマットを変更する場合は、個別ファイルの手編集ではなく、**まず生成スクリプト側の更新を優先**してください（整合性維持のため）。
  - `README.md` の文面は `tools/generate_numbers.py` の `render_readme()` から生成されます。

### 数式（KaTeX）記法

VS Code 上で **KaTeX** 記法（拡張機能 `jeff-tian.markdown-katex`、`.vscode/extensions.json` で推奨済み）を用います。

- インライン数式: `$...$` / 別行立て: `$$...$$`（`\(...\)` や `\[...\]` は使わない）
- `numbers/` 配下の表記ゆれを避けるため、数式化が必要な表現は **生成スクリプト側で整形**する
- Wikipedia 由来の短い引用は基本は原文のまま扱う。
  - **数式表記を KaTeX に整形して掲載する場合**は「整形版（改変あり）」として扱い、引用行に `整形`（例: 「短い引用・整形」）と改変がある旨を明記する。
  - 原文と整形版の併記は原則不要（可読性を優先）。
- **整形時の注意（既知の不具合防止）**: HTML 実体参照（`&times;` `&minus;` など）は KaTeX 記号（`\times` `-`）へ**必ずデコードしてから**整形すること。数式と後続の説明文が連結されて誤った等式（例: `$715 = 714$`）にならないよう、式と文の境界を保持すること。
- Wikipedia の箇条書き、`<math>`、上付き・下付き、分数の境界は取得時に保存する。旧キャッシュで項が失われている場合は、原文を特定できたときだけ復元し、対応する版番号を残す。引用を短くするときは、完結した式や文の境界で区切り「一部省略」を付ける。

### 内容の方針（公開に耐えるための注意）

- Wikipedia / 解説サイト等の本文を長文で転載しない（要約＋参照リンク中心）。
- 引用する場合は短くし、出典 URL を必ず添える。
- 断定が難しい「文化的ないわれ」は、一次情報へのリンクを付けた上で、言い切りを避ける。
- Wikipedia は CC BY-SA。本リポジトリ（CC BY-SA 4.0）と整合は取りやすいが、無制限の転載は避け「要約＋リンク」を基本とする。
- Wikidata の構造化データは CC0。規格・コード等の"事実データ"は Wikidata 由来で自動拡充し、一次情報へリンクする。
- 数学的性質の記述（素因数分解・約数・トーシェント等）を追加・変更した場合は、可能なら計算機（Python / Wolfram 等)で検算する。
  - 所有者の PC（Halvan）では、ローカルの Wolfram Engine 15.0（公式の [AgentTools](https://github.com/WolframResearch/AgentTools) 経由）を先に使う。無料版の同時起動は 4 つまで。導入済みの [Jupyter MCP](https://github.com/datalayer/jupyter-mcp-server)（SymPy・SciPy・Z3。主に使う）と [SageMath MCP](https://github.com/XBP-Europe/sagemath-mcp)（数論と代数。Docker Desktop の起動が必要）は、検算と、Engine が満員のときやつながらないときの代わりに使う。どれも使えない環境（クラウドなど）では Python で検算する。
- 数列への所属（多角数・幸運数・ウラム数・各種特殊素数など）は **`generate_numbers.py` 内で自前計算**し、出典として OEIS の A 番号リンクを添える。外部サイトから所属データを取得・転載しない。
- 元素・小惑星・NGC 等の科学データの詳細（分類・原子量・発見年・星座など）は Wolfram Knowledgebase 由来（`tools/wolfram_enrichment_v1.json` に同梱）とし、出典を明記する。
- 個別の数学ノートは `tools/number_math_notes_v1.json` に、科学の補足は `tools/science_notes_v1.json` に説明と出典をまとめる。本文とビューアー検索は同じデータを使う。
- Issue に由来する数学・科学・文化の項目や実数の定義には `"issue": 7` のように起票番号を付けると、対応するページをビューアーで `#7` と検索できる。複数の Issue に共通する説明は元の番号を保ち、`"related_issues": [38, 47]` のように関連番号を追加する。
- 実数の数字列を追加する場合は、`tools/real_constants_v1.json` に定義・出典と、検算した十進展開の先頭を固定小数点の文字列で記録する。4桁に丸めるために、少なくとも5番目の有効数字まで保存する。数字ページへの対応は、符号と小数点を除いて最初の非ゼロの桁から数えた3・4桁と、有効数字3・4桁に四捨五入した値から生成する。例えば $\ln 3 = 1.098612\ldots$ の先頭4桁は1098、丸め値は1.099で1099に対応する。
- 数秘術・エンジェルナンバー・吉凶・語呂合わせ等の「文化的ないわれ」は『数秘・占術・文化のいわれ』セクションに集約する。科学的根拠のない伝承である旨を各ページで明記し、断定を避ける（『〜とされる』）。
  - 機械導出（数秘還元値・エンジェルナンバー・ヘブライ数字）は `generate_numbers.py`、キュレーション項目は `tools/number_lore_v1.json` を編集する（生成物の手編集をしない）。
  - **収録しないもの**: 性的・差別的・反社会的な含意を持つネットスラング、現役占術家の独自体系（数意学・数魂など。著作権・独自性への配慮）。
- 概要の「フラグ」は、そのページに収録されている『いわれ』の種類（数学/科学・技術/規格・コード/文化・いわれ）を全域から列挙する目次である。**各フラグの詳細な解説は対応セクション 1 箇所のみ**に置き、セクション間で解説を重複させない（数学フラグの定義＋根拠は『数学的性質』の「フラグの解説」に集約。Wikipedia『性質（要約）』には機械導出の分類・フラグを再掲しない）。
- GitHub Pages は **Jekyll を使わず静的配信**する（`.github/workflows/jekyll-gh-pages.yml` がリポジトリを `_site` へコピーし `.nojekyll` を置く）。閲覧 UI は `index.html`＋`assets/`（Numbers Lore Viewer）で、**生の `.md` を fetch して描画する**ため、Jekyll でビルドしてはならない（`.md` が `.html` に変換され動作しなくなる。過去には引用内の `{{` による Liquid 構文エラーでビルド失敗も発生）。
  - 数式は KaTeX auto-render で表示（`index.html` で読込、`assets/app.js` の `renderMathIn`）。
  - ビューアーの検索インデックス `assets/numbers-index.json` は `tools/build_viewer_index.py` で生成する（`generate_numbers.py` 実行時に自動同期）。手編集しない。
  - 生成物には Liquid 構文と誤認される `{{` / `{%` を含めない（`generate_numbers.py` が出力時に `{ {` / `{ %` へ無害化。将来 Jekyll 化する場合への備えとして維持）。

### 情報源とライセンス（採否の判断基準）

外部情報を取り込む前に、**利用規約が (1) CC BY-SA 4.0 での再配布 と (2) プログラムによる取得 を許すか**を必ず確認し、下表を更新してください。

| 情報源 | 用途 | ライセンス | 可否・運用 |
| --- | --- | --- | --- |
| Wikipedia（ja/en） | 概要・性質・文化 | CC BY-SA | **採用**。要約＋短い引用＋出典 URL |
| Wikidata | 規格・コード等の事実データ | CC0 | **採用**。自動拡充 |
| Wolfram Knowledgebase | 元素・小惑星・NGC | — | **採用**。`tools/wolfram_enrichment_v1.json` に同梱（オフライン） |
| [Mattia Verga / OpenNGC](https://github.com/mattiaverga/OpenNGC) | NGC とメシエ番号の対応 | CC BY-SA 4.0 | **採用**。公開 CSV から収録範囲を抽出し、帰属・ライセンス・抜粋した旨を掲載する |
| 原論文、大学・学会・公的機関の資料、国立国会図書館の書影 | 数学・科学・暦の事実、歴史的な記載の確認 | 資料ごと | **参照リンク**。検算した数値や確認した事実を自分の言葉で記述する |
| ICメーカーのデータシート・型番ガイド、設計者の口述史 | IC型番の区分、仕様、命名の経緯 | 各権利者に帰属 | **参照リンク**。メーカー・製品ごとに確認した仕様や設計者が語った事実を独自に説明する。本文・図表の転載や一括取得は行わない |
| NIST Digital Library of Mathematical Functions (DLMF) | 定数や特殊関数の定義式 | NIST 著作権 | **参照リンク**。数値は独立に計算し、式の意味・用途を自分の言葉で記す。[利用条件](https://dlmf.nist.gov/about/notices) |
| OEIS | 数列の A 番号・定義 | CC BY-SA 4.0 | **採用（リンクのみ）**。⚠️ 利用規約 §10 と robots.txt が自動アクセスを禁止。`oeis.org/search` をバッチで叩かないこと。データが要る場合は GitHub ミラー `oeis/oeisdata` を clone する |
| ja.Wiktionary / Wikibooks | 漢数字の字源など | CC BY-SA 4.0 | 未採用（採用可）。Wikipedia と同じ基盤で追加できる |
| 青空文庫（PD 本文）/ NDL（保護期間満了資料） | 文化的いわれの一次資料 | PD ほか | 未採用（採用可）。PD 部分は CC BY-SA を後付けせず、由来をファイル単位で明記する |
| OEIS の %C コメント（`oeis/oeisdata` clone 経由） | 数学的性質の補足（**和訳**） | CC BY-SA 4.0 | **採用**。和訳・要約を `tools/oeis_comments_ja_v1.json` に収録し、数列フラグの解説に帰属付きで追記。EULA §3 の帰属（OEIS の名称＋ A 番号 URL）と改変（翻訳）表示を必ず付ける |
| en/zh Wikipedia・en.wiktionary・en.wikiquote | 数字の文化・迷信・語源・引用（**和訳**） | CC BY-SA 4.0 | **採用**。和訳エントリを `tools/number_lore_v1.json` に収録（中国の数字文化＝kikkyo/goro、数詞の語源＝gogen カテゴリ）。text 末尾に出典と「和訳・改変あり」を明記 |
| Project Gutenberg / sacred-texts / Wikisource の PD 古典 | 数のいわれの一次資料（**和訳**） | PD（要ファイル単位確認） | **採用**。Westcott『Numbers: Their Occult Power and Mystic Virtues』(1911) 由来のエントリを `number_lore_v1.json` に収録済み。追加候補: Conant『The Number Concept』(1896)。PG 由来は本文から「Project Gutenberg」の商標表記を除去。sacred-texts は ⚠ 付きファイルと解説文（J.B. Hare 著作権）を除外 |
| ヴェーダ文献の英訳と訳注 | 神々の数とその解釈 | 旧版英訳本文は PD | **採用**。[Müller 訳（1884年）](https://upanishads.org.in/u/brihadaranyaka/p/3.9.1) と [Griffith 訳（1896年）](https://sacred-texts.com/hin/rigveda/rv01139.htm) の該当節のみを和訳・要約。Haug の訳注は解釈の参照先。現代のサイト解説・図版は対象外。一括取得しない |
| WDF 競技規則・PDC の記事 | ダーツの競技規則と通称 | 各権利者に帰属 | **参照リンク**。規則を自分の言葉で説明し、得点は独立に検算する。原文・図表の転載や一括取得は行わない |
| W3C 仕様、ISO 規格の公開プレビュー、JEDEC 外形を引くメーカー図面、製品の仕様ページ | インチで決めた寸法（ピン間隔・ねじ・用紙・ラックなど）の確認 | 各権利者に帰属 | **参照リンク**。インチの値だけを確認し、ミリメートルへの換算と丸めは独立に計算する。製品が併記するミリ値と換算値は分けて書く。本文・図表の転載や一括取得は行わない |
| 競技団体の規則（IFAB・NFL・MLB・NBA・ICC・R&A・USGA・World Athletics・ITF・USBC・NHL・WDF）、FAA AIP GEN 2.6 | ヤード・フィートで決めた競技の寸法、航空の単位の確認 | 各権利者に帰属 | **参照リンク**。換算は Decimal で独立に計算し、規則の併記値と厳密な換算値を区別して書く。原文・図表の転載や一括取得は行わない |
| BIPM の推奨周波数、CDC（EID 誌）、各国の法令集・公文書館・政府発表、大学・新聞社の沿革記事、ドゥブロヴニクの検疫史料、Ancient Graffiti Project、USCCB、教父文献の公開訳（New Advent・BKV）、クロウリーの書誌・著作・解説（100th Monkey Press・Sacred Texts・Hermetic Library） | 原子時計、語源、年号、古代の数の表記の確認 | 資料ごと | **参照リンク**。事実を自分の言葉で要約し、後世の解釈や推定は本文に明記する。訳文・図版の転載や一括取得は行わない |
| Erich Friedman の数の一覧、Taneja の魔方陣、Zenodo 公開の Ogarko の研究報告 | 倍数の例・配置の照合、査読前の主張の確認 | 各権利者に帰属 | **参照リンク**。倍数と各組の和を独立に検算し、研究報告は著者・対象と査読状況を明記する。本文・図表の転載や一括取得は行わない |
| IAU の決議、NASA SVS、IAPWS の公開文書、NIST SP 811・CODATA 推奨値 | 公称値・物性値・対数単位・プランク単位の数値 | 資料ごと | **参照リンク**。定義値・計算検証値・測定の推奨値を区別し、換算と丸めは独立に計算する。図表の転載や一括取得は行わない |
| NIST Handbook 44・NBS 公刊資料、NIST のフィート換算表、英国法令、米国官報・連邦規則、欧州共同体指令、CGPM 決議 | ヤード・ポンド法などの定義と換算 | 資料ごと | **参照リンク**。換算は定義から計算し、規則上の表示値や概算を区別 |
| McKay のラテン方格のデータと論文、大学の組合せ論・数学教育の講義資料、MathPages、Heath の数学史、Forma の論文 | ラテン方格の個数、分割、カプレカ操作、√3の近似、黄金比の三角形の確認 | 各権利者に帰属 | **参照リンク**。小さい場合は独立に計算・列挙し、本文・図表は転載しない |
| NASA の惑星ファクトシートと日面通過カタログ、Bullinger『Number in Scripture』と Sefaria | 惑星の周期、『創世記』の語の数価 | 資料ごと | **参照リンク**。周期は換算を、数価は足し算を検算する。著者個人の解釈はそう明記し、原文・英訳の長文は転載しない |
| FAA、英国政府の速度表、ペンシルベニア州立大学の林業資料、King Arthur Baking、Simon & Schuster | 単位の使用例、作品名 | 資料ごと | **参照リンク**。事例を独自に要約し、本文・表・レシピは転載しない |
| Erich Friedman の Math Magic、Online Judge、正多角形の作図に関する論文 | 数列の定義・条件 | 各著作権者 | **参照リンク**。所属や代表式は独立に計算 |
| ゲームの手順数の公開表（Chess Programming Wiki、Aart Bik、Martin Fierz）、メトロポリタン美術館・V&A のタロットの解説 | 合法手順の数、標準的なタロットの枚数の確認 | 各権利者に帰属 | **参照リンク**。手順数は手生成を実装して独立に検算し、枚数は事実だけを自分の言葉で書く。本文・図版は転載しない |
| Gough の音響学の解説、ISO 16 の公開概要、Yamaha の記事、NASA の太陽の解説 | セントの定義、基準音の周波数、近い恒星までの距離の確認 | 各権利者に帰属 | **参照リンク**。換算は独立に計算し、慣習・概数・定義値を区別する。本文・図表は転載しない |
| ProofWiki | 定義・定理・個別数の例（**和訳**） | CC BY-SA 3.0（翻案は 4.0 で公開可） | 未採用（採用可）。個別数のページあり（例: Perfect Number/Examples/496）。数学的定義の出典として有力 |
| Cheiro『Cheiro’s Book of Numbers』 | 複合数10〜52の歴史的な解釈 | PD 原著 | **採用**。[1927年米国版の書誌・権利情報](https://catalog.hathitrust.org/api/volumes/full/htid/uiug.30112041800472.json)と[英国版第7刷](https://archive.org/details/in.ernet.dli.2015.70770)の第13章を照合。底本・頁・和訳の旨を記載し、番号の象徴と相互参照を短く要約する |
| Groupprops (subwiki) | 位数 n の群の個数・分類 | CC BY-SA 3.0 | 未採用（採用可）。「位数 n の群は◯種類」という各数字に対応する事実の出典に好適 |
| Metamath（set.mm） | 形式証明の参照 | CC0（peano.mm のみ GPL で不可） | 未採用（採用可）。帰属不要だが個別の数の性質はほぼ扱わない |
| MacTutor History of Mathematics | 数学史の事実確認 | CC BY-SA 4.0（本文のみ。/Extras/ と画像は対象外） | **参照リンク**。1729についてハーディの回想を確認。引用文の転載や一括取得は行わない |
| Encyclopedia of Mathematics | — | wiki 追記分のみ CC BY-SA 3.0。**Kluwer/Springer 由来の原記事は権利留保** | **リンクのみ**。記事単位の履歴精査なしに翻案しない |
| nLab | — | 正式ライセンスなし | **リンクのみ**（再配布・翻案の明示許諾がない） |
| arXiv | 定理の一次出典 | 論文ごと（CC BY / CC BY-SA / CC0 のみ利用可） | 条件付き。abs ページのライセンスバッジで判定。デフォルトの non-exclusive license は不可 |
| Wolfram MathWorld | — | 全権利留保（FAQ で複製・ミラー禁止を明記） | **不可**。和訳（翻案）も不可。事実の自前記述＋外部リンクのみ |
| Number Gossip | — | ライセンス表示を確認できず | **不可扱い**（全権利留保とみなす） |
| number-pedia.com | — | 全権利留保 | **不可**。[利用規約](https://number-pedia.com/terms-of-service/)第五条がスクレイピングと無断複製を禁止。数列名の目録として人手で参照するのは可 |
| Numbers Aplenty | — | ライセンス表示なし | **不可**（全権利留保扱い）。検算用の人手参照のみ |
| Prime Curios! | — | GPLv3 + 投稿者権利留保 | **不可**（CC BY-SA 4.0 と非互換） |
| コトバンク等の辞典サイト | — | 引用条件のみ | **不可**（商用利用禁止条項があり CC BY-SA と非互換） |

#### 和訳（翻案）収録時の出典表記テンプレート

- **OEIS %C 由来**: 「本項は The Online Encyclopedia of Integer Sequences (OEIS) の A00xxxx (https://oeis.org/A00xxxx) のコメントを日本語に翻訳・編集したものです（CC BY-SA 4.0、翻訳・要約による改変あり）。」
- **Wikimedia 系由来**: 「本項は 〈プロジェクト名〉『〈ページ名〉』（パーマリンク URL、YYYY-MM-DD 取得）を日本語に翻訳・編集したものです（CC BY-SA 4.0、改変あり）。」
- **PD 古典由来**: 「本項の一部は 〈著者〉 "〈書名〉" (〈年〉, パブリックドメイン) を底本として翻訳・再構成したものです。底本: 〈URL〉」（PG 由来は本文・書名に「Project Gutenberg」を含めず、出典欄のリンク言及に留める）

## 生成ワークフロー

### 基本生成

```powershell
python tools/generate_numbers.py
```

- VS Code: `Terminal: Run Task` から生成タスクを実行可（選択中インタープリタを使用）
- venv（任意）: Windows `py -3 -m venv .venv`、macOS/Linux `python3 -m venv .venv`

### Wikidata（CC0）連携（自動拡充）

Wikidata Query Service / Action API から以下を自動追記（ネットワーク不可時はスキップ可）:

- 数そのものの Wikidata 項目（説明の要約＋リンク）
- ISO 3166-1 numeric（3桁の国・地域コード）
- 国番号（国際電話・E.164。数字のみの国番号に限定）

オプション: `--no-wikidata`（無効化）/ `--refresh-wikidata`（キャッシュ更新）

### Wikipedia（日本語）連携

- 冒頭（概要）取得で `Wikipedia（要点）` を補強。オプション: `--no-wikipedia` / `--refresh-wikipedia`
- `--wikipedia-sections` で『性質』『その他』から短い引用を抽出。
  - キャッシュ更新: `--refresh-wikipedia-sections` / オフライン生成: `--offline`
  - キャッシュ: `tools/_cache/wikipedia_ja_properties_v1.json` ほか
  - 単独の記事がない数（1021 など。「1000」の記事の一覧節へのリダイレクト）は、冒頭文がないときに限り、一覧の1行を『性質（要約）』へ引用する。項目番号の区切り「N - 」と、『フラグの解説』にある分類・素因数分解の項は除き、残らなければ引用しない。キャッシュ: `tools/_cache/wikipedia_ja_number_list_v1.json`（`--only` でも収録範囲全体を保存。収録上限が広がったときや `--refresh-wikipedia-sections` 指定時に再取得する）
- 採用制御（ハードコード回避）:
  - 固有名詞のピン留め: `tools/wikipedia_ja_pins_v1.json`（本文内の部分一致）
  - 重要度閾値の上書き: `tools/wikipedia_ja_importance_overrides_v1.json`
  - 同ファイルの `issue_weights` は対象の数字・節・話題に一致した引用候補への加点。Issue 本文から設定する際は、同じ番号の作品名なども使って誤一致を確かめる。
    - 数字を限定した規則（加点30）に一致する文は、本文に数字を書いていなくても候補に残る。`numbers` を省いた規則は過去の Issue の傾向として全数字に効く加点（15）で、話題名のない文（4×4=16点）が既定の閾値30を超える一方、個別の加点よりは低い。
    - 引用キャッシュには選定済みの文しか残らないため、新しい規則で別の文を採るには該当番号を `--refresh-wikipedia-sections --only …` で取得し直す。取得し直すと原文照合済みの引用（`wikipedia_ja_verified_quotes_v1.json`）が外れることがあるので、差分を確認する。

### 追加・更新時の最低限手順

1. `tools/` や設定を更新したら、まずサンプル生成（`--only 6,57,496` など）で意図した変更を確認
2. 全数生成: `python tools/generate_numbers.py --wikipedia-sections`
   - ネットワークが使えない環境（Cowork のサンドボックス等）では `--offline` を付けてキャッシュのみで生成する。`--offline` 単体だと Wikipedia の『性質』『その他』が消えるので、**必ず `--wikipedia-sections` と併用**すること。
3. 内部リンク検査: `python tools/check_internal_links.py`（Missing links: 0 を確認）
4. ビューアー同期検査: `python tools/check_viewer_filters.py`（不整合 0 を確認）
5. Wikipedia の引用を変更したら、`python -m unittest discover -s tools -p "test_wikipedia_*.py"` で取得・整形の回帰例を検査する。生成済みの全引用は `node tools/check_wikipedia_katex.cjs <katex.min.jsのパス>` で検査できる。`index.html` と同じ版の KaTeX を使い、GitHub Pages へのデプロイ前にも両方を自動実行する。

### フラグを追加・改名したときの必須手順

数学フラグや『いわれ』カテゴリを増やすと、更新箇所が 3 ファイルに分かれる。**どれか 1 つでも漏れるとページとビューアーがずれる**ので、必ずまとめて更新すること。

| 追加するもの | 更新するファイル |
| --- | --- |
| 数列・数学フラグ | `tools/generate_numbers.py` の `_SEQUENCE_SPECS`（判定と定義文）＋ `tools/build_viewer_index.py` の `PROPERTY_FILTER_DEFS` と `FLAG_NAME_TO_KEY` |
| 科学の補足に使う検索フラグ | `tools/generate_numbers.py` の `SCIENCE_FILTER_LABELS` と `tools/science_notes_v1.json` の `category`。実数の数字列にも適用する場合は `tools/real_constants_v1.json` の `science_filter` に同じキーを設定する。ビューアーは同じ定義を読む |
| いわれカテゴリ | `tools/generate_numbers.py` の `LORE_CATEGORY_ORDER` / `LORE_CATEGORY_JA` ＋ `tools/build_viewer_index.py` の `LORE_FILTER_DEFS` |
| OEIS コメント和訳 | `tools/oeis_comments_ja_v1.json`（キーは `_SEQUENCE_SPECS` の数列名と一致させる） |

最後に `python tools/check_viewer_filters.py` を実行して、不整合 0 を確認する。

### 新しい数列を追加するときの検算

数列の所属は**必ず OEIS の公表値と突き合わせて検算**すること（実装の思い込みで誤りが入りやすい）。過去に見つかった実例:

- 半素数判定で演算子の優先順位（`A or B and C`）を誤り、陳素数から 2・7・23 が欠落
- NSW 素数で「奇数番項のみ」の条件を落とし、3・17・577 が誤って混入
- 六芒星数と中心つき十二角数が同一数列（ともに A003154）で、フラグが二重に立った

検算用データは `oeis.org` を叩かず、GitHub ミラー `oeis/oeisdata` を sparse clone して `%S`/`%T`/`%U`（値）と `%N`（定義）を参照する。

### 公開（リリース）

- 全数生成 → リンク検査成功 → main へ反映
- タグ（例: `vYYYY.MM.DD`）を作成し、GitHub Release に変更点（要約）を記載

## アンチパターン

- 既存の命名規則と異なる場所に新規ファイルを作る（例: `31.md` を `numbers/` 直下に置く）。
- 外部資料の文章をコピペして長文転載する（要約し、参照リンクを付ける）。
- `index.md` と実ファイルのリンクが不整合のまま放置される。
- 生成物（`numbers/` 配下）を手編集して生成スクリプトとの整合性を壊す。
- 本ファイル以外（`copilot-instructions.md` / `CLAUDE.md`）に指示本文を書いて SSOT を崩す。

## ライセンス（CC BY-SA 公開のための注意）

- `LICENSE` は CC BY-SA 4.0。公開可能な内容のみを含めてください。
- 外部資料は「短い引用＋出典」または「要約＋リンク」を基本にし、転載は避けてください。
- Wikipedia 本文を取り込む場合は、CC BY-SA の要件（表示・継承・変更表示など）を満たす形で、出典 URL を明確に付けてください。
