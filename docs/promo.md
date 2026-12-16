# 紹介動画と記事の素材

noteの記事用のGIF・写真・表の撮り方。動画そのものの作り方は `video-notes.md`。

（`CLAUDE.md` から分けたもの。2026-09-20。中身は当時のまま）

- **記事用のGIF・写真**（2026-09-16）。`node promo/gif_windows.mjs <出力> [場面|all]` がコマを撮り、
  `scripts/make_gifs.py <出力>` がGIFにする（色200、縦長は幅を落とす）。写真は `promo/shots.mjs`、
  表の画像は `promo/shoot_tables.mjs`、noteに貼るHTMLは `scripts/build_note_paste.py`
  - **カーソルは `promo/cursor.js` を `addInitScript` で入れて自前で描く**。システムのカーソルは
    スクリーンショットに写らない（OSが重ねているだけで、ページの絵ではない）。矢印＋押した合図の輪、
    指の画面では丸。**HTML5のドラッグ中はmousemoveが来ない**ので `dragover` からも位置を拾う
  - 撮影に使う `window.__setGridUI` は画面も描き直す版（`__setGrid` は割り付けを測るだけで描かない）
  - **記事をまるごと今の仕様に合わせ直す手順**（2026-09-16の夜にやった順）:
    1. `gh workflow run render-check.yml` で点検を回し、`gh run view <id> --log` をscratchpadに落とす
    2. `scripts/note_charts.py <ログ…>` … ログの要約から `outputs/note/series.json` に足して3枚のグラフを描く
       （matplotlibはvenvに入れてあるが `requirements.txt` には入れない。本番には要らない）。
       共有数の日付はUTCの日（09:00 JSTで切り替わる）
    3. `node promo/gif_windows.mjs outputs/note/frames all` → `scripts/make_gifs.py outputs/note/frames`（15本、数分）
    4. `node promo/shots.mjs outputs/note listed`（画面の写真。findは8001の別サーバーが要る）
    5. `outputs/note/note-article.md` と `trackmento-story.html` を直す（両方に同じ文がある）
    6. `node promo/shoot_tables.mjs outputs/note/trackmento-story.html outputs/note`（表の画像。storyの表から撮る）
    7. `scripts/build_note_paste.py`（noteに貼るHTMLと、アーティファクト版 `note-paste-artifact.html`）
    8. アーティファクトを2つ更新（story: LqMEwkwDwu6jFkk5N3N3ih、貼り付け用: AVDUx4d3UEsUMdUqEJRXSs）

- **Xに載せる1機能1本の短い動画**（2026-09-25）。機能が増えて1本の紹介動画に収まらなくなったので、
  細かい機能ごとに数秒の動画を作って小分けに投稿する（利用者の方針。16:9・文字は入れない・MP4、要ればGIF）。
  **画面は本物を撮り、演出（カメラ・カーソル・押した合図・繰り返しのつなぎ）はRemotionで足す**（同日、利用者と決めた中間案。
  画面ごとRemotionで作り直す案は、サイトの3つ目の実装になってすぐずれるのでやめた）
  1. `node promo/x_clips.mjs [id,id,…|all]` … 台本 `promo/x_catalog.mjs` の場面を撮る（道具は `promo/clip_kit.mjs`）。
     本編の `capture.mjs` と同じく**ページの時計を止めて30コマ/秒**で画面ぜんぶ（1280x720、倍率2）を撮り、
     `promo/public/xclips/<id>/take.mp4` と `events.json`（カメラの行き先・カーソル・押した印）を書く。手元のサーバー（`PUBLIC_MODE=1`、8000）が要る
  2. `cd promo && node render_x.mjs [id,…|all] [--gif]` … Remotionの `XClip`（`src/XClip.tsx`）で `promo/out/x/<id>.mp4`。1本20秒ほど
  - カメラは `k.look([セレクタ…])` の四角に寄る（16:9に広げ、2倍まで）。カーソルと輪はRemotionが描く（ページには描かない）
  - 終わりの0.5秒で最初の絵を溶かし込む（Xの繰り返し再生のつなぎ目を消す）
  - **押したキーは画面の下にキーの絵で出す**（`k.key`。キーボードの操作は画面に跡が残らず、ひとりでに動いたように見える。利用者の指摘）
  - **曲はすべて架空**（ジャケットも題もアーティスト名も。2026-09-25、利用者の指定「動画に実在のジャケットを映さない」）。
    `promo/fake_covers.py` が図形と色だけで正方形24枚・16:9を12枚描き、手元の `uploads/fa4e….jpg`（gitの外）に置いて、
    一覧を `promo/public/fake-tracks.json` / `fake-tracks-wide.json` に書く。`x_clips.mjs` は一覧が無ければ先にこれを回す。
    **本番のR2には上げない**（手元のサーバーはR2に無いアップロード画像を手元の `uploads/` から読む）。色で並べ替えが映えるよう色相を散らし、白黒も3枚
  - 画面の欄の見本の文（検索欄の「例: 感電」「e.g. Never Gonna Give You Up」など）はサイトそのものの文なので、そのまま映る
  - **押したあとにボタンがずれたら矢印もついて行く**（`press`）。色で並べ替えは押すと上の3行の説明が1行に替わり、ボタンが上がる
  - **1280幅では3×3のマスが「小さい扱い」**（96px未満）で × と曲名の帯が出ない。× を押す場面は2×2にする
  - **Playwrightの `mouse.wheel` はCtrlを押していてもctrlKeyが付かない**。拡大の場面は `ctrlWheel`（ページの中でWheelEventを送る）
  - Remotion同梱のffmpegにはfps・selectなどのフィルタが無い。GIFはRemotionの `--codec=gif`（`remotion.config.ts` はGIFのときCRFを渡さない）
  - **窓は `k.arrange({ セレクタ: { x, y, w, h?, only? } })` で好きな位置に並べる**（2026-09-25）。書いた窓だけを画面に固定して置き、ほかは隠す。
    `only` はその窓の中身のうち残すもの（背景色の欄だけ、など）。台本に書いたほかの窓は `only` でも消さない（「できあがり」はグリッドの窓の中にある）。
    背景色の場面は `ARRANGE_BG`（左にグリッド、真ん中に背景色の欄、右に「できあがり」）。サイトの「窓を動かす」とは別（撮影のときだけ）
  - **`bg-image` の見本の画像は `promo/public/x-bg-logo.png`**（gitの外。2026-09-25、利用者の指定「もう少しイラスト調に。Tobokegaoのロゴを」）。
    ロゴの画像（正方形。上がトボケガオの文字、下が顔）から文字の部分だけを切り出し、幅360pxにして16:9の白地に互い違いに敷き詰めたもの。
    真ん中に1つ大きく置くと、ほとんどがマスの裏に隠れて見えなかった。元の画像は利用者が貼ったもの（Eドライブのgainenフォルダにある。このPCからは見えないことがある）
  - `promo/public/x-bg-sample.jpg`（メッシュグラデーション）は今は使っていない。グラデーション背景の機能を作るときの見本として残す。
    グラデーションは利用者が挙げた作例（After Effectsの作例4件）から3つの決まりで作る: ① **色はOKLabで混ぜ、鮮やかさを別に平均して保つ**
    （sRGBのまま混ぜると境目が濁る） ② **色相の近い色で組み、離れた色を隣に置くなら中間色を挟む**（オレンジと青を隣に置いたら境目に筋が出た）
    ③ **座標をフラクタルノイズ（粗い〜細かい4段）でゆらす**（タービュレントディスプレイスと同じ考え。直線的な移り変わりが水彩や雲のようなむらになる）。
    仕上げに細かい粒を足してJPEGの縞を消す。穏やかな画像なので濃さが5割になり、見本でも見える
  - **撮影で上げた画像は本番のR2に残る**（手元のサーバーも .envのR2を使う）。`x_clips.mjs` が `/upload` の返事を `public/xclips/<id>/uploads.json` に記録するので、
    撮ったら `PYTHONUTF8=1 .venv/Scripts/python scripts/clean_x_uploads.py` で消す（記録した分だけ。利用者の画像には触れない）
  - 2026-09-25の撮り直しで11本（前の8本＋ `undo-buttons` / `bg-modes` / `bg-image`）
  - **2026-09-26に11本とも今の画面で撮り直した**（出力オプションのグループボックス・三角・呼び名が変わったため）。台本の直し: 「マス枠」「サムネ余白」は既定で畳んだ「枠とサムネ」の三角の中なので撮る前に開く（`openCellsMore`）、`bg-image` は「画像」を選ぶとまず既定の模様が敷かれ選ぶ窓は開かないので、続けて「画像を選ぶ…」を押す、**`k.arrange` の `only` は `.pane-body` の直の子にしか効かない**ので、出力オプションはグループボックス（`.gbox:has(…)`）を指し、中のほかの欄は `ARRANGE_BG_CSS` で隠す
- **縦9:16版（Instagramのリール・TikTok向け）**（2026-09-27、利用者の方針転換。X用の小分けの動画はInstagramとTikTokに投稿する）。
  **2026-10-18に投稿は取りやめた**（利用者の判断）。素材は `promo/out/post/` に残してあり、以下はまた作るときの記録
  録画はそのまま使い、`cd promo && node render_x.mjs [id,…|all] --tall` でRemotionの `XClipTall`（1080x1920）から `promo/out/tall/<id>.mp4`
  - 上にTRACKMENTOの字と6色の帯、その下に**見出し**（`/howto` の問いをそのまま使う。`promo/x_titles.py` が `xclips-titles.json`（promoのpublicの中。gitの外）に書く。
    `/howto` に無い6本だけ `x_titles.py` の `EXTRA` に手で書く）。見出しは `word-break: auto-phrase` で文節ごとに折る
  - **PCの録画は16:9のまま縦に置くと字が読めない**（1280幅を920pxに縮めると本文が10pxほど）。窓の中身を正方形にして寄り、
    横長の四角は幅の75%（`KEEP`）まで削って、削った分は**カーソルを追って左右に動かす**（`fitFollow`。前後0.5秒の平均で少し先を見る）。
    寄るのは録画の倍率2でぼやけない所まで（箱の幅 ÷ dpr）
  - スマホの録画は枠ごと大きく置く（2台の `sp-slider` は並べる）
  - 下の2割と右端はアプリの字幕・ボタンが重なるので、大事なものを置かない。音は入れない（投稿するときにアプリで曲を付けられる）
  - **Instagram・TikTokには全部スマホの画面で撮り直したものを出す**（同日、利用者の判断「スマホで使う人に絞る」）。台本は
    `x_catalog_sp.mjs`・`x_catalog_sp_a.mjs`・`_flow`・`_result`・`_ops`、idは元のid＋`-sp`（PC版の素材は /howtoの動画なので上書きしない）。
    縦ではスマホの枠ごと画面全体を映す（利用者が「幅いっぱいに寄せる」案と比べて選んだ）ので、台本ではk.lookを使わず `k.wide(0)` だけ。
    PCだけの操作の6本（o-drag・o-window・o-keys・undo-keys・alt-arrows・p-logo）はスマホ版を作らない
  - **投稿用のフォルダ** `promo/out/post/NN-<id>.mp4` は `cd promo && python post_folder.py` で作る。投稿順は `promo/post_order.json`（投稿の本文のボードQY4XmAcDVcQc9ecursepF2のdb `order/main` と同じ並び。片方を直したらもう片方も）で、番号を付けて
    `out/tall/<id>-sp.mp4`（無ければ `<id>.mp4`）を写したもの。撮り直したら写し直す
- **サイトの「使い方の動画」（`/howto`）に同じ動画を載せる**（2026-09-26、利用者の依頼。名前は利用者と決めた。案内のリンクも同じ名前。編集画面の下のリンクには、はじめsp-viewの撮り直しを避けて足さなかったが、2026-09-27に利用者の判断で足し、sp-viewを撮り直した）。問いと答え（日英）は `backend/howto.py` の
  `SECTIONS`（答えは台本の `what` を使い方のページの口調に直したもの）。66本。p-os9・p-logo・p-counts（見た目の紹介）とlang・zoom-wheel（ほかの問いと重なる）は載せない
  - **GIFにしない**。同じ動画でGIFはMP4の約4倍（`color-sort`: 9.8MB対2.3MB）
  - **題（`<details>` のsummary）を押したときだけ読む**。`<video preload="none">` で、開くとページの数行のJSが `play()`（mutedなのでスマホでも流れる）。
    閉じたままの問いは1バイトも読まない（手元で確かめた）。CSPに `media-src 'self' <R2>` を足した
  - 動画はR2の `howto/<id>.<ハッシュ>.mp4` から配る（Renderの転送量を使わない）。**撮り直したら `render_x.mjs` のあと
    `PYTHONUTF8=1 .venv/Scripts/python scripts/upload_howto_r2.py` を回し、書き換わった `backend/howto_videos.json` をコミット**する。
    表に無いidの問いはページに出ない。`howto/` は `r2_prune.py` の `KEEP_PREFIXES`。古いキーは `--prune` で消す
  - 新しく撮った動画を載せるときは `SECTIONS` に1問足してから上げる
  - **ページを知らせる動画 `howto-intro`**（2026-09-27、利用者の依頼。`promo/x_catalog_intro.mjs`）。/howtoの頭から「スマホで使う」まで送り、「YouTubeのアプリから直接送れますか？」を押して、答えと動画に寄る。**ページの `<video>` はコマ送りで撮る**（`k.setOnFrame` で毎コマ止めて1/30秒ずつ `currentTime` を進め、`seeked` を待ってから撮る。止めた時計のままだと動画だけ実時間で流れ、コマ撮りでは早回しになる）。操作の帯（controls）は撮るあいだだけ外す。動画はR2のもの（手元のサーバーでも `howto_videos.json` のR2のURLを読む）。`howto.ids()` に無いので /howtoには上がらない
  - 撮影の途中でブラウザが落ちる（`Target crashed`）と、あとの場面が全部失敗する。落ちた場面から名指しで撮り直せばよい
  - **グリッドに寄る場面も窓を並べ直す**（2026-09-26、利用者の指摘）。そのままだと16:9に広げた端にほかの窓が半分映って字が切れ、`stash` は横 × 縦の欄とグリッドが離れていてカメラが引きすぎた。`ARRANGE_GRID`（グリッドの窓だけ真ん中）と `ARRANGE_STASH`（グリッドと横 × 縦の欄だけ）で置き、**カメラの範囲に窓のタイトルバー（`GT` / `OT`）も入れる**（入れないと上で切れる）
  - **2026-09-26から台本を段ごとのファイルに分けた**。1段目「はじめて使う流れ」は `promo/x_catalog_flow.mjs`（`x_clips.mjs` が `x_catalog.mjs` と合わせて読む）。
    段取り（137件を71本にまとめたもの）は題材の台帳の「撮影の段取り」。方針は初めて見る人向け・スマホは16:9の中（メモリ `x-clips-direction`）
  - **検索・URL・プレイリストの応答は `k.mock` で架空の曲に差し替える**（実在のジャケットを映さない。本物の相手にも問い合わせない）。
    iTunesはブラウザから直接引くのでiTunesの返事の形に直して返す。**絵のURLは `/uploads/…` の相対のまま**渡す（絶対URLだと画面が `/image-proxy` に回し、手元の宛先なのでサーバーが断る）
  - 空のグリッドから始めるときは `seed(0)` を使わない（空の配列は「見本で埋める」扱い）。`x_catalog_flow.mjs` の `empty` で空きマスをnullで渡す
  - **共有を押す場面は手元のサーバーを `SHARE_BUDGET_GB=120` で起動する**（本番と同じ。既定の9.5だとR2がもう29GBあるので507で断られる）。
    共有URLの欄に `127.0.0.1:8000` が映らないよう、`f-share` は返事のURLだけ `https://trackmento.com` に替え、共有ページは手元のサーバーで開く
  - **撮影が途中で失敗しても `uploads.json` は書く**（9/26に共有が記録されないままR2に残り、直近30分の一覧から架空の曲名で見分けて消した）。手元の架空の絵（`/uploads/fa4e…`）は記録しない
  - **`f-find`（みんなのグリッド）は本番に何も置かずに撮る**: 共有の返事・探すページ・× で外す返事をすべて差し替える。探すページは `promo/fake_find.py` が架空の題で `share.find_html` を組む（本番の探すページには利用者の本物の題が並ぶため使わない）。架空の共有のIDは `fa4e…` で、`uploads.json` には記録しない
  - **3段目「並べる操作」は `promo/x_catalog_ops.mjs`**（2026-09-26、22本）。検索の返事・共有ページ（`promo/fake_share_page.py` がサイトと同じ `share.page_html` で組む）・
    保存と開くの窓（撮影のときだけページに描く擬似の窓 `fakeDialog`。ヘッドレスでは本物の窓が出ない）はすべて差し替え。道具に `k.drag`・`k.lookPart` を足した。
    **並べ直した窓（`k.arrange`）でもポップアップメニュー（`#popmenu`）が映るようにした**（隠れていると項目を押せなかった）
  - **4段目「スマホの画面」は `promo/x_catalog_phone.mjs`**（2026-09-26、7本）。台本に `phone: true` を付けると390×844・指の画面で撮り（`x_clips.mjs` の `PHONE`）、
    `XClip` が録画の縦長を見て16:9の真ん中にスマホの枠を描き、その中に映す（利用者の決定。縦9:16は作らない）。指は矢印ではなく半透明の丸（`Finger`）。
    押すのは `k.tap` / `k.tapAt`（touchscreen）、送るのは `k.swipe`。スマホでは出力オプションの窓が畳まれて始まる。`#inapp` の案内は読み込み直さないと出ない（`?x=…#inapp` で開く）
  - **スマホ2台を並べる**（`k.setTwin(page2, sync)`、`sp-slider`）。2台目も同じ時計で進め、コマごとに `sync()` で1台目の状態を写して撮る → `take2.mp4`。`XClip` が右に並べる（指の印は1台目だけ）
  - **スマホの「PC版の表示」はページを読み直す**（`k.waitReload`）。撮影用のブラウザは幅1024の画面を縮めないので、CDPの `Emulation.setPageScaleFactor`（390/1024）で実機と同じく縮める。
    座標は `visualViewport.scale` を掛けて画面の座標にする（`rectOf`）
  - **`sp-share-target` は本物のYouTubeのページ**（AjH6MO9XOjM。2026-09-27に利用者自身の動画へ替えた。前は他人の動画CQ-DZfQhXcc。はじめの指定は利用者。はじめはニコニコ動画だったが、ニコニコの「共有」は独自の窓で送れなかった）をAndroidのChromeの名乗り（台本の `ctx.userAgent`）で開く。スマホのYouTubeの「共有」は `navigator.share` を呼ぶので、`addInitScript` でそれを撮影用のAndroidの共有シートに差し替える。**YouTubeはTrustedTypesでinnerHTMLを使わせない**ので部品ごとに組み立て、TRACKMENTOの絵はdata: で埋め込む（よそのページの安全設定で手元のサーバーの画像は読めない）。取り込みは本物
  - **2段目「できあがりと見た目の切り替え」は `promo/x_catalog_result.mjs`**（2026-09-26、15本）。設定を替えたら「更新」を押し、できあがりの見本が変わるところを見せる
    （見本は自動では作り直さないため）。窓は左に出力オプションの欄（`keepField` でその欄だけ残す）、右にできあがり（`arrangeOut`）。
    **`keepField` は `k.arrange` より先に呼ぶ**（`only` の指定が目印を見る。逆だと欄ごと隠れた）。見本は `OUT_FIT` で高さ540pxまでに収める（縦長9:16で窓がはみ出した）
  - `color-sort` は白黒の架空のジャケット（明るさを段階的に）で撮る（カラフルな絵だと色相の順が伝わりにくい、と利用者。白黒は明るい順にそろう）。
    `bg-image` は「できあがりを見る」を押して見本の窓に寄る（グリッドの見本はマスの隙間にしか画像が見えない）
  - 題材の台帳（2026-09-25夜に今の画面で数え直した142件。型・映え・撮り直しの判定付き、撮る／保留／外すは台帳のdbに保存）:
    https://claude.ai/artifact/GZ3kefBb8ouyGpV5fc2MRo。元は `~/Tools/board-style/pages/x-clips-ledger.html`（データは流し込み。セッションのscratchpadのinventory.jsonが元なので、直すときはArtifactのreadで今の版を取る）
- 譜割りエディタの速度を測るスクリプトは `~/Tools/sherbet-editor/_perf.mjs`（2026-09-25にpromo/から移した。Playwrightでスマホ幅・CPU 1/4にして表示切り替えのmsを3回測る）。そのままでは動かない: editor フォルダの test.html を開く作りだが、sherbet-editor に editor フォルダは無い。Playwrightをimportするのでnode_modulesのあるフォルダ（promo/など）から実行する。2026-12-02に運用ボードのやることから外した

- **`promo/package.json` の `overrides` は外さない**（2026-12-17）。`"semver@^7": "7.8.6"` は Dependabot #62
  （semver の ReDoS、7.8.6 で修正）を消すためのもの。Remotion は 4.0.550 でも `semver@7.5.3` を固定して入れるので、
  **Remotion を上げるときもこの行は残す**。外すと同じ警告が戻る。外してよいのは、新しい Remotion が
  7.8.6 以上を入れるようになったとき（`npm view @remotion/cli@<版> dependencies.semver` で確かめ、
  `npm ls semver --all` で 7 系が全部 7.8.6 以上になっているのを見てから）
