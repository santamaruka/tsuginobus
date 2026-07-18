# TsugiNoBus — 名古屋市バス「つぎのバス」PWA

## プロジェクト概要
名古屋市バスの最寄りバス停の次便・接近情報を即座に見るPWA。
Claude.ai（モバイル）で単一HTML版まで作成済み。本プロジェクトの目的は
**GTFS-JPオープンデータによる時刻表の自動生成・改正自動検知**の実装。

- 公開先: GitHub Pages（リポジトリ名 `tsuginobus`、ユーザーのGitHubアカウント）
- 現行構成: index.html（単一ファイル、vanilla JS）+ manifest.json + icon.png / icon-512.png
- 保存: localStorage（キー `tsuginobus:data`）。時刻表は現状ユーザーの手動コピペ登録

## 対象バス停（SEED登録済み、idは変更しないこと）
| id | バス停名 | 路線（方面） | 座標（概算・現地補正前提） |
|---|---|---|---|
| s-jiyugaoka | 地下鉄自由ケ丘 | 千種巡回（谷口 / 新池町・本山）、星丘11、池下11、猪・名（名大 / 猪高車庫） | 35.1796, 136.9784 |
| s-jiyugaoka3 | 自由ケ丘三丁目 | 基幹2（名古屋駅 / 猪高車庫） | 35.1832, 136.9758 |
| s-sakuradorihonmachi | 桜通本町 | 基幹2（猪高車庫・帰り / 名古屋駅） | 35.1717, 136.8975 |
| s-nagoyaeki | 名古屋駅 | 基幹2（猪高車庫・帰り） | 35.1706, 136.8843 |

## 📍 最終作業状態 (Last Session)
- **日時**: 2026-07-18
- **ブランチ**: master（origin: https://github.com/santamaruka/tsuginobus ）
- **最終コミット**: 538ecc3 - docs: TODO更新と将来方針を記録
- **作業状態**: 完了。https://santamaruka.github.io/tsuginobus/ で公開中・iPhone確認済み
- **概要**: GitHub公開（リポジトリ作成→プッシュ→Pages）と、実機フィードバックによる表示調整3件

## 📝 作業ログ・判断メモ (Session Log)

### 2026-07-18（公開・表示調整）
- **GitHub公開完了**: リポジトリはユーザーがWeb UIで作成（gh auth login はdevice flowの
  時間切れで3回失敗し断念。ただし資格情報マネージャーに git 用 GitHub 資格情報が
  あったため push は問題なく通る。gh ポータブル版は claude-tools\gh に配置済み・未認証のまま）
- **表示調整（iPhone実機フィードバック）**: ①路線名と方面を2行分離（led-labelの1行省略で
  方面が切れていた） ②路線・方面ブロックに画面幅50%保証＋次便・次々便を縦2段表示
  ③発車時刻を全段14pxに統一（段ごとにサイズを変えたら「見にくい」とのこと。
  **時刻系の文字はサイズ統一が好み**）
- **接近情報の結論をユーザーに説明済み**: GTFSリアルタイム未提供のため公式リンク方式継続
- 公開範囲（Public リポジトリで生活圏が推測可能な点）はユーザー了承済み → 将来方針参照

## 📝 作業ログ (2026-07-17)
- **データセット確定**: BODIK CKAN `data.bodik.jp` の
  `231002_7109030000_bus-gtfs-jp`（【名古屋市】市バスGTFS-JPデータ, CC BY 4.0）。
  ※ data.city.nagoya.jp というドメインは存在しない。**GTFSリアルタイムは提供なし**（静的のみ）
- **stop_id対応**（2026-03-28改正feedで確認）: 地下鉄自由ケ丘=32007903(のりば2)/32007904(のりば1)、
  自由ケ丘三丁目=22330101(のりば5・名駅方面)/22330500(のりば4・猪高方面)、
  桜通本町=21050301(のりば1・猪高方面)/21050701(のりば2・名駅方面)、名古屋駅=41200004(のりば10)
- **千種巡回の向き**: dir=0 左まわり（のりば1発）=谷口方面 / dir=1 右まわり（のりば2発）=新池町・本山方面
  （トリップ停車順で確定。右まわりは自由ケ丘二丁目→新池町→本山と進む）
- **service_id**: `平日`/`土曜`/`日休` の日本語IDそのまま。対象5路線に特殊ダイヤserviceは無し
- **更新検知の設計変更**: 事前の日時比較はせず毎回生成し、`generated` 以外が同一なら
  timetable.json を書き換えない方式（新改正リソースが先行公開されるケースは feed 期間で
  今日を含むものを採用するフォールバックで対応）。Actions は git diff の有無でコミット判定
- **manual優先の解釈**: 「フラグ未設定＝manual」を厳密に適用すると新規ユーザーに時刻が
  一切入らないため、「フラグ未設定かつ時刻が全て空」の路線のみ gtfs 適用可とした。
  手動編集（解析して保存ボタン）時に `source:"manual"` を付与
- **検証**: node vm でスクリプト構文＋マージロジック5ケース合格。抽出時刻の
  自由ケ丘三丁目→名駅方面 平日始発 6:19/6:32/6:43 は既存プレースホルダーの実例と一致。
  公式サイトはJSレンダリングのため自動照合不可（実機で抜き取り照合すること）
- ローカル検証時に Chrome 拡張（claude-in-chrome）が未接続でブラウザ実機確認は未実施

## 🔜 次回TODO (Next Actions)
1. [x] GitHubに `tsuginobus` リポジトリ作成→プッシュ→Pages有効化（2026-07-18完了。
   https://santamaruka.github.io/tsuginobus/ で公開中。gh はポータブル版を
   C:\Users\santa\claude-tools\gh\bin\gh.exe に配置したが未認証。push は
   資格情報マネージャーの git 資格情報で通る）
2. [x] iPhone実機で表示確認（2026-07-18 ユーザー確認済み。表示調整3件を反映:
   方面の2行表示・時刻の縦2段・時刻14px統一）
3. [ ] 公式サイトの時刻表と数か所抜き取り照合（平日/土曜/日祝、特に千種巡回の左右まわり）
4. [ ] Actions の workflow_dispatch を一度手動実行して動作確認

## 🧭 将来方針
- **iOSネイティブアプリ化**を構想中（Mac調達後）。その際に以下を再検討する:
  - リポジトリの公開範囲（現在Public。SEEDの4バス停座標から生活圏が推測できる点は
    ユーザー了承済み・iOSアプリ化のタイミングで対応でよいとの判断 2026-07-18）
  - 接近情報はオープンデータ未提供（GTFSリアルタイム無し）のため公式リンク方式継続

## タスク（優先順）
1. **データセット特定**: 名古屋市オープンデータカタログ（CKAN）で名古屋市交通局の
   市バスGTFS-JPデータセットを特定。CKAN API（package_show等）で
   metadata_modified / リソース last_modified が取れるか確認。
   GTFSリアルタイム（動的データ）の有無もここで確定させる。
   - 参考: 交通局は令和6年11月25日以降、自サイトでの公開を終了しカタログサイトに集約
   - ✅ 2026-07-17 完了（上記ログ参照）
2. **抽出スクリプト** `update_timetable.py`:
   - GTFS-JP zipをダウンロード → stops.txt から上記4バス停の stop_id 群を解決
     （同名で複数のりばがある点に注意。のりば別に stop_id が分かれる）
   - stop_times.txt + trips.txt + routes.txt + calendar.txt / calendar_dates.txt から
     系統・方面別に 平日 / 土曜 / 日祝 の発車時刻（分単位、24時超は 25:10 → 1510 のように
     分に変換した整数）を抽出
   - `timetable.json` を生成（スキーマは下記）。既存SEEDの stop id / route 構成に
     マッピングする対応表をスクリプト内に定義
   - ✅ 2026-07-17 完了（`update_timetable.py`。1390便抽出、便数の妥当性確認済み）
3. **GitHub Actions** `.github/workflows/update.yml`:
   - cron 週1回（例: 月曜 06:00 JST）+ workflow_dispatch
   - CKANの更新日時を `last_update.txt` と比較し、更新時のみ再生成して自動コミット
   - ✅ 2026-07-17 完了（内容差分ベースの更新判定に設計変更。上記ログ参照）
4. **index.html 改修**:
   - 起動時に同一オリジンの `timetable.json` を fetch し自動反映
   - **ユーザーが手動編集した時刻は上書きしない**（route単位で source: "manual" | "gtfs"
     フラグを持たせ、manual優先。フラグ未設定の既存データはmanual扱い）
   - ダイヤ基準日（timetable.jsonの生成日・GTFSのfeed_version）をヘッダー付近に表示
   - timetable.json が無い / 取得失敗時は現行どおり動作（後方互換）
   - ✅ 2026-07-17 完了（feedinfo表示・fetch/マージ・manualフラグ・出典表記更新）

## timetable.json スキーマ（案）
```json
{
  "generated": "2026-07-20T06:00:00+09:00",
  "feed_version": "…",
  "stops": [
    { "id": "s-jiyugaoka",
      "routes": [
        { "id": "r1", "label": "千種巡回（谷口方面）",
          "times": { "wd": [389, 402], "sa": [], "su": [] } }
      ] }
  ]
}
```

## 技術メモ（Claude.ai側での調査結果）
- 公式時刻表・接近情報ページ（www.kotsu.city.nagoya.jp / ngoweb.jcld.jp）はJS描画で、
  HTML取得では時刻データが得られない。スクレイピング不可・規約上も転載禁止
- 接近情報のアプリ内埋め込みは見送り（CORS + 内部API非公開 + 規約）。
  公式ページへのリンク方式を維持: 
  `https://www.kotsu.city.nagoya.jp/rp/bus/stand_access.html?name=<バス停名URLエンコード>`
  余裕があれば系統・方面まで指定した深いリンクにできないか調査
- アプリの祝日判定は2026-2027年をハードコード（HOLIDAYS Set）。将来分の追記も可
- localStorageのデータ構造は index.html 冒頭の SEED を参照。
  起動時にSEEDとid突合して新規バス停をマージするロジックあり（既存登録を保持）

## 検証方法
- `python update_timetable.py` 実行 → timetable.json の便数を公式サイトの時刻表と
  数か所抜き取り照合（平日/土曜/日祝それぞれ）
- index.html はローカルで `python -m http.server` を立てて確認
  （file:// では fetch が動かないため）
- 完了後: リポジトリへプッシュ → GitHub Pages反映 → iPhone実機で確認

## 制約・方針
- 依存を増やさない（アプリはビルド無しの単一HTML維持）
- 出典表記「名古屋市交通局」を設定画面に維持。オープンデータのライセンス表記が
  カタログ側で指定されていれば従う
- コミットは自動更新分を含めメッセージ規約: `data: timetable update (feed <version>)`
