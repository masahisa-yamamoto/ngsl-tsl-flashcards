# NGSL 1.2 + TSL 1.2 全4,059語 網羅フラッシュカード（Anki用・全840文）

`NGSL_1.2_stats.csv`（2,809語）と `TSL_1.2_stats.csv`（1,250語）の**合計4,059語のみ**（＋英語文法上の標準的な屈折形・短縮形）を使用して作成した、DUO 3.0方式の**全840文・100%網羅**フラッシュカードセットです。全12チャプターのネイティブ自然さ監査＆全面ブラッシュアップを実施し、自然な英文・自然な日本語訳・構文解説・ネイティブ音声・難易度順ソートをすべて統合しています。

## 実績サマリー

- **総カード数**: **840文**（すべて1文圧縮・**難易度スコア昇順 `#001 → #840` に配列済み**）
- **収録語彙カバレッジ**: **4,059 / 4,059語（100.00%）**
  - NGSL 1.2: `2,809 / 2,809`（100.00%）
  - TSL 1.2: `1,250 / 1,250`（100.00%）
- **リスト外語彙（OOV）**: **0語**（数字・曜日・月名・固有名詞・未収録派生語も一切不使用）
- **構文・文法解説**: **840 / 840文（100%）** — 裏面の Target Vocabulary の下に「骨組み1行＋文法ポイント2〜3点」を表示
- **難易度構成（5レベル×ぴったり168文ずつ）**:
  - `Lv.1 基礎 (001-168)`：スコア `10.0 – 32.7`
  - `Lv.2 初中級 (169-336)`：スコア `32.8 – 40.0`
  - `Lv.3 中級 (337-504)`：スコア `40.1 – 47.3`
  - `Lv.4 中上級 (505-672)`：スコア `47.5 – 55.7`
  - `Lv.5 上級 (673-840)`：スコア `55.8 – 95.0`
- **文体バリエーション**: `everyday` / `workplace` / `wit` / `reflection` / `news_story` / `dialogue` / `drama` の7スタイルを12テーマに均等収録（チャプターはタグ `chapter::...` で絞り込み可能）

## 出力ファイル（`output/`）

| ファイル | 用途 | 構成 |
| --- | --- | --- |
| `output/ngsl_tsl_4059_with_audio.apkg`（※ローカル生成・Git管理外） | **★音声付き・難易度順・構文解説付きAnkiパッケージ（最推奨）** | 全840カード（`cards.due = 1..840` で簡単な順）＋全840個のMP3音声＋Target Vocabulary下に「骨組み＆構文・文法ポイント」表示＋Lv.1〜Lv.5の5サブデッキ |
| `output/anki_basic_3col_audio.tsv` | 音声タグ付きTSV（簡単な順・構文解説付き） | 表（順位・難易度・英文＋`[sound:...]`） / 裏（日本語訳＋ターゲット語＋構文解説） / タグ |
| `output/anki_basic_3col.tsv` | テキストのみAnki標準インポート用（簡単な順・構文解説付き） | 表（順位・難易度・英文） / 裏（日本語訳＋ターゲット語＋構文解説） / タグ |
| `output/anki_structured_6col.tsv` | Ankiカスタムノートタイプ用（簡単な順） | ID / English / Japanese / Targets+Grammar / Meta（順位・難易度含む） / Tags |
| `output/ngsl_tsl_flashcards.csv` | Excel・Google Sheets・他アプリ用（簡単な順・UTF-8 with BOM） | Rank, Level, DifficultyScore, ID, Chapter, Style, English, Japanese, Targets, Structure, GrammarPoints, Tags |
| `output/media/ngsl_tsl_001.mp3`〜`840.mp3`（※ローカル生成・Git管理外） | 生成済みネイティブ英語音声（840ファイル・難易度順連番） | 米・英の男女8話者（Microsoft Neural Voice）ローテーション |
| `output/coverage_report.json` | 語彙逆引き＆難易度分布インデックス | レベル別スコア帯＋全4,059語の登場カードID一覧 |

> ※音声ファイル（`output/media/`、`output/media_cache/`）と `.apkg` パッケージは容量と再配布規約のため Git リポジトリには含めていません。下記の手順でローカル生成してください。

## Ankiへのインポート手順（音声付き `.apkg`：一番かんたん）

1. **`output/ngsl_tsl_4059_with_audio.apkg`** をダブルクリックするか、Ankiの **「ファイル」→「読み込む（Import）」** から選択します。
   - ※以前作成した旧版（`NGSL+TSL 652`）をインポート済みの場合は、重複や古い音声が残るのを防ぐため、先に旧デッキを削除して「ツール → メディアをチェック」で未使用メディアを整理してから読み込んでください。
2. 親デッキ **`NGSL+TSL 4059`** の配下に **`Lv.1 基礎 (001-168)` 〜 `Lv.5 上級 (673-840)`** の5サブデッキと、全840個のMP3音声ファイルが自動で取り込まれます。
3. 問題（表面）を開くと **`#001` から簡単な順に** 表示され、ネイティブ音声が**自動再生**されます。聞き直したいときは再生ボタンまたは `R` キーを押してください。
4. もし自動再生されない場合は、デッキ横の歯車アイコン → **「オプション」→「音声（Audio）」→「音声を自動的に再生しない」をオフ** にしてください。

## スクリプトの使い方（セットアップ・再検証・音声生成・ビルド）

```powershell
# 依存パッケージのインストール（Python 3.10+ 推奨）
pip install -r requirements.txt

# 全チャプターの厳密語彙・100%カバレッジ・1文チェック
python scripts/validator.py --strict-warnings

# 全840文の構文解説チェック
python scripts/check_grammar.py

# 難易度スコア再算出＆確認
python scripts/score_difficulty.py

# ネイティブ英語MP3生成（英文ハッシュキャッシュで未変更文は自動再利用・要ネット接続）
python scripts/generate_audio.py --concurrency 8

# Anki TSV / CSV / カバレッジレポート生成
python scripts/build_anki.py

# 音声付き・構文解説付き .apkg パッケージ＆音声付きTSVのビルド
python scripts/build_apkg.py
```

## ライセンス・出典

本リポジトリはコンテンツの種類ごとに以下のライセンスを適用します（詳細は [LICENSE](LICENSE) を参照）。

- **データセット・出力テキスト（`data/`, `output/`）**: [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
  - 以下の語彙リストを元データとして使用・構成しています：
    - Browne, C., Culligan, B., & Phillips, J. (2013). *The New General Service List (NGSL 1.2)*. https://www.newgeneralservicelist.com/ (CC BY-SA 4.0)
    - Browne, C., & Culligan, B. (2016). *The TOEIC Service List (TSL 1.2)*. https://www.newgeneralservicelist.com/ (CC BY-SA 4.0)
- **スクリプト（`scripts/`）**: MIT License
- **音声データ（MP3 / `.apkg`）**: `edge-tts` で各自がローカル生成する前提のため、本リポジトリには含まれていません。
