"""サイトの文章のページ（使い方・使い方の動画・コラム・プライバシーポリシー・利用規約・運営者・更新情報）。

2026-09-18にAdSenseの審査に通らなかった（理由は示されない）ため足した。道具の画面だけでは
「完全な文章や段落」と言える文章がほとんど無く、プライバシーポリシーも同じドメインに無かった。

- 見た目と言語の決め方は共有ページと同じ（`share._page_css`、`?lang=` とAccept-Language）
- **JavaScriptを使わない**。文章だけのページなので、検索エンジンにもそのまま読める（noindexは付けない）。
  例外は使い方の動画（/howto）の数行だけ: 題を開いたら動画を流し、閉じたら止める。無くても再生ボタンで見られる
- 保持日数などの数字は設定から差し込む（`config.share_retention_days()`）。文章に焼き付けない
"""
from __future__ import annotations

import html
import re

from backend import articles, howto, share, storage
from backend.config import OG_IMAGE, share_retention_days

TITLES = {
    "guide": {"ja": "使い方", "en": "How to use"},
    "howto": {"ja": "使い方の動画", "en": "How-to videos"},
    "articles": {"ja": "コラム", "en": "Articles"},
    "privacy": {"ja": "プライバシーポリシー", "en": "Privacy policy"},
    "terms": {"ja": "利用規約", "en": "Terms of use"},
    "about": {"ja": "運営者・お問い合わせ", "en": "About & contact"},
    "updates": {"ja": "更新情報", "en": "Updates"},
}
NAV = {"ja": ("画面へ戻る", "使い方", "使い方の動画", "コラム", "プライバシーポリシー", "利用規約", "運営者", "更新情報"),
       "en": ("Back to the app", "How to use", "How-to videos", "Articles", "Privacy policy", "Terms", "About", "Updates")}
UPDATED = {"ja": "最終更新: 2026年12月31日", "en": "Last updated: December 31, 2026"}
OFFICIAL = "https://tobokegao.github.io/ja/about/", "https://tobokegao.github.io/about/"
CONTACT_FORM = "https://forms.gle/2ktpQAXMjJrkFJFz8"   # お問い合わせフォーム（Googleフォーム。2026-09-19）


def _guide(lang: str, days: int) -> str:
    if lang == "en":
        return f"""
<div class="catch">
<p class="catch-main">The otomad that takes you back, and the song that moves you right now.<br>
Let’s line them up together.</p>
<p class="catch-sub">TRACKMENTO, a memento of your tracks, turns your grid into a save point all your own.</p>
</div>

<p>TRACKMENTO is a tool that lays out the artwork (cover art) of your favorite tracks in a grid and turns it into a single image.
You can make images like “9 tracks that made me” by combining tracks from many different music sites, whether or not you
subscribe to a streaming service. Its distinguishing feature is that you can arrange music freely <b>track by track</b>, not only
album by album. It is completely free, and no sign-up is required.</p>

<h2>Other ways to use it</h2>
<p>Any theme is fine. Not just “9 tracks that made me” — here are a few other angles:</p>
<ul>
<li>Pick by season or weather (“Songs for rainy days”, “Songs for the end of summer”)</li>
<li>Match cover art by color or design (“Tracks with blue cover art”)</li>
<li>Keep a record of a live show or school festival setlist</li>
<li>Collect covers sung or played by your favorite creator</li>
<li>Line up the songs sampled in your favorite otomads</li>
<li>Look back on the tracks you played most this year</li>
</ul>
<p>Ideas not on this list are very welcome too.</p>

<h2>How to make a grid</h2>
<ol class="steps">
<li><b>Set the number of cells:</b> Choose how many cells go down and across (up to 32 per side, 256 cells in total).</li>
<li><b>Pick a cell and find a track:</b> Tap (or click) a cell and search by track title or artist name. Besides the standard
iTunes search, you can switch to MusicBrainz, VocaDB (Vocaloid songs) or otoDB (otomad works).</li>
<li><b>Add directly from a URL:</b> You can paste links from Bandcamp, SoundCloud, YouTube, Niconico, bilibili, Spotify and
Apple Music (Spotify gives only the title and the cover, so the artist name is filled in from an iTunes track with the same title; add it yourself if none is found. A bilibili video can be added only if it is listed on otoDB or VocaDB). If a track has no cover, you can
fill it in with an image URL or by uploading an image from your device.</li>
<li><b>Rearrange:</b> Select two cells one after the other to swap their positions. “Enlarge” shows the grid full-screen,
so rearranging stays comfortable even with many cells. With a keyboard, move between cells with the arrow keys and
press Option (Alt) + an arrow key to swap a track with its neighbor.</li>
<li><b>Export and share the image:</b> Choose the “Image frame” (the aspect ratio: 1:1, 4:5, 16:9, 9:16 or free), the “Background”
and how the track list is shown, then share. You get the finished image and a dedicated share URL.</li>
</ol>

<h2>Handy features</h2>
<ul>
<li><b>Import whole playlists:</b> Paste a single URL — a Niconico mylist, a YouTube playlist, a Bandcamp album or an
Apple Music playlist — to load up to 500 tracks at once. Tracks that don't fit in the grid stay in the candidate list.</li>
<li><b>Add from a list, or copy one:</b> Enter artist and track names in the table under “From a list of track names” and each
row is looked up on iTunes and added at once (up to 20 rows; you can also paste from a spreadsheet such as Excel). In the other
direction, “Copy track names” copies the layout as text in the form “1. Artist - Track”.</li>
<li><b>Automatic recovery of deleted videos:</b> Even if a Niconico video has been deleted, TRACKMENTO automatically restores the
official title, creator name and thumbnail when the work is registered in otoDB (the otomad database).</li>
<li><b>Three track list styles:</b> Choose from “Beside the grid”, “Over the cells” or “Hidden”. When cells are too small and the
text would be unreadable, the “Over the cells” style turns off automatically.</li>
<li><b>Color palettes:</b> Switch the color theme of the whole screen. You can also create your own set of eight colors, copy
the color codes and share them with others.</li>
<li><b>Everyone's grids:</b> If you turn on “Add to everyone's grids” when sharing, other users can find your grid by track title or
artist name (shares without the check are not listed).</li>
<li><b>Japanese and English:</b> Switch the language with the button at the top right of the screen. In English, iTunes track
information is also fetched as it appears on US iTunes.</li>
</ul>

<h2>Data storage and retention</h2>
<p>Data you are editing is saved in your browser, and a backup is temporarily kept on the server so that you can resume your work.
Images and share pages created with the share feature have no expiry date, but once they are more than {days} days old, the oldest may be
deleted if storage runs short. For details,
please see the <a href="/privacy?lang=en">privacy policy</a>.</p>

<h2>FAQ</h2>
<p>For a few-second video of each feature, see the <a href="/howto?lang=en">how-to videos</a>.</p>
<dl>
<dt>Is it free? Do I need to register?</dt>
<dd>Everything is free and no account is required. To help with server costs, a small spot introduces the creator's own music.</dd>
<dt>I want to revise a grid I already shared.</dt>
<dd>Press “Open in TRACKMENTO” on the share page to load that layout into the editor. Make your changes, then share it again.</dd>
<dt>A cover image doesn't show up.</dt>
<dd>The image may have been deleted or made private by the original site. In that case, specify an image URL or set an image from
your device manually.</dd>
<dt>What about the rights to the cover art?</dt>
<dd>Copyright and other intellectual property rights in the artwork and track titles belong to the respective artists and rights
holders. TRACKMENTO displays images that each music platform provides through its API or similar means, so that users can introduce
and share the music they love. When sharing, please follow the terms of use and guidelines of each service.</dd>
</dl>
"""
    return f"""
<div class="catch">
<p class="catch-main"><span class="ph">「あの頃を思い出す」音MADも、</span><span class="ph">いま心を突き動かすこの曲も。</span><br>
<span class="ph">それでは一緒に、</span><span class="ph">並べてみましょう。</span></p>
<p class="catch-sub"><span class="ph">トラックのメメント</span><span class="ph">「TRACKMENTO」が、</span><span class="ph">あなたのグリッドを</span><span class="ph">あなただけのセーブポイントにします。</span></p>
</div>

<p>TRACKMENTO（トラックメント）は、好きなトラックのサムネイル（ジャケット写真や動画のサムネイル）を格子状に並べて1枚の画像にするツールです。「私を構成する9曲」のような画像を、サブスクリプションへの加入有無に関わらず、さまざまな配信サイトのトラックを組み合わせて作成できます。アルバム単位だけでなく、<b>トラック単位</b>で自由に並べられるのが特徴です。完全無料で、会員登録も不要です。</p>

<h2>こんな使い方も</h2>
<p>テーマは自由です。「私を構成する9曲」だけでなく、たとえばこんな切り口でも作れます。</p>
<ul>
<li>季節や天気で選ぶ（「雨の日に聴く曲」「夏の終わりに聴きたい曲」など）</li>
<li>サムネイルの色や絵柄でそろえる（「ジャケットが青い曲」など）</li>
<li>ライブや文化祭のセトリを残す</li>
<li>推しの「歌ってみた」や「演奏してみた」を集める</li>
<li>好きな音MADの元ネタを並べる</li>
<li>今年いちばん聴いたトラックを振り返る</li>
</ul>
<p>ここにないアイデアも大歓迎です。</p>

<h2>並べ方</h2>
<ol class="steps">
<li><b>マスの数を決める：</b>縦・横のマスの数を指定します（1辺最大32マス、合計256マスまで対応）。</li>
<li><b>マスを選んでトラックを探す：</b>マスをタップ（クリック）してトラック名やアーティスト名で検索します。標準のiTunes検索のほか、MusicBrainz、VocaDB（ボカロのトラック）、otoDB（音MAD）に切り替えて探すこともできます。</li>
<li><b>URLから直接追加する：</b>Bandcamp、SoundCloud、YouTube、ニコニコ動画、bilibili、Spotify、Apple Musicのリンク貼り付けに対応しています（Spotifyはトラック名とサムネイルのみのため、アーティスト名はiTunesで同じトラック名のものから補います。見つからないときは手入力してください。bilibiliは、otoDBかVocaDBに登録のある動画だけ取り込めます）。サムネイルがないトラックは、画像URLの指定か「端末から画像を選択」で補えます。</li>
<li><b>並べ替える：</b>2つのマスを順番に選ぶと位置が入れ替わります。「大きく見る」でグリッドを全画面表示にすると、マス数が多い場合でも並べ替えやすくなります。キーボードでは、矢印キーでマスを移り、Option（Alt）＋矢印キーで隣のマスと入れ替えられます。</li>
<li><b>画像を出力・共有する：</b>「全体枠」（画像の比率。1:1、4:5、16:9、9:16、自由）、「背景」、トラックリストの表示形式を選んで共有すると、完成画像と専用の共有URLが発行されます。</li>
</ol>

<h2>便利な機能</h2>
<ul>
<li><b>プレイリストの一括読み込み：</b>ニコニコ動画のマイリスト、YouTubeの再生リスト、Bandcampのアルバム、Apple MusicのプレイリストのURLを1つ貼るだけで、最大500トラックを一気に読み込みます。マスに入り切らなかったトラックは候補リストに残ります。</li>
<li><b>トラック名の一覧から入れる・コピーする：</b>検索の「トラック名の一覧から」の表にアーティスト名とトラック名を入れると、iTunesで1行ずつ探してまとめて入れられます（一度に20行まで。Excelなどの表も貼れます）。逆に「トラック名をコピー」で、並びを「1. アーティスト - トラック名」の文章にしてコピーできます。</li>
<li><b>削除動画の自動補完：</b>ニコニコ動画で削除済みの動画であっても、otoDB（音MADデータベース）に登録があれば、正式なタイトル・作者名・サムネイルを自動で復元・補完します。</li>
<li><b>選べる3種類のトラックリスト：</b>トラックリストは「横並び」「重ね表示」「非表示」の3通りから選択可能です。マスが小さく文字が潰れてしまう場合は、重ね表示が自動でオフになります。</li>
<li><b>カラーパレット：</b>画面全体の配色テーマを切り替えられます。好みの8色セットを自作してカラーコードをコピーし、他の人と共有することも可能です。</li>
<li><b>みんなのグリッド：</b>共有時に「みんなのグリッドに載せる」を有効にすると、他のユーザーがトラック名やアーティスト名からあなたのグリッドを探せるようになります（チェックを外した共有は一覧に載りません）。</li>
<li><b>日本語・英語対応：</b>画面右上のボタンから言語を切り替えられます。英語表示時は、iTunesのトラック情報も米国版iTunesの英語表記で取得されます。</li>
</ul>

<h2>データの保存と保持期間</h2>
<p>編集中のデータはお使いのブラウザに保存され、作業を再開できるようサーバー側にもバックアップが一時保持されます。共有機能で生成された画像および共有ページに保存期限はありませんが、作成から{days}日を経過したものは、保存容量が不足した場合に古いものから削除することがあります。詳しくは<a href="/privacy">プライバシーポリシー</a>をご確認ください。</p>

<h2>よくある質問</h2>
<p>操作の一つひとつを数秒の動画で見たいときは、<a href="/howto">使い方の動画</a>をどうぞ。</p>
<dl>
<dt>無料で使えますか？ 登録は必要ですか？</dt>
<dd>すべて無料で、アカウント登録も不要です。なお、サーバー代のおねがいとして自分の音楽の紹介を表示しています。</dd>
<dt>共有したグリッドを後から手直ししたいです。</dt>
<dd>共有ページにある「TRACKMENTOで開く」を押すと、その配置が編集画面に読み込まれます。修正したうえで、再度共有してください。</dd>
<dt>サムネイルが表示されません。</dt>
<dd>配信元で画像が削除・非公開になっている可能性があります。その場合は画像URLを指定するか、「端末から画像を選択」で画像を選んでください。</dd>
<dt>サムネイル（ジャケット写真など）の権利関係はどうなっていますか？</dt>
<dd>アートワークやトラック名の著作権・知的財産権は、それぞれのアーティストや権利者に帰属します。TRACKMENTOは、利用者が好きな音楽を紹介・共有する用途のために、各配信プラットフォームがAPI等で提供している画像を表示しています。共有の際は、各サービスの利用規約やガイドラインに従ってご利用ください。</dd>
</dl>
"""


def _privacy(lang: str, days: int) -> str:
    if lang == "en":
        return f"""
<p>This policy sets out how TRACKMENTO (https://trackmento.com, “the Site”) handles user information.</p>

<h2>1. Information the Site stores</h2>
<ul>
<li><b>Grid editing data:</b> The tracks placed in cells, the title and the display/output settings are saved in your browser
(local storage). To let you restore your session, a temporary backup is also kept on the server, linked to a random ID issued for
each browser. It contains no personally identifying information such as your name or email address.</li>
<li><b>Shared images and share pages:</b> When you share, the image data and layout data (including any notes you wrote for each track) are stored on Cloudflare R2. Notes are shown on the share page to anyone with its URL. This data has
no expiry date, but once it is more than {days} days old, the oldest data may be permanently deleted if storage runs short (shares created
before the change on December 12, 2026 are deleted automatically {days} days after they were created, unless “Keep this share” was chosen).
From the device and browser you shared from, you can also delete a share yourself, remove it from everyone's grids, or choose “Keep this share”
so that it is among the last to be deleted (the key for this is kept in your browser's local storage).</li>
<li><b>Images uploaded from your device:</b> These are resized appropriately and stored after removing metadata such as location
information (Exif). They are deleted 90 days after upload.</li>
<li><b>Everyone's grids:</b> Only data you have allowed to be listed (opted in) when sharing is stored and made searchable within the Site.</li>
</ul>

<h2>2. Access logs</h2>
<p>For stable operation and maintenance, the server records the number of requests and response times for each type of request. Your browser also reports the kind and number of problems it runs into, such as a failed image upload or render, so we can count them (no track names, search terms, or URLs are included).
To prevent abuse, limit rapid repeated requests and manage the daily share limit, IP addresses are converted into an irreversible
(hashed) form and used only temporarily. Search keywords, the full text of URLs you enter and raw browser User-Agent strings are not
kept. Only broad categories (for example, whether an access is by a person or by a URL preview bot) and statistics on referring
domains (host names) are aggregated.</p>

<h2>3. Communication with external services</h2>
<p>When searching for or retrieving track and cover information, the search terms and URLs you enter are sent to the relevant external
services (for example, the Apple iTunes Search API, Apple Music, MusicBrainz / Cover Art Archive, VocaDB, otoDB, Bandcamp,
SoundCloud, YouTube, Niconico and Spotify). Some searches are sent directly from your browser to these APIs. When you tap a cover on a
share page to hear a preview, your browser sends the IDs of the Apple Music tracks in that share to Apple and plays the preview directly
from Apple. When you tap a track from Bandcamp, YouTube, Niconico, SoundCloud or Spotify, that site's player is loaded from that site. Information sent is handled under
each platform's privacy policy.</p>
<p>The Site's server infrastructure runs on Render, and Cloudflare is used to deliver and cache shared files.</p>

<h2>4. Cookies and advertising</h2>
<p>The Site itself does not use its own cookies (settings are saved in your browser's local storage).</p>
<p>The Site does not use third-party advertising services. The ad area on the page (labeled "PR") only promotes the operator's own music releases.</p>

<h2>5. Requests to delete data</h2>
<p>You can reset your working data at any time by using “Remove all tracks” in the editor or by deleting (clearing) this site's data in
your browser. To have shared data removed, press “Delete this share” on the device and browser you shared from, or tell us through the
<a href="{CONTACT_FORM}" rel="noopener noreferrer" target="_blank">contact form</a> with the share URL.</p>

<h2>6. Changes to this policy</h2>
<p>This privacy policy may be revised without notice in response to changes in law or to additions and changes in the service's features.
The latest version is always published on this page.</p>
"""
    return f"""
<p>TRACKMENTO（https://trackmento.com、以下「当サイト」）における利用者情報の取り扱いについて、以下のとおり定めます。</p>

<h2>1. 当サイトが保存する情報</h2>
<ul>
<li><b>グリッドの編集データ：</b>マスに配置したトラック、タイトル、表示・出力設定は、お使いのブラウザの保存領域（ローカルストレージ）に保存されます。また、セッションを復元できるようにするため、ブラウザごとに発行されるランダムなIDと紐づけてサーバーにも一時バックアップを保持します。氏名、メールアドレス等の個人を特定する情報は一切含みません。</li>
<li><b>共有画像および共有ページ：</b>共有を実行した際、画像データおよび配置データ（トラックごとに書いたメモを含みます）をCloudflare R2に保存します。メモは共有ページで、URLを知っている人が見られます。これらのデータに保存期限はありませんが、生成から{days}日を経過したものは、保存容量が不足した場合に古いものから削除することがあります。2026年12月12日の変更より前に生成された共有は、「共有を残す」を選んだものを除き、生成から{days}日後に自動で削除されます。共有した端末・ブラウザからは、自分で消したり、みんなのグリッドから外したり、「共有を残す」で削除の順番を最後にしたりもできます（そのための鍵をブラウザのローカルストレージに保存します）。</li>
<li><b>端末からアップロードされた画像：</b>適切なサイズへのリサイズを行い、位置情報などのメタデータ（Exif）を削除したうえで保存します。保存から90日で削除します。</li>
<li><b>みんなのグリッド：</b>共有時に「みんなのグリッドに載せる」にチェックを入れたデータに限り、当サイト内の検索対象として公開・保存されます。</li>
</ul>

<h2>2. アクセスログの収集について</h2>
<p>サービスの安定運用・保守のため、サーバーはリクエスト種別ごとの件数および応答時間を記録しています。また、画像の送信や作成の失敗といった、ブラウザ側で起きた不具合の種類と回数をサーバーに送って集計しています（トラック名・検索語・URLなどの内容は含みません）。不正アクセスの対策や連続リクエストの制限、1日の共有上限管理のため、IPアドレスは元に戻せない形式（ハッシュ化）に変換したうえで一時的に利用します。検索キーワード、入力されたURLの全文、ブラウザの識別情報（User-Agent）そのものは恒常的に記録しません。「人間によるアクセスか」「URLプレビューボットか」といった大まかな種別、および参照元ドメイン（ホスト名）の統計のみを集計します。</p>

<h2>3. 外部サービスとの通信</h2>
<p>トラックやサムネイルの情報を取得・検索する際、入力された検索語句やURLを各外部サービスに送信します（例：Apple iTunes Search API、Apple Music、MusicBrainz / Cover Art Archive、VocaDB、otoDB、Bandcamp、SoundCloud、YouTube、ニコニコ動画、Spotify）。一部の検索処理は、ブラウザから直接これらのAPIへリクエストを送信します。共有ページでジャケットを押して試聴するときは、ブラウザがその共有ページにあるApple Musicのトラックの番号をAppleに送り、試聴音源をAppleから直接再生します。Bandcamp・YouTube・ニコニコ動画・SoundCloud・Spotifyのトラックを押したときは、それぞれのサイトのプレイヤーをそのサイトから読み込みます。送信された情報は、各プラットフォームのプライバシーポリシーに従って管理されます。</p>
<p>また、当サイトのサーバーインフラにはRenderを採用しており、共有ファイルの配信・キャッシュにはCloudflareを利用しています。</p>

<h2>4. Cookieおよび広告配信について</h2>
<p>当サイト本体は独自のCookieを使用していません（設定データはブラウザのローカルストレージに保存されます）。</p>
<p>当サイトは、第三者配信の広告サービスを利用していません。画面の広告欄（「PR」と書いてある欄）は、運営者自身の音楽リリースの宣伝です。</p>

<h2>5. データの削除依頼</h2>
<p>作業中のデータは、編集画面の「トラックを全て外す」を押すか、ブラウザのサイトデータを削除（クリア）することでいつでも初期化できます。共有済みのデータの削除をご希望の場合は、共有した端末・ブラウザから「共有を消す」を押すか、該当の共有URLを明記のうえ、<a href="{CONTACT_FORM}" rel="noopener noreferrer" target="_blank">お問い合わせフォーム</a>からご連絡ください。</p>

<h2>6. ポリシーの改定</h2>
<p>本プライバシーポリシーは、法令の改正やサービスの機能追加・変更に応じて予告なく改定されることがあります。常に最新の内容を本ページに掲載します。</p>
"""


def _terms(lang: str, days: int) -> str:
    """利用規約（2026-09-27）。AdSenseの2度目の不承認のあと、文章のページで欠けていたので足した。
    下書きをGeminiが添削し、利用者が確かめたもの。共有の保持日数は設定から差し込む。
    ソースは公開リポジトリなので「リバースエンジニアリングの禁止」は入れない。作った画像はSNSに載せるのが
    本来の使い方なので「私的利用の範囲内で」とは書かない"""
    if lang == "en":
        return f"""
<p>These terms set out the conditions for using TRACKMENTO (https://trackmento.com, “the Site”). By using the Site, you are deemed to
have agreed to these terms.</p>

<h2>Article 1 (The service)</h2>
<ol class="steps">
<li>The Site is a service for laying out the thumbnails of tracks in a grid, making them into a single image and sharing it.</li>
<li>As a rule, every feature of the Site is free and can be used without registering an account.</li>
</ol>

<h2>Article 2 (Content you enter or send)</h2>
<ol class="steps">
<li>You are responsible for all content you enter or send to the Site, such as titles, notes and uploaded images (“your content”).</li>
<li>You warrant that you hold the lawful rights to your content and that it does not infringe the rights of any third party.</li>
<li>You permit the operator to use your content free of charge (to copy, resize and transmit it, for example) to the extent necessary
to store, display and share it on the Site.</li>
</ol>

<h2>Article 3 (Prohibited conduct)</h2>
<p>When using the Site, you must not:</p>
<ol class="steps">
<li>Act against the law or public order and morals.</li>
<li>Infringe the copyright, portrait rights, privacy, reputation or other rights or interests of any third party.</li>
<li>Send or share content that defames, discriminates against, intimidates or offends others.</li>
<li>Access the Site in large volumes by automated means such as programs, or place an excessive load on the servers.</li>
<li>Gain unauthorized access to the Site's systems or otherwise interfere with its operation.</li>
<li>Violate the terms of use or guidelines of external services.</li>
<li>Do anything else the operator considers inappropriate.</li>
</ol>

<h2>Article 4 (Sharing and everyone's grids)</h2>
<ol class="steps">
<li>Images and share pages created with the share feature can be viewed by anyone who knows their URL.</li>
<li>Content shared with “Add to everyone's grids” turned on appears in search results and lists within the Site.</li>
<li>Shared content has no expiry date. However, once it is more than {days} days old, the oldest content may be deleted if storage runs
short, and content may also be deleted for operational reasons. Content shared before the change on December 12, 2026 is deleted
automatically {days} days after it was created, unless “Keep this share” was chosen.</li>
<li>Content that violates these terms, or about which a rights holder or another party has made a legitimate complaint, may be deleted
without prior notice.</li>
<li>If you find a problematic share, please let us know through “Report inappropriate content” on the share page.</li>
</ol>

<h2>Article 5 (Rights in thumbnails and track information)</h2>
<ol class="steps">
<li>Intellectual property rights in the cover images, artwork, track titles and other material shown or retrieved on the Site belong to
the respective artists, music platforms or other rightful holders.</li>
<li>The Site retrieves and displays this information through APIs and similar means provided by each external music service.</li>
<li>When you use an image made with the Site, for example in a social media post, please follow the terms of use and guidelines of
each music service.</li>
</ol>

<h2>Article 6 (Rights in the Site)</h2>
<p>Intellectual property rights in the programs, design, logo, text and other content that make up the Site belong to the operator or
other rightful holders.</p>

<h2>Article 7 (Changes, suspension and termination)</h2>
<p>The operator may change the content of the Site, or suspend or end the service, without prior notice to users.</p>

<h2>Article 8 (Disclaimer)</h2>
<ol class="steps">
<li>Data you are editing is kept on your device (in your browser), so it may be lost if the browser's data is cleared or because of your
device's environment. Please keep your own backup of anything you need, for example with “Save layout”.</li>
<li>The operator makes no guarantee as to the accuracy, completeness or currency of information retrieved from external services, or
that images and data will remain available.</li>
<li>The operator is not liable for any damage you suffer in connection with your use of the Site, except in cases of intent or gross
negligence on the operator's part. Even where the operator is liable, compensation is limited to direct and ordinary damage you have
actually suffered.</li>
</ol>

<h2>Article 9 (Advertising)</h2>
<p>The operator may place advertisements on the Site to help cover the cost of running and maintaining it.</p>

<h2>Article 10 (Changes to these terms)</h2>
<ol class="steps">
<li>The operator may change these terms when it considers this necessary, without obtaining users' prior consent.</li>
<li>When the terms are changed, the changes and the date they take effect will be announced on the Site in advance. By using the Site
after the change, you are deemed to have agreed to the revised terms.</li>
</ol>

<h2>Article 11 (Governing law and jurisdiction)</h2>
<ol class="steps">
<li>These terms are governed by the laws of Japan.</li>
<li>Any dispute concerning the Site shall be subject to the exclusive jurisdiction, in the first instance, of the district court or
summary court having jurisdiction over the operator's location.</li>
</ol>

<h2>Article 12 (Contact)</h2>
<p>For questions about these terms or the Site, please use the
<a href="{CONTACT_FORM}" rel="noopener noreferrer" target="_blank">contact form</a>. These terms were written in Japanese; if the
Japanese and English versions differ, the Japanese version prevails.</p>
"""
    return f"""
<p>TRACKMENTO（https://trackmento.com、以下「当サイト」）をご利用いただく際の条件を、以下のとおり定めます。利用者が当サイトを利用された時点で、本規約に同意いただいたものとみなします。</p>

<h2>第1条（サービスの内容）</h2>
<ol class="steps">
<li>当サイトは、楽曲等のトラックのサムネイルを格子状に並べて1枚の画像を作成し、共有できるサービスです。</li>
<li>当サイトのすべての機能は、原則として無料かつ会員登録なしでご利用いただけます。</li>
</ol>

<h2>第2条（利用者が入力・送信するコンテンツ）</h2>
<ol class="steps">
<li>タイトル、メモ、アップロードした画像など、利用者が当サイトに入力・送信したコンテンツ（以下「送信コンテンツ」）に関する責任は、すべてその利用者が負うものとします。</li>
<li>利用者は、送信コンテンツについて、適法な権利を有していること、および第三者の権利を侵害していないことを保証するものとします。</li>
<li>利用者は、当サイトでの保存・表示・共有に必要な範囲において、運営者が送信コンテンツを無償で利用（複製、縮小などの加工、公衆送信など）することを許諾するものとします。</li>
</ol>

<h2>第3条（禁止事項）</h2>
<p>利用者は、当サイトの利用にあたり、以下の行為を行ってはなりません。</p>
<ol class="steps">
<li>法令または公序良俗に反する行為</li>
<li>第三者の著作権、肖像権、プライバシー権、名誉その他の権利または利益を侵害する行為</li>
<li>他人を誹謗中傷、差別、威圧し、または不快感を与える内容を送信・共有する行為</li>
<li>プログラム等の自動化された手段による大量のアクセスや、サーバーに過度の負荷をかける行為</li>
<li>当サイトのシステムへの不正アクセス、その他運営を妨害する行為</li>
<li>外部サービスの利用規約やガイドラインに違反する行為</li>
<li>その他、運営者が不適切と判断する行為</li>
</ol>

<h2>第4条（共有機能と「みんなのグリッド」）</h2>
<ol class="steps">
<li>共有機能を用いて作成された画像および共有ページは、該当するURLを知るすべての第三者が閲覧できる状態となります。</li>
<li>「みんなのグリッドに載せる」を選択して共有されたコンテンツは、当サイト内の検索結果や一覧ページに表示されます。</li>
<li>共有されたコンテンツに保存期限はありません。ただし、作成から{days}日を経過したものは、保存容量が不足した場合に古いものから削除することがあり、当サイトの運営上の都合により削除することもあります。2026年12月12日の変更より前に作成されたコンテンツは、「共有を残す」を選んだものを除き、作成から{days}日が経過した時点で削除されます。</li>
<li>本規約に違反するコンテンツや、権利者等から正当な申し立てがあったコンテンツは、事前通知なく削除することがあります。</li>
<li>問題のある共有を発見した場合は、共有ページ内の「問題のある内容を報告する」よりご連絡ください。</li>
</ol>

<h2>第5条（サムネイルおよびトラック情報の権利）</h2>
<ol class="steps">
<li>当サイト上で表示・取得されるジャケット画像、アートワーク、トラック名等の知的財産権は、それぞれのアーティスト、配信プラットフォーム、または正当な権利者に帰属します。</li>
<li>当サイトは、各外部配信サービスが提供するAPI等を利用して情報を取得・表示しています。</li>
<li>当サイトで作成した画像をSNSへの投稿などに使う際は、各配信サービスの利用規約やガイドラインを遵守してください。</li>
</ol>

<h2>第6条（当サイトの権利）</h2>
<p>当サイトを構成するプログラム、デザイン、ロゴ、文章、その他のコンテンツに関する知的財産権は、運営者または正当な権利者に帰属します。</p>

<h2>第7条（サービスの変更・中断・終了）</h2>
<p>運営者は、利用者に事前通知することなく、当サイトの内容を変更し、またはサービスの提供を一時停止・終了することができるものとします。</p>

<h2>第8条（免責事項）</h2>
<ol class="steps">
<li>編集中のデータはお使いの端末（ブラウザ）に保存される仕組みのため、ブラウザのデータの消去や端末の環境等によって消失する場合があります。必要なデータは「並びを保存」機能等を利用して、ご自身でバックアップを行ってください。</li>
<li>運営者は、外部サービスから取得する情報の正確性、完全性、最新性、および画像・データの継続的な取得可能性について、いかなる保証も行いません。</li>
<li>当サイトの利用に関連して利用者に生じた損害について、運営者は故意または重大な過失がある場合を除き、責任を負いません。なお、運営者が損害賠償責任を負う場合であっても、賠償の範囲は利用者に現実に生じた直接かつ通常の損害に限られるものとします。</li>
</ol>

<h2>第9条（広告の表示）</h2>
<p>運営者は、当サイトの運営および維持を目的として、当サイト上に広告を掲載・表示することがあります。</p>

<h2>第10条（利用規約の変更）</h2>
<ol class="steps">
<li>運営者は、必要と判断した場合には、利用者の事前の承諾を得ることなく本規約を変更できるものとします。</li>
<li>規約の変更にあたっては、変更内容および効力発生時期を当サイト上にあらかじめ告知します。変更後に利用者が当サイトを利用した時点で、変更後の規約に同意したものとみなします。</li>
</ol>

<h2>第11条（準拠法および管轄裁判所）</h2>
<ol class="steps">
<li>本規約の解釈にあたっては、日本法を準拠法とします。</li>
<li>当サイトに関して紛争が生じた場合は、運営者の所在地を管轄する地方裁判所または簡易裁判所を第一審の専属的合意管轄裁判所とします。</li>
</ol>

<h2>第12条（お問い合わせ）</h2>
<p>本規約または当サイトに関するお問い合わせは、<a href="{CONTACT_FORM}" rel="noopener noreferrer" target="_blank">お問い合わせフォーム</a>よりご連絡ください。</p>
"""


def _about(lang: str, days: int) -> str:
    ja_url, en_url = OFFICIAL
    if lang == "en":
        return f"""
<p>TRACKMENTO is developed and run by <b>Tobokegao</b>, a chiptune artist who has been composing with the Game Boy since 2014.
Tobokegao runs the independent label TBKgao and contributed the song “Nouveau Monde” to <i>YARS RISING</i> for Nintendo Switch,
among other work.</p>
<p>TRACKMENTO began as a personal tool for making “tracks that made me” images that include works not available on streaming
services, such as Vocaloid songs, otomad and doujin music, and was later released to the public as a web service.</p>
<p>Feel free to arrange tracks around any theme you like. Coming across uses the creator never thought of is the best part of running it.</p>

<h2>Contact</h2>
<p>For questions, bug reports, requests or deletion of shared data, please use the
<a href="{CONTACT_FORM}" rel="noopener noreferrer" target="_blank">contact form</a>. When asking about shared data, please be sure to include the share URL.
You can also reach us through the contact details on the <a href="{en_url}" rel="noopener">official site</a>.</p>

<h2>Supporting development and operation</h2>
<p>Anyone can use TRACKMENTO for free. If you would like to support the server costs and continued development, buying or listening to
music on <a href="https://tbkgao.bandcamp.com/album/okane-ga-tarinai-toki-no-uta?from=trackmento" rel="noopener noreferrer">Bandcamp</a>
would be a great encouragement.</p>

<h2>Logo</h2>
<p>The TRACKMENTO logo was drawn by mghc (<a href="https://x.com/mghc0" rel="noopener noreferrer">@mghc0 on X</a>).</p>

<h2>Data sources and attribution</h2>
<p>Track information shown in this service is obtained from the iTunes Search API, MusicBrainz, Cover Art Archive, VocaDB (CC BY 3.0),
otoDB and the music sites of the links you enter. TRACKMENTO is not affiliated with these services or their operators.</p>
"""
    return f"""
<p>TRACKMENTOを開発・運営している<b>Tobokegao（とぼけがお）</b>です。2014年からゲームボーイで作曲しているチップチューンアーティストです。自主レーベル「TBKgao」の主宰や、Nintendo Switch用ソフト『YARS RISING』への楽曲提供（「Nouveau Monde」）などをしてきました。</p>
<p>ボカロのトラックや音MAD、同人音楽など、サブスクで配信されていない作品も含めて「私を構成する曲」の画像を作りたくて、自分用に作り始めたツールです。それをWebサービスとして一般公開しました。</p>
<p>どんなテーマで並べても大丈夫です。自分が思いつかなかったような使い方を見かけるのが、いちばんの楽しみです。</p>

<h2>お問い合わせ</h2>
<p>ご質問、不具合のご報告、ご要望、共有データの削除依頼などは、<a href="{CONTACT_FORM}" rel="noopener noreferrer" target="_blank">お問い合わせフォーム</a>よりお願いいたします。共有データに関するお問い合わせの際は、対象の共有URLを忘れずに添えてご連絡ください。<a href="{ja_url}" rel="noopener">公式サイト</a>に記載の連絡先からもご連絡いただけます。</p>

<h2>開発・運営のサポートについて</h2>
<p>TRACKMENTOはどなたでも無料でご利用いただけます。サーバー代や開発の継続をご支援いただける方は、<a href="https://tbkgao.bandcamp.com/album/okane-ga-tarinai-toki-no-uta?from=trackmento" rel="noopener noreferrer">Bandcamp</a>にてトラックをご購入・ご試聴いただけますと大きな励みになります。</p>

<h2>ロゴ</h2>
<p>TRACKMENTOのロゴは、mghcさん（<a href="https://x.com/mghc0" rel="noopener noreferrer">X：@mghc0</a>）に描いていただきました。</p>

<h2>データの出典・権利表記</h2>
<p>本サービスで表示されるトラック情報は、iTunes Search API、MusicBrainz、Cover Art Archive、VocaDB（CC BY 3.0）、otoDB、ならびに入力されたリンク先の各配信サイトから取得しています。TRACKMENTOは、これらのサービスおよび運営元と提携関係にあるものではありません。</p>
"""


# ---- 更新情報（2026-09-19）----
# **利用者に見える変化だけ**を、日付と1〜2行で書く（内部の直し・点検の話は書かない）。新しいものを先頭に足す。
# 「検討中」の一覧は置かない（一人で運営しているので、約束に見えるものを増やさない）
CHANGES: list[tuple[str, str, str]] = [
    ("2026-12-31", "書き出す画像の曲名リストで、曲の番号の字を曲名に合う縦長のドット文字に変えました。番号は少し大きくなり、離れて見ても読みやすくなります。マスに付く番号バッジの字はこれまでと同じです。",
     "In exported images, the track numbers in the track list now use a taller pixel typeface that sits better beside the track titles. The numbers are a little larger and easier to read from a distance. The number badges on the cells look the same as before."),
    ("2026-12-20", "パソコンの画面の幅によって、「お題から始める」の長いボタンとタイトルの欄がグリッドの窓からはみ出していたのを直しました。長いボタンは折り返して表示します。",
     "Fixed the long “Start from a theme” buttons and the title field spilling out of the grid window at some desktop widths. Long buttons now wrap."),
    ("2026-12-20", "ロゴを、mghcさんに描いていただいたドット絵に変えました。編集画面のロゴは、選んだ配色パレットに合わせて色が変わります。開いたときやマウスを重ねている間は、文字が跳ねて動きます。画面のいちばん下と運営者ページに、お名前を載せています。URLを貼ったときに表示されるカードの画像も、新しいロゴにしました。",
     "The logo is now pixel art drawn by mghc. On the editing screen it takes on the colors of the palette you pick, and its letters hop when the page opens and while you hover over it. mghc is credited at the bottom of the screen and on the About page. The link card image now shows the new logo too."),
    ("2026-12-19", "コラムの題と紹介文を、中身が分かりやすい言い方に直しました。運営者ページの紹介とサーバー代のおねがいの欄も、本人の言葉に寄せました。",
     "Retitled the articles and rewrote their summaries to say more plainly what each covers. The About page and the server-cost note now read in the creator's own voice."),
    ("2026-12-19", "共有ページのURLをXなどに貼ったときに出るカードの文を、「（題名）をTRACKMENTOで並べました！」の形に変えました。",
     "The link card for a shared page now reads: Made “(title)” on TRACKMENTO!"),
    ("2026-12-19", "トップページのURLをXなどに貼ったときに出るリンクのカードの文を、トップのキャッチコピー「あの頃の音MADも、いま聴いてるこの曲も。」に替えました。",
     "The link card shown when you paste the top page URL on X and elsewhere now uses the site's catchphrase."),
    ("2026-12-19", "画面の案内やコラムの文を、読みやすく直しました（日本語の表示だけ）。使い方の「よくある質問」にある広告についての答えを、今の画面に合わせました。",
     "Reworded some Japanese help text and articles to read more easily. Updated the FAQ answer about ads to match the current page."),
    ("2026-12-18", "「お題」に「音MAD10選」を足しました。選ぶと横1 × 縦10になり、書き出しの比率（縦長）や背景の色なども見本の見た目に合わせます。",
     "Added “My top 10 otomads” to “Theme”. Picking it sets the grid to 1 × 10 and also matches the example's look, such as the output ratio (portrait) and background color."),
    ("2026-12-18", "ニコニコ動画のマイリストを貼ったとき、ニコニコから受け取れなかった動画（表示が制限されている動画など）があれば、その本数をお知らせするようにしました。その動画は、動画ごとのURLを貼れば受け取れることがあります。",
     "When you paste a Niconico mylist and some videos could not be received from Niconico (for example, videos with restricted viewing), the number of those videos is now shown. Pasting each video's URL may work for them."),
    ("2026-12-14", "otoDBにもVocaDBにも登録のないbilibiliの動画のURLを貼ったときは、「手入力」の欄を開き、「リンク先のURL」に動画のURLを入れておくようにしました。トラック名と画像を入れて「手入力で追加」を押すと、マスに入れられます。",
     "When you paste a bilibili video URL that is not listed on otoDB or VocaDB, the “By hand” section now opens with the video URL already in “Link URL”. Enter the track name and an image, then press “Add by hand” to place it in the grid."),
    ("2026-12-12", "共有URLの期限をなくしました。作成から30日を過ぎた共有は、保存容量が足りないときにだけ古いものから消します。共有した端末で「共有を残す」を押すと、その共有を消すのはいちばん最後になります。この変更より前に作った共有は、これまでどおり作成から30日で消えます（「共有を残す」を押したものを除きます）。",
     "Share URLs no longer expire. Shares older than 30 days are deleted, oldest first, only when storage runs short. Pressing “Keep this share” on the device you shared from puts that share last in line. Shares made before this change are still deleted 30 days after they were made, unless “Keep this share” was pressed."),
    ("2026-12-01", "YouTubeの動画のURLに再生リストの印（list=）が付いていて、その再生リストを取れないとき（「高く評価した動画」「後で見る」や非公開のリストなど）、エラーにせず、その動画1本を入れるようにしました。公開の再生リストは、これまでどおりまとめて読み込みます。",
     "When a YouTube video URL carries a playlist marker (list=) and that playlist cannot be loaded (such as “Liked videos”, “Watch later” or a private list), the video itself is now added instead of showing an error. Public playlists are still loaded all at once, as before."),
    ("2026-11-25", "削除や非公開の動画などで画像を取れなかったマスがあるとき、グリッドの上に「画像を取れなかったマスを外す」を表示するようにしました。押すと、そのマスがまとめて空きマスになります（元に戻せます）。プレイリストを取り込むときは、削除や非公開の動画が何トラックあるかも表示します。空きマスがないときに候補を押すと、何も起きないように見えていたので、窓でお知らせするようにしました。",
     "When some cells could not load their images (deleted or private videos, for example), “Remove cells with failed images” now appears above the grid. Pressing it empties those cells all at once (you can undo it). When importing a playlist, the number of deleted or private videos is now shown as well. Pressing a candidate when there are no empty cells used to seem to do nothing; a window now tells you so."),
    ("2026-11-18", "書き出す画像で、グリッドの下に文章のようにつながって並んでいた曲名リスト（横9 × 縦4を正方形にしたときなど）を、1曲ずつ行に分けた表にしました。全曲が1行に収まり、字が小さくなりすぎないときだけ表になります。マスの大きさは変わりません。",
     "In exported images, track lists that used to run together like a paragraph below the grid (for example a 9 × 4 grid in a square image) are now set as a table with one track per line. This happens only when every track fits on one line without the text getting too small. The size of the cells does not change."),
    ("2026-11-18", "窓とボタンの見た目を、昔のMacintosh（Mac OS 8）の形に寄せて作り直しました。右下にずらした影と黒いボタンをやめて、縁の明るい線と暗い線で厚みを出しています。いちばんよく押すボタンは、まわりを輪で囲んだ形です（共有ページのボタンも同じです）。スマホでは「出力オプション」を画面のいちばん下に固定しました。帯を押すと窓が開き、グリッドを見ながら設定を変えられます。ボタンの場所と名前も見直しました。「大きく見る」はグリッドのすぐ上に、「この並びを消す」は「トラックを全て外す」の隣に移り、「更新」は「見本を作る」という名前になりました。画面の背景は、白い漆喰のような模様に変えました。",
     "Rebuilt the look of windows and buttons after the classic Macintosh (Mac OS 8). The offset drop shadows and the black buttons are gone; depth now comes from light and dark lines along the edges, and the main button in each area is marked with a ring around it (buttons on shared pages too). On phones, “Output options” now stays docked at the bottom of the screen. Tap its bar to open the window and change settings while watching the grid. Some buttons also moved or were renamed: “Enlarge” is now right above the grid, “Delete layout” sits next to “Remove all tracks”, and “Refresh” is now called “Make preview”. The page background is now a white plaster-like pattern."),
    ("2026-11-16", "プライバシーポリシーの広告の項目を書き直しました。第三者の広告サービスは使っておらず、画面の広告欄は運営者自身の音楽の宣伝だけです。",
     "Rewrote the advertising section of the privacy policy. The site does not use third-party advertising services; the ad area only promotes the operator's own music."),
    ("2026-11-08", "コラムや使い方など、文章のページのURLをXなどに貼ったときに、リンクのカード（題名と画像。コラムは説明つき）が出るようにしました。すでに貼ったことのあるURLはXの側に覚えられていて、しばらく出ないことがあります。",
     "Links to the article and info pages (the guide, privacy policy and so on) now show a link card (title and image; articles also show a description) when pasted into X and similar services. A URL you have already pasted before may not show the card for a while, because X remembers it."),
    ("2026-11-08", "コラムに「共感とお金、そして音楽との距離感」を足しました。",
     "Added the article “Relatability, Money, and How Close I Keep Music” (in Japanese) to Articles."),
    ("2026-11-08", "「お題」の見本に「30 Track Challenge」を足しました。選ぶと題名が入り、横6 × 縦5（30マス）になります。",
     "Added “30 Track Challenge” to the “Theme” samples. Picking it fills in the title and sets the grid to 6 × 5 (30 cells)."),
    ("2026-11-07", "グリッドの上に「マスの見出し」を足しました。マスごとに20字まで書けて、書き出した画像ではマスの絵の下に出ます。「30のお題に1曲ずつ」のような並びが作れます。書いていないマスには何も出ません。",
     "Added “Cell labels” above the grid. You can write up to 20 characters per cell, and in the exported image each label appears below its cell. Handy for layouts like “one track for each of 30 prompts”. Cells left empty get no label."),
    ("2026-10-15", "並びが空のとき、グリッドの上に「お題から始める」を出すようにしました。「私を構成する9曲」などを押すと、題名と横 × 縦が入ります。「あとで」を押すと、この端末では出なくなります。",
     "When the grid is empty, “Start from a theme” now appears above it. Press one such as “9 tracks that made me” to fill in the title and the grid size. Press “Later” to hide it on this device."),
    ("2026-10-13", "共有ページで、YouTube・ニコニコ動画・SoundCloud・Spotifyの曲も、ジャケットを押すとそれぞれのプレイヤーが開くようにしました。YouTubeとSoundCloudは多くの場合そのまま再生が始まり、ニコニコ動画とSpotifyはプレイヤーの再生ボタンを押すと流れます。これまでに作った共有でも使えます（SoundCloudの短いURL「on.soundcloud.com」で入れた曲を除きます）。",
     "On a share page, tapping the cover of a track from YouTube, Niconico, SoundCloud or Spotify now opens that site's player. YouTube and SoundCloud usually start playing right away; for Niconico and Spotify, press play in the player. This also works on shares made before (except SoundCloud tracks added with a short “on.soundcloud.com” URL)."),
    ("2026-10-13", "共有ページで、Bandcampの曲のジャケットを押すと、その曲のBandcampのプレイヤーが開くようにしました。プレイヤーの再生ボタンを押すと流れます。これから追加するBandcampの曲が対象で、これまでに追加した曲は、URLを貼り直すと使えるようになります。",
     "On a share page, tapping the cover of a Bandcamp track now opens Bandcamp's player for that track; press play in the player to listen. This works for Bandcamp tracks you add from now on. For tracks added earlier, paste the URL again."),
    ("2026-10-13", "共有ページで、Apple Musicにある曲のジャケットを押すと30秒ほど試聴できるようにしました。試聴音源はiTunesのもので、再生されるのは押した1曲だけです。",
     "On a share page, tapping the cover of a track that is on Apple Music now plays a preview of about 30 seconds. The previews come from iTunes, and only the track you tapped plays."),
    ("2026-10-12", "「行の見出し」を付けて曲名を下に並べるとき、見出しごとのまとまりのあいだの空きを詰めました。また、まとまりの中の曲名は1行に収まるかぎり途中で折り返さず、1曲ずつ続けて並びます。",
     "When “Row labels” are used and track names are placed below, the space between the groups has been tightened. Within a group, a track name is no longer broken in the middle as long as it fits on one line."),
    ("2026-10-11", "「みんなのグリッドを探す」に「ひとりだけが選んだ曲」を足しました。この30日間に載ったグリッドのうち、1人の並びにしか入っていない曲が20曲まで並びます。ほかに誰も選んでいないアーティストの曲が先に出て、押すとその曲の入ったグリッドを探せます。",
     "“Find shared grids” now has a “Picked by only one person” list: up to 20 tracks that appear in only one person's grid listed in the last 30 days, starting with artists no one else picked. Tap one to find the grid that contains it."),
    ("2026-10-11", "お題の下に「行の見出し」を足しました。行ごとに12字まで書くことができ、書き出す画像ではグリッドの左に行ごとに出て、行と行のあいだも広がります。曲名は見出しごとに、そのジャケットの右（正方形や縦長の画像では下）にまとめて並び、番号は見出しごとに01から始まります。「私の音楽遍歴」を選ぶと、中学・高校・大人・今が入ります。",
     "Added “Row labels” below “Theme”. You can write up to 12 characters per row, and in the exported image the labels appear to the left of the grid, one per row, with more space between rows. Track names are grouped under each label, to the right of its covers (below them in square or tall images), and numbering starts at 01 for each label. Choosing “My music history” fills in junior high, high school, adult and now."),
    ("2026-10-11", "「みんなのグリッドを探す」に「よく選ばれている曲」を足しました。この30日間に載ったグリッドに多く入っている曲が20曲まで並び、押すとその曲の入ったグリッドを探せます。",
     "“Find shared grids” now has a “Most-picked tracks” list: up to 20 tracks that appear in the most grids listed in the last 30 days. Tap one to find the grids that contain it."),
    ("2026-10-11", "「お題」に「私の音楽遍歴（中学・高校・大人・今）」を足しました。横5 × 縦4になり、上の行から時期の順に5曲ずつ並べられます。",
     "Added “My music history (junior high, high school, adult, now)” to “Theme”. It sets the grid to 5 × 4 so you can fill one row of 5 tracks per period, top to bottom."),
    ("2026-10-01", "TRACKMENTOを2つのタブで開いていると、片方で作った並びが「並び」のメニューから消えることがあったのを直しました。消えていた並びは、次に開いたときにメニューへ戻るようになります（中身が端末に残っている場合）。",
     "Fixed layouts sometimes disappearing from the “Layout” menu when TRACKMENTO was open in two tabs. Missing layouts come back to the menu the next time you open it (as long as they are still stored on your device)."),
    ("2026-10-01", "日本語の画面と案内の文で、英字や数字と日本語のあいだの空白を詰めました（「9 トラック」→「9トラック」）。",
     "In the Japanese text of the app and its pages, the spaces between Latin letters or numbers and Japanese characters have been removed."),
    ("2026-09-28", "TikTokのアプリの中で開いたときも、ブラウザで開き直す案内と「URLをコピー」を出すようにしました。",
     "When opened inside the TikTok app, TRACKMENTO now also suggests reopening it in your browser and shows “Copy URL”."),
    ("2026-09-27", "書き出す画像の番号バッジを、これまでの約2倍の大きさにしました。",
     "The number badges in the exported image are now about twice as large."),
    ("2026-09-27", "幅の狭いスマホで、画面のいちばん上の帯（ロゴ・「?」・言語の切り替え）が2行に折り返していたのを、1行に収めました。",
     "On narrow phones, the top bar (logo, “?” and language switch) no longer wraps onto two lines."),
    ("2026-09-27", "コラムに「「私を構成する9曲」をきれいに見せる」を足しました。",
     "Added the article “Making your ‘9 tracks that made me’ look its best” (in Japanese) to Articles."),
    ("2026-09-27", "コラムに、作者が「TRACKMENTOを作った理由」を書きました。",
     "Added “Why I made TRACKMENTO”, a note from the maker (in Japanese), to Articles."),
    ("2026-09-27", "コラムに「どこで探す？ ソースごとの得意なもの」を足しました。",
     "Added the article “Where to search? What each source is good at” (in Japanese) to Articles."),
    ("2026-09-27", "ニコニコ動画で投稿者名が空になっている動画（投稿者の退会など）は、otoDBに登録があれば作者名が入るようにしました（otoDBに無ければ、これまでどおりVocaDBで探します）。URLから入れたときも、マイリストをまとめて入れたときも同じです。",
     "For Niconico videos with no uploader name (for example, when the uploader has left), the creator's name is now filled in from otoDB when the video is registered there (otherwise VocaDB is checked as before). This works both for single URLs and for whole mylists."),
    ("2026-09-27", "コラムに「プレイリストを丸ごとグリッドにする」を足しました。",
     "Added the article “Turning a whole playlist into a grid” (in Japanese) to Articles."),
    ("2026-09-27", "「コラム」のページを足しました。1本目は、消えたニコニコ動画のサムネイルをotoDBから取り戻す方法です。編集画面と各ページのいちばん下のリンクから開けます。",
     "Added an “Articles” page (in Japanese). The first article explains how to bring back the thumbnails of deleted Niconico videos from otoDB. Open it from the links at the bottom of the editor and of each page."),
    ("2026-09-27", "「利用規約」のページを足しました。編集画面と各ページのいちばん下のリンクから開けます。",
     "Added a “Terms of use” page. You can open it from the links at the bottom of the editor and of each page."),
    ("2026-09-27", "「サーバー代のおねがい」の欄のPayPalへのリンクを、昔の広告のような動くバナーに替えました。",
     "In the “A word about server bills” box, the PayPal link is now an animated banner in the style of old web ads."),
    ("2026-09-27", "右上の「?」で、部品の説明を吹き出しで出せるようにしました。PCはマウスを重ねると、スマホは触れると説明が出ます。「使い方の動画で見る」から、その操作の動画へ移れます。",
     "Added help balloons: press “?” at the top right, then point at a part (or touch it on a phone) to see what it does. “Watch the how-to video” takes you to a video of that feature."),
    ("2026-09-27", "編集画面のいちばん下のリンクに「使い方の動画」を足しました。",
     "Added “How-to videos” to the links at the bottom of the editor."),
    ("2026-09-26", "「使い方の動画」のページを足しました。知りたいことの題を押すと、その操作の数秒の動画が流れます（動画は開いたときだけ読み込みます）。",
     "Added a “How-to videos” page. Press a question to play a few-second video of that feature (a video loads only when you open it)."),
    ("2026-09-26", "「サーバー代のおねがい」の欄で、ボタンと同じ行き先のアルバムの文字のリンクを外しました。",
     "Removed the album text link from the “A word about server bills” box, since the button next to it goes to the same place."),
    ("2026-09-26", "同じトラックを入れたときの「N番にも同じトラックがあります」を、改行して太字にし、小さな吹き出しの絵を添えて目立つようにしました。",
     "“Cell N has the same track” now appears on its own line in bold with a small speech-bubble icon, so it stands out."),
    ("2026-09-26", "選んだマスで、黄色い枠がトラック名の帯や番号に重なって見づらかったのを直しました。",
     "Fixed the yellow frame of a selected tile overlapping its track-name strip and number."),
    ("2026-09-26", "幅の狭いスマホで、3列のマスに × や番号が出なかったのを直しました。× と番号はもう少し小さいマスまで出し、トラック名の帯は高さに余裕があるマスにだけ出します。",
     "On narrow phones, three-column grids now show the × and number again. Those show on smaller tiles than before, and the track-name strip appears only when a tile is tall enough."),
    ("2026-09-26", "「ぼかし背景」にしたマスで、サムネイルが真ん中でなく下に寄って見えていたのを直しました（書き出しの画像は前から正しく出ていました）。",
     "Fixed thumbnails in “Blurred backdrop” tiles sitting low instead of centered on screen (exported images were already correct)."),
    ("2026-09-26", "共有したあとのボタンに小さなアイコンを添え、「URLをコピー」「SNSに共有」「共有ページを開く」と「画像を保存」を線で区切って分けました。",
     "The buttons after sharing now have small icons, and “Copy URL”, “Share on social” and “Open share page” are separated from “Save image” by a line."),
    ("2026-09-26", "スマホで、共有したあとの「URLをコピー」「SNSに共有」「共有ページを開く」「画像を保存」を2列にそろえて並べるようにしました。",
     "On phones, “Copy URL”, “Share on social”, “Open share page” and “Save image” after sharing are now lined up in two even columns."),
    ("2026-09-26", "書き出しの画像で、下や右の端の空いた段を詰めて組むようにしました（曲の入っていない段のぶん下が空いたり、トラックリストの行の間が広がりすぎたりしていました）。背景の「画像」の既定の模様も薄くしました。",
     "Exported images now leave out empty rows and columns at the bottom and right edges (they used to leave a gap below and spread the track list too far apart). The default background image pattern is also fainter."),
    ("2026-09-26", "みんなのグリッドの検索欄に枠が付かず、消えたように見えることがあったのを直しました。",
     "Fixed the search box on everyone’s grids having no border and seeming to disappear."),
    ("2026-09-26", "Androidでホーム画面に追加していると、ブラウザで「みんなのグリッド」や「共有ページを開く」を押したときにアプリへ移ってしまうことがあったので、同じタブで開くようにしました。",
     "On Android with TRACKMENTO added to the home screen, tapping “everyone’s grids” or “Open share page” in the browser could jump into the app. These now open in the same tab."),
    ("2026-09-26", "「サーバー代のおねがい」の欄と共有したあとの欄を、作者からのひとことにしました。アルバムは値段を自由に決めて買えます。",
     "The “A word about server bills” box and the box shown after you share are now a short note from me, the maker. You can choose your own price for the album."),
    ("2026-09-26", "音楽を買わなくてもサーバー代を支援できるように、「サーバー代のおねがい」の欄と共有したあとの欄にPayPalへのリンクを置きました。",
     "You can now support the server bills without buying music: a PayPal link is in the “A word about server bills” box and in the box shown after you share."),
    ("2026-09-26", "「サーバー代のおねがい」の欄と、トラックを共有したあとの欄に、その月のサーバー代のうち、支援でまかなえた分を棒で出すようにしました。",
     "The “A word about server bills” box and the box shown after you share tracks now show a bar of how much of this month's server bills is covered by support."),
    ("2026-09-26", "共有したグリッドを、あとから自分で「みんなのグリッドから外す」「共有を消す」ができるようにしました。共有したのと同じ端末・ブラウザから、「できあがり」の窓・共有ページ・みんなのグリッドの一覧（× ボタン）で操作できます。これより前に共有したものは対象外です。",
     "You can now take a grid you shared off “everyone’s grids” or delete the share yourself. It works from the same device and browser you shared from, in the result window, on the share page, or with the × button in the everyone’s grids list. Shares made before this change are not covered."),
    ("2026-09-25", "サムネイルを取れなかったマスに「画像取得失敗」と出すようにしました（マスが小さいときは「失敗」）。前は番号だけの空のマスになり、入れていないマスと見分けがつきませんでした。",
     "Tiles whose thumbnail could not be loaded now say “Load failed” (“Failed” on small tiles). Before, they looked the same as empty tiles."),
    ("2026-09-25", "スマホで「マスの間隔」や色のつまみを掴みやすくしました。つまみの少し横に指を置いても掴めます。",
     "Made the “Gap” and color slider thumbs easier to grab on phones; a finger slightly off the thumb now grabs it."),
    ("2026-09-25", "トラックリストを横に並べているとき、「マスの間隔」などを動かしたあとに画面が止まる時間を短くしました。スマホで曲の多い並びだと、数秒かかることがありました。",
     "Shortened the pause after moving “Gap” and similar options when the track list is beside the grid. On phones with a large grid it could take a few seconds."),
    ("2026-09-25", "スマホで、曲の多い並びのトラックリストが段落のようにつながってしまうことがあったので、表の形に収まるなら画像を少し大きく作るようにしました。PCで作った画像と同じ組み方になりやすくなります。",
     "On phones, the track list of a large grid sometimes ran together like a paragraph. The image is now made a little larger when that keeps the list in neat columns, so it looks more like one made on a PC."),
    ("2026-09-25", "スマホで並びを切り替えたとき、グリッドのスクロールバーが出たり消えたりを繰り返すことがあったのを止めました。",
     "Fixed the grid scroll bar on phones flickering on and off after switching layouts."),
    ("2026-09-25", "英語表示の言葉を見直しました（日本語の表示は変わりません）。",
     "Reviewed the English text: “song” is now “track” throughout, several option names are clearer (“Image fit,” “Background type,” “Freeform,” “Black text”), and spelling now follows US English."),
    ("2026-09-25", "使い方のページの頭に、TRACKMENTOのひと言を載せました。",
     "Added a short word from TRACKMENTO at the top of the How to use page."),
    ("2026-09-25", "画面の言葉を見直しました。「ジャケット」は「サムネイル」（見出しや選択肢では「サムネ」）に、トラックリストは「横並び」「重ね表示」「非表示」、背景の「背景を透過」は「透過」、画像の敷き方は「全体表示」「タイル」などに変えています。",
     "Reworded the screen. “Cover” is now “thumbnail,” the track list options are “Beside the grid,” “Over the cells” and “Hidden,” and the background and image options have shorter names."),
    ("2026-09-25", "出力オプションの呼び名をそろえました。「比率」は「全体枠」、「マスの形」は「マス枠」、「サムネの入れ方」は「サムネ余白」（「トリミング」「ぼかし背景」）、「背景色」は「背景」（「色の選択」「ジャケットの近似色」「ジャケットの補色」）です。比率は「横長16:9」の形で書きます。",
     "Renamed the output options to match each other: “Ratio” is now “Image frame,” “Cell shape” is “Cell frame,” “How thumbnails fit” is “Thumbnail fill” (“Crop,” “Blurred backdrop”), and “Background color” is “Background” (“Choose a color,” “Match the covers,” “Complement the covers”). Ratios are written like “Wide 16:9.”"),
    ("2026-09-25", "出力オプションの「全体枠」「マス枠」「サムネ余白」を「枠とサムネ」の三角で畳めるようにしました（畳んでいても今の設定が下に出ます）。スマホで「大きく見る」を閉じたあと、マスを選ぶと編集欄がずっと下に出ていたのを直しました。サイズを戻してトラックが復帰したら、そう知らせるようにしました。",
     "“Image frame,” “Cell frame” and “Thumbnail fill” in the output options can now be folded under the “Frames and thumbnails” triangle (the current settings still show below it). Fixed the cell editor appearing far down the page on phones after closing “Enlarge.” When you restore the size and tracks come back, you're now told so."),
    ("2026-09-25", "出力オプションの設定を「マス」「文字」「背景と余白」の3つの枠に分け、背景色の細かい設定も枠で囲みました。",
     "The output options are now grouped into three boxes, “Cells,” “Text,” and “Background and spacing,” and the detailed background color settings have a box of their own."),
    ("2026-09-25", "「画像」の「収める」は、画像の比率を変えずに端まで大きくし、余りを画像のふちの色で埋めるようにしました（書き出す画像の比率に合わせます）。",
     "“Fit” under “Image” now enlarges the image to the edges without changing its proportions, and fills the rest with the color of the image's edges (matching the shape of the exported image)."),
    ("2026-09-25", "「画像」で、画像を「収める」か「並べる」（小・中・大）かを選べるようにし、選んだ画像の見本を出しました。「背景を透過」では「黒い字」「白い字」を選べます（白い字のときは見本の地が暗くなります）。",
     "Under “Image”, you can now choose “Fit” or “Tile” (S, M, L), with a preview of the chosen image. “Transparent” now lets you pick “Black text” or “White text” (the preview turns dark for white text)."),
    ("2026-09-25", "同じトラックなら、並べ替えても書き出す画像の曲名リストの組み方（表か詰めた並びか・画像の大きさ・字の大きさ）が変わらないようにしました。「色で並べ替え」をすると組み方ががらりと変わることがありました。",
     "With the same tracks, reordering no longer changes how the track list in the exported image is laid out (table or packed text, image size, text size). Using “Sort by color” could change it completely before."),
    ("2026-09-25", "「ジャケットに近い色」「ジャケットと反対の色」で、ジャケットから取った色の候補を四角で並べ、押して選べるようにしました。「画像」を選ぶと、まずTRACKMENTOのマークの模様が敷かれます（「画像を選ぶ…」で好きな画像に替えられます）。",
     "“Match the covers” and “Contrast the covers” now show the colors taken from your covers as squares you can pick from. Choosing “Image” first lays a pattern of the TRACKMENTO mark (switch to any image with “Choose an image…”)."),
    ("2026-09-25", "共有のURLから並びを開いたとき、開いていた並びに上書きされることがあったのを直しました。いつも新しい並びとして開きます（並びが上限のときは、開かずにお知らせします）。お題の一覧で、今のタイトルに印が付くようにしました。グラデーションの切り替えも軽くしました。",
     "Fixed opening a grid from a share URL sometimes overwriting the grid you had open. It now always opens as a new layout (if you're at the layout limit, it tells you instead). The theme list now marks your current title, and switching gradient options is lighter."),
    ("2026-09-25", "「並び」「お題」のプルダウンを押したときの一覧を、サイトの見た目に合わせた窓で出すようにしました（スマホでは画面の真ん中に出ます）。",
     "The lists for “Layout” and “Theme” now open in a window that matches the site (in the middle of the screen on phones)."),
    ("2026-09-25", "「背景色」に「グラデーション」を足しました。色はジャケットから取るか、自分で2〜4色選べます。「ほかの模様」を押すと、色はそのままで模様だけ変わります。",
     "Added “Gradient” under “Background color”. Take the colors from your covers, or pick 2 to 4 yourself. “Another pattern” changes only the pattern and keeps the colors."),
    ("2026-09-25", "パソコン（とスマホの「PC版の表示」）では、窓の題名バーを掴んで好きな位置に動かせるようにしました。位置はその画面で覚えておき、上のバーの「窓を元に戻す」で元に戻せます。",
     "On computers (and in “Desktop view” on phones), you can now drag a window by its title bar to move it anywhere. The position is remembered on that screen, and “Reset windows” in the top bar puts them back."),
    ("2026-09-25", "「できあがり」の窓をいつも出すようにしました。「更新」で書き出す画像の見本を作り、同じ窓から「トラックを共有」「トラック名をコピー」ができます。並びと設定が変わっていなければ作り直さないので、すぐに出ます。グリッドの下のボタンは「トラックを探す」と「できあがりを見る」になりました。",
     "The result window is now always shown. “Refresh” makes a preview of the exported image, and you can use “Share these tracks” and “Copy track names” from the same window. If nothing changed, the preview appears right away without being made again. The buttons below the grid are now “Find a track” and “Preview”."),
    ("2026-09-25", "端末から上げた画像（手入力のマスや背景の画像）の保存期間を、30日間から90日間に延ばしました。共有の保存期間（30日間）は変わりません。",
     "Images uploaded from your device (for manual entries and backgrounds) are now kept for 90 days instead of 30. Shares are still kept for 30 days."),
    ("2026-09-25", "「マスの間隔」などの設定を変えたときに、画面が一瞬固まっていたのを軽くしました（49マスで約1秒 → 0.1秒ほど）。開いたときに一瞬3×3が出ることがあったのも、あわせて直しました。",
     "Changing settings such as “Gap” no longer freezes the screen for a moment (about 1 second → 0.1 seconds with 49 cells). Also fixed a 3×3 grid that could still flash briefly on opening."),
    ("2026-09-25", "グリッドの下に「できあがりを見る」を付けました。共有する前に、書き出す画像（曲名リストや背景も含めて）をその端末で作って確かめられます。見るだけなので、共有はされません。",
     "Added “Preview” below the grid. Before sharing, you can make the exported image on your device (including the track list and background) and check it. It only shows the image; nothing is shared."),
    ("2026-09-25", "背景の画像は、にぎやかな画像ほど薄く敷き、下に敷く色を文字と反対の明るさに寄せて、曲名が読みやすくなるようにしました。編集画面のグリッドの見本にも背景の画像が出ます。",
     "Background images are now laid more faintly the busier they are, and the color underneath leans away from the text color so track names stay readable. The grid preview in the editor now shows the background image too."),
    ("2026-09-25", "出力オプションのラジオボタンは、幅に収まるだけ横に並べ、折り返すときは段ごとの数をそろえるようにしました。パレットの窓のボタンを小さくし、「カラーコードから作る」「ファイルを選ぶ…」に名前を変えました。",
     "Radio buttons in the output options now sit side by side as far as the width allows, and wrap into rows of even length. Buttons in the palette window are smaller, renamed to “Make from color codes” and “Choose a file…”."),
    ("2026-09-25", "開いたときに、一瞬3×3のグリッドが出てから保存した並びに切り替わっていたのを直しました。スマホで「マスの間隔」のつまみの近くを触ってスクロールしようとすると、動かないことがあったのも直しました。",
     "Fixed a 3×3 grid flashing briefly before your saved grid appeared on opening. On phones, scrolling with a finger near the “Gap” slider no longer gets stuck."),
    ("2026-09-25", "「背景色」に「画像」を足しました。「画像を選ぶ…」で端末の好きな画像を選ぶと、書き出す画像の背景に敷きます。曲名が読みやすいように、画像は半分の濃さにします。",
     "Added “Image” under “Background color”. Choose any image on your device with “Choose an image…” and it becomes the background of the exported image, laid at half strength so the track names stay readable."),
    ("2026-09-25", "スマホでマスを選んだとき、下に出る「選択中のマス」の欄が画面の外に隠れていたら、欄の頭が見えるところまで画面を送るようにしました。",
     "On phones, when you select a cell and the “Selected cell” panel below the grid is off screen, the page now scrolls just enough to show the top of the panel."),
    ("2026-09-25", "書き出す画像・共有ページ・「トラック名をコピー」の番号を、曲の入ったマスだけで1から振り直すようにしました。画像の曲名リストに、空きマスの番号だけの行は出ません。",
     "Numbers in the exported image, on the share page and in “Copy track names” now count only cells with a track, starting from 1. The track list in the image no longer has rows that are just the number of an empty cell."),
    ("2026-09-25", "「トラックを探す」「トラックを共有」以外のボタン（「並びを保存」「色で並べ替え」「端末から画像を選択…」など）を小さくし、「トラックを全て外す」は線で区切って離しました。",
     "Buttons other than “Find a track” and “Share these tracks” (such as “Save layout”, “Sort by color” and “Choose an image from this device…”) are now smaller, and “Remove all tracks” sits apart below a divider."),
    ("2026-09-25", "グリッドの下に小さな「元に戻す」「やり直す」のボタンを付けました。キーボードが無いスマホでも30回まで戻したり、戻したものをやり直したりできます。",
     "Added small “Undo” and “Redo” buttons below the grid. Even on phones without a keyboard, you can go back up to 30 steps and redo what you undid."),
    ("2026-09-25", "「背景色」で、背景の決め方を「色を選ぶ」「ジャケットに近い色」「ジャケットと反対の色」「背景を透過」から選べるようにしました。ジャケットの色は並びを変えると取り直し、「ほかの候補」で別の色にできます。「背景を透過」では、共有の画像は白い地になり、「画像を保存」では背景が透明なPNGになります。",
     "Under “Background color” you can now choose how the background is set: “Choose a color”, “Match the covers”, “Contrast the covers” or “Transparent”. Cover colors are taken again when the grid changes, and “Another color” switches to a different one. With “Transparent”, the shared image gets a white background and “Save image” gives you a PNG with a transparent background."),
    ("2026-09-25", "共有する画像で、曲の入っていないマスを灰色で塗らずに背景の色のままにしました。",
     "In shared images, empty cells are no longer filled with gray; they show the background color."),
    ("2026-09-24", "スマホで、グリッドや「トラックを探す」の画面の右に出るスクロールバーに、上下の三角のボタンを付けました。押すと少しずつ送り、押し続けると続けて送ります。「ナイト」など地の暗い配色では、パソコンのものも含めて三角を明るくして見やすくしました。",
     "On phones, the scroll bars beside the grid and in the “Find a track” sheet now have up and down arrow buttons. Tap to scroll a little; hold to keep scrolling. On dark palettes such as “Night”, the arrows (on computers too) are now light so they are easier to see."),
    ("2026-09-24", "パソコンの画面で、ボタンや見出しなど操作部品の字を一回り大きなドット字にしました。スマホの表示は変わりません。",
     "On computers, buttons, headings and other controls now use a slightly larger pixel font. Nothing changes on phones."),
    ("2026-09-24", "パソコンの画面で、「候補」の窓が右の設定の列に合わせて下まで伸びていたのを、グリッドの下端でそろえるようにしました。",
     "On computers, the “Candidates” window no longer stretches down to match the settings column; it now ends where the grid ends."),
    ("2026-09-24", "スマホでは、ページの右下に「PC版の表示」を足しました。ホーム画面に追加したアプリの表示でも、パソコンと同じ画面に切り替えられます。「スマホ版の表示」で戻せます。",
     "On phones, a “Desktop view” link now sits at the bottom right of the page, so you can switch to the computer layout even when using TRACKMENTO from your home screen. “Mobile view” switches back."),
    ("2026-09-24", "共有画像の曲名リストで、「トラック名の余計な部分を省く」で短くなったトラックがあると、文字が必要以上に小さく組まれることがあったのを直しました。あわせて、フォントに無い字（一部の記号や、タイ文字・ハングルなど）は、どの端末でも画像に描かないようにそろえました。",
     "In the track list on shared images, text could come out smaller than needed when some track names had been shortened by “Trim needless title text”. This is fixed. Characters the font doesn’t have (some symbols, Thai, Hangul and so on) are now left out of the image on every device."),
    ("2026-09-24", "ボタンや見出しなど操作部品の字を、別のドット字（M+ 12）に替えました。英字の上端がそろって見えます。パソコンでは、これまでより一回り小さくなります。",
     "Buttons, headings and other controls now use a different pixel font (M+ 12), so Latin letters line up evenly at the top. On computers they are a size smaller than before."),
    ("2026-09-24", "Androidでホーム画面に追加すると、ほかのアプリの「共有」からTRACKMENTOにURLを送れるようになりました（iPhoneでは使えません）。前からアプリとして入れていた場合は、一度アンインストールして入れ直すと送り先に出ます。",
     "On Android, after adding TRACKMENTO to your home screen, you can send it URLs from other apps’ “Share” menu (not available on iPhone). If you had already installed it as an app, uninstall and reinstall it to see it in the list."),
    ("2026-09-24", "「色で並べ替え」を足しました。ジャケットの主な色で、赤から紫の順に並べ替えます。あとから「元に戻す」で戻せます。",
     "Added “Sort by color”, which orders the covers by their main color, from red to purple. You can undo it."),
    ("2026-09-24", "タイトルの下に「お題」を足しました。見本を選ぶとタイトルが入ります（「私を構成する9曲」は横 × 縦も3 × 3になります）。同じトラックをもう一度入れたときは、そのことをお知らせするようにしました。",
     "Added “Theme” below the title. Picking an example fills in the title (“9 tracks that made me” also sets the grid to 3 × 3). Adding a track that is already in the grid now tells you so."),
    ("2026-09-24", "「みんなのグリッドを探す」の最初の画面に「いろんな切り口」を足しました。「私を構成する〜」以外のテーマで作られたグリッドを、新しいものから8つ並べます。言い回しだけが違う似たテーマは、1つにまとめます。",
     "The first screen of “Find shared grids” now has a “Different themes” list: the eight newest grids built around something other than “songs that make me”. Themes that differ only in wording are shown once."),
    ("2026-09-24", "bilibiliのURLを、また貼れるようにしました。otoDB（音MADなど）かVocaDB（ボカロなど）に登録のある動画だけ、トラック名とサムネイルを取り込めます。bilibiliには問い合わせないため、登録のない動画と短縮URL（b23.tv）は使えません。",
     "You can paste bilibili URLs again. Only videos listed on otoDB (otomad and the like) or VocaDB (Vocaloid and the like) come in, with their titles and thumbnails. Since we never contact bilibili itself, unlisted videos and short URLs (b23.tv) do not work."),
    ("2026-09-24", "「余白」をスライダーから「ふつう」「ひろめ」「たっぷり」の3つから選ぶ形にしました。スライダーは動かしても画像が変わらないことが多かったためです。これまでの見た目は「ふつう」と同じです。",
     "“Margin” is now a choice of “Normal”, “Wide” or “Extra wide” instead of a slider, because moving the slider often left the image unchanged. The previous look is the same as “Normal”."),
    ("2026-09-24", "ボタン以外の操作部品（見出し・チェックボックス・ラジオボタンなど）の文字も、ドット字にそろえました。「比率」の選択肢は「16:9横長」「9:16縦長」に名前を短くし、2列に並べています。",
     "The pixel font used on the buttons now also covers the other controls (headings, checkboxes, radio buttons and so on). In “Ratio”, the options are now called “16:9 wide” and “9:16 tall” and sit in two columns."),
    ("2026-09-24", "SpotifyのURLを貼ったとき、アーティスト名をiTunesで同じトラック名のものから補うようになりました。同じトラック名のアーティストが何人かいるときは、ボタンで選べます。見つからないときは、これまでどおり手で入れてください。",
     "When you paste a Spotify URL, the artist name is now filled in from an iTunes track with the same title. If more than one artist has that title, you can pick one with a button. If none is found, add it yourself as before."),
    ("2026-09-23", "「タイトル」の欄の入力例が、開くたびに変わるようになりました（「雨の日に聴く曲」「文化祭のセトリ」など）。使い方のページにも「こんな使い方も」を足しています。テーマは自由です。好きな切り口で並べてみてください。",
     "The example in the “Title” field now changes each time you open the page (“Songs for rainy days”, “Our school festival setlist” and more). The How to use page also has a new “Other ways to use it” section. Any theme is fine, so arrange tracks from whatever angle you like."),
    ("2026-09-23", "並びを10個まで持てるようになりました。グリッドの上の「並び」のメニューで切り替え、「新しい並び」で増やせます。共有URLを開いたときは、今の並びにトラックが入っていれば、上書きせずに新しい並びとして開きます。",
     "You can now keep up to 10 layouts. Switch between them with the “Layout” menu above the grid, and add one with “New layout”. When you open a share URL and your current layout already has tracks, it opens as a new layout instead of replacing it."),
    ("2026-09-23", "アーティスト名とトラック名の表から、まとめて入れられるようになりました（検索の「トラック名の一覧から」、一度に20行まで）。Excelなどの表も貼れます。逆に「トラック名をコピー」で、並びを「1. アーティスト - トラック名」の文章にしてコピーできます。",
     "You can now add tracks all at once from a table of artist and track names (“From a list of track names” under Search, up to 20 rows at a time). You can also paste from a spreadsheet such as Excel. In the other direction, “Copy track names” copies the layout as text in the form “1. Artist - Track”."),
    ("2026-09-23", "キーボードでも並べ替えられるようになりました。Tabキーでグリッドに入り、矢印キーでマスを移ります。Returnキーかスペースキーでマスを選び、Option（Alt）＋矢印キーで隣のマスと入れ替えます。",
     "You can now rearrange with the keyboard. Press Tab to reach the grid and move between cells with the arrow keys. Return or Space selects a cell, and Option (Alt) + an arrow key swaps the track with the neighboring cell."),
    ("2026-09-23", "共有ページの画像に、題名と先頭10トラックの曲名を代替テキストとして付けました。読み上げを使っているときや画像が表示されないときも、何の並びか分かります。",
     "The image on a share page now has alt text with its title and the first 10 track names, so screen reader users, or anyone whose image fails to load, can tell what the grid contains."),
    ("2026-09-23", "トラックを外す・入れ替える・動かすなどの操作を、Ctrl+Z（Macは ⌘Z）で1つずつ戻せるようになりました（30回まで）。Ctrl+Shift+Zでやり直せます。スマホでは、操作のあとに出る「元に戻す」を押すと戻ります。",
     "You can now undo removing, swapping and moving tracks one step at a time with Ctrl+Z (⌘Z on a Mac), up to 30 steps. Ctrl+Shift+Z redoes. On a phone, press “Undo” in the message that appears after each change."),
    ("2026-09-23", "確認の窓とパレットの窓がEscで閉じるようになりました。確認の窓では「やめる」が太い枠で囲まれ、Returnキーで押せます。「横 × 縦」の欄には上下の小さな矢印を付け、押し続けると続けて増減します。",
     "The confirmation and palette windows now close with Esc. In the confirmation window, “Cancel” has a thick outline and can be pressed with Return. The “columns × rows” fields now have small up and down arrows; hold one down to keep counting."),
    ("2026-09-23", "画面の言葉を見直しました。「曲」は「トラック」にそろえ（「トラックリスト」「トラックを探す」など）、「マスを全部外す」は「トラックを全て外す」、比率の「設定なし」は「自由」になりました。ファイルを選ぶ窓が開くボタンには「…」を付けています。",
     "We reviewed the wording on screen. In Japanese, “曲” is now “トラック” everywhere, “Clear all cells” is now “Remove all tracks”, and buttons that open a file picker now end with “…”."),
    ("2026-09-23", "共有ページの左上の「TRACKMENTO」を押すと、編集画面に戻れるようになりました。",
     "Tapping “TRACKMENTO” at the top left of a share page now takes you back to the editor."),
    ("2026-09-22", "スライダーとスクロールバーのつまみを描き直し、スマホで枠線がずれたり縞の太さがそろわなかったりしたのを直しました。縦と横のスクロールバーが交わる角は、斜め線をやめて無地にしています。",
     "Slider and scrollbar thumbs are redrawn, so on phones their outlines no longer shift and their grip lines keep an even thickness. The corner where the two scrollbars meet is now plain, without diagonal lines."),
    ("2026-09-22", "共有ページの下に「問題のある内容を報告する」を置きました。メモや画像に問題があるときは、共有IDを添えてお知らせください。",
     "Share pages now have a “Report inappropriate content” link at the bottom. If a note or image is a problem, let us know with the share ID."),
    ("2026-09-22", "マスを選ぶと、その曲に「メモ」を書けるようになりました（選んだ理由など。200字・3行まで）。メモは共有ページの曲名リストに出ます。書き出す画像には入りません。",
     "When you select a cell, you can now write a “Note” for that track (why you picked it, for example; up to 200 characters and 3 lines). Notes appear in the track list on the share page, not in the exported image."),
    ("2026-09-22", "マスが縦1列の並びで、曲名が2行に折れると次の曲の名前に重なることがあったのを直しました。曲と曲のあいだも少し広げています。",
     "In a single-column grid, a track title that wrapped onto two lines could overlap the next track. Fixed, and there is a little more space between tracks."),
    ("2026-09-22", "検索のソース・比率・マスの形・サムネの入れ方・曲名リストを、1つだけ選ぶラジオボタンにしました。ソースは同時に1つだけ選ぶ形になります。",
     "Search source, ratio, cell shape, thumbnail fit and track list are now radio buttons where you pick one. You now search one source at a time."),
    ("2026-09-22", "検索の候補やURLから曲を入れたとき、「〇番に…を入れました」と出るのにマスが空のままになることがあったのを直しました。",
     "Fixed a cell sometimes staying empty after adding a track from search results or a URL, even though the message said the track was added."),
    ("2026-09-22", "一部の端末で「トラックを共有」したとき、otoDBから入れた曲のサムネイルが画像に出ないことがあったのを直しました。",
     "Fixed otoDB thumbnails sometimes missing from the image when using “Share track” on some devices."),
    ("2026-09-21", "正方形のマスでも「ぼかして埋める」を選べるようにしました。動画のサムネイルを、左右を切らずに入れられます。マスごとの設定は「このマスのサムネの入れ方」に名前を変えました。",
     "“Blur to fill” now works with square cells too, so video thumbnails go in without their sides cut off. The per-cell setting is now called “How this thumbnail fits”."),
    ("2026-09-21", "「元の投稿を探す」でotoDBも引くようにしました。動画がotoDBに登録された作品なら、転載でも作品の作者がアーティスト名の候補に出ます。",
     "“Find the original post” now also checks otoDB. If the video belongs to a work registered on otoDB, the work’s creator appears as an artist name suggestion, even for reuploads."),
    ("2026-09-21", "YouTubeの転載動画を入れたとき、概要欄に元の動画が書かれていれば、元の投稿者をアーティスト名の候補に出すようにしました。マスを選ぶと出ます。「元の投稿を探す」でニコニコ動画の同じ題の古い投稿も探せます。",
     "When you add a reposted YouTube video whose description names the original, the original uploader now appears as an artist name suggestion when you select the cell. “Find the original post” also looks for older posts with the same title on niconico."),
    ("2026-09-21", "「マスを全部外す」を説明文の下に移しました。ほかのボタンと離れ、続けて押したときに当たりにくくなります。",
     "Moved “Clear all cells” below the notes, away from the other buttons, so it is harder to hit by accident."),
    ("2026-09-21", "マスの形に「横長16:9」を選べるようにしました。YouTubeやニコニコ動画のサムネイルが、左右を切られずに並びます。正方形のジャケットが混ざるときは「サムネの入れ方」で選べます（マスごとにも変えられます）。",
     "You can now set the cell shape to “Wide 16:9”, so YouTube and niconico thumbnails are no longer cut off at the sides. When square covers are mixed in, “How thumbnails fit” lets you choose, and you can also change it for a single cell."),
    ("2026-09-21", "曲名から「【東方Vocal】」「- Topic」のような、曲名ではない部分を外して出すようにしました。曲が多い並びでジャケットが大きく出ます。書き出しオプションの「蛇足な曲名を除外する」で切れます。「全曲名を短縮する」を押すと、曲名そのものを短くできます。",
     "Titles now leave out parts that are not the song name, such as “【東方Vocal】” or “- Topic”. Covers come out larger in grids with many tracks. You can turn it off with “Trim needless title text” in the output options, and “Shorten all titles” rewrites the stored titles."),
    ("2026-09-21", "「出力サイズ」に、実際にできる画像の大きさを出すようにしました。これまでは大きめの数字が出ていて、保存した画像と食い違っていました。",
     "“Output size” now shows the size of the image you actually get. It used to show a larger number that did not match the saved image."),
    ("2026-09-21", "曲が多いときの曲名リストが、文章のようにつながって見えることがあったのを直しました。曲が1つずつ行に分かれて並びます。",
     "Fixed the track list running together like a paragraph when there were many tracks. Each track now sits on its own line."),
    ("2026-09-21", "VocaDBで見つけた曲を覚えておく期間を2週間に伸ばしました。一度誰かが調べた曲は、次からすぐ出ます。",
     "Tracks found on VocaDB are now remembered for two weeks. Once someone has looked a track up, it appears right away next time."),
    ("2026-09-21", "otoDBが一時的に応答しないときに、一度だけ自動で引き直すようにしました。検索結果から音MADが抜け落ちにくくなります。",
     "When otoDB is temporarily unavailable, we now retry once automatically, so otoDB results are less likely to be missing."),
    ("2026-09-20", "ページの読み込みを軽くしました。初めて開くときにダウンロードする量が、これまでの4分の1ほどになります。",
     "The page is now lighter to load. Opening it for the first time downloads about a quarter of what it used to."),
    ("2026-09-20", "共有画像に使う文字を、曲を並べている間に先に読み込むようにしました。回線が遅いところで「トラックを共有」を押してからの待ち時間が短くなり、画像の作成に失敗しにくくなります。",
     "The fonts used in the shared image are now fetched while you arrange your tracks. On a slow connection, there is less waiting after you press “Share tracks”, and the image is less likely to fail."),
    ("2026-09-20", "YouTubeの再生リストを、URLを1本貼るだけでまとめて読み込めるようにしました（最大500曲）。",
     "A YouTube playlist can now be loaded all at once by pasting a single URL (up to 500 tracks)."),
    ("2026-09-20", "手入力で曲を追加するとき、リンク先のURLも入れられるようにしました。共有ページの曲名から、そのページへ飛べるようになります。",
     "When you add a track by hand, you can now give it a link URL as well, so the track name on the shared page links to that page."),
    ("2026-09-20", "各サービスの利用規約に合わせて、URL貼り付けの対応範囲を見直しました。bilibiliの対応を終了し、SoundCloudのセットとSpotifyのプレイリストは一括読み込みを取りやめました（曲ごとのURLは引き続き使えます）。Spotifyは曲名とジャケットのみを取得するため、アーティスト名は手入力で補ってください。",
     "We reviewed which URLs we support so that we follow each service's terms. bilibili is no longer supported, and SoundCloud sets and Spotify playlists can no longer be loaded all at once (a URL for a single track still works). Spotify now gives only the title and the cover, so please add the artist name yourself."),
    ("2026-09-20", "画面のいちばん下の「ソース」の名前から、それぞれの取得元（iTunes・MusicBrainz・otoDB・VocaDB）のサイトへ飛べるようにしました。",
     "The source names at the bottom of the page now link to each source's site (iTunes, MusicBrainz, otoDB, VocaDB)."),
    ("2026-09-20", "「URLから」の欄が、貼ったURLの本数に合わせて縦に伸びるようにしました（8行ぶんまで）。まとめて貼ったときに全部入ったか見えます。",
     "The “From a URL” box now grows with the URLs you paste (up to eight lines), so you can see them all."),
    ("2026-09-20", "曲名リストを文章のように流し込むとき、名前の最後の1〜2字だけが次の行へこぼれないようにしました（「アイリッシ／ュ」のような折れ方）。",
     "When the track list flows like a paragraph, the last one or two letters of a name no longer spill onto the next line."),
    ("2026-09-20", "横一列の並び（32×1など）で、曲名リストを並びの下に1曲1行の表で並べるようにしました。",
     "For single-row grids (like 32×1), the track list now appears below the row as a one-line-per-track table."),
    ("2026-09-20", "「大きく見る」で、2本指（パソコンはCtrl＋ホイール）でマスの大きさを変えられるようにしました。並びの形ごとに大きさを覚えます。",
     "In “Enlarge”, you can now pinch (or Ctrl + scroll on a computer) to resize the cells. The size is remembered for each grid shape."),
    ("2026-09-20", "1列の並び（1×32など）で、曲名をジャケットの真横に1曲ずつ並べ、アーティスト名を右端にそろえるようにしました。16:9のように横長の比率では、曲名リストを1曲1行の表にします。",
     "For single-column grids (like 1×32), track names now sit beside each cover, one per line, with artists aligned to the right. In wide ratios such as 16:9, the list becomes a one-line-per-track table."),
    ("2026-09-20", "「大きく見る」の表示を直しました。並びの右側に余白が出ることと、縦に長い並び（1×32など）でマスが大きくなりすぎることがありました。",
     "Fixed two things in “Enlarge”: a gap that appeared to the right of the grid, and cells growing too large in tall grids such as 1×32."),
    ("2026-09-20", "マスの数や余白などを変えたときに画面がもたつくのを直しました。",
     "Changing the grid size, margins and similar settings no longer makes the page stutter."),
    ("2026-09-20", "「大きく見る」で、行が少なく列が多い並びのマスを大きく表示するようにしました。",
     "“Enlarge” now shows bigger cells for grids with few rows and many columns."),
    ("2026-09-19", "お問い合わせフォームを設けました。ご質問・不具合のご報告・ご要望・共有データの削除依頼は、「運営者・お問い合わせ」ページのフォームからお送りいただけます。",
     "Added a contact form. You can send questions, bug reports, requests and requests to delete shared data from the form on the “About & contact” page."),
    ("2026-09-19", "パレットをファイルに保存し、ファイルから読み込めるようにしました（パレットの窓の「保存」と「ファイルから読み込む」）。",
     "Palettes can now be saved to a file and loaded from one (“Save” and “Load from a file” in the palette window)."),
    ("2026-09-19", "比率を「なし」にして曲名をマスの横に並べたとき、タイトルを画像の左上ではなく曲名リストの上に置くようにしました。",
     "With the ratio set to “none” and track names beside each row, the title now sits above the track list instead of at the top left."),
    ("2026-09-19", "ロゴの「M」が「H」に見えやすかったため、字の形を変えました。あわせてロゴの下線のデザインを少し変えています。",
     "The “M” in the logo was easy to mistake for an “H”, so its shape has been changed. The line under the logo has a slightly new look too."),
    ("2026-09-19", "曲名リストをグリッドの横に並べるとき、リストの下端がジャケットの下辺とそろうよう、行の間隔を調整しました。",
     "When the track list sits beside the grid, its line spacing is now adjusted so the list ends level with the bottom of the covers."),
    ("2026-09-19", "共有のアップロードが終わる直前に、回線が遅い環境で途中で打ち切られることがあったため、待ち時間を延ばしました。",
     "On slow connections, sharing could be cut off just before the upload finished. It now waits longer."),
    ("2026-09-19", "Wi-Fiなどの環境によって新しいアドレス（trackmento.com）につながらない場合は、旧アドレスのまま使い続けられるようにしました。",
     "If the new address (trackmento.com) can’t be reached on your network, such as some Wi-Fi connections, you can now keep using the old address."),
    ("2026-09-19", "スマートフォンでの共有画像の容量を最適化し、アップロードにかかる時間を約3割短縮しました（X等のSNSでの見た目はほぼ変わりません）。",
     "Share images made on phones are now smaller, cutting upload time by about 30% (they look almost the same on X and other social media)."),
    ("2026-09-19", "ニコニコ動画で投稿者名が取得できない曲（退会・非公開・転載動画など）について、VocaDBのデータから作者名を自動で補うようにしました。",
     "For Niconico videos whose uploader name is unavailable (deleted or private accounts, re-uploads and so on), the producer name is now filled in automatically from VocaDB."),
    ("2026-09-19", "VocaDBの作者名からレーベルやチャンネル等の表記を除外し、「kz feat. 初音ミク」のようにすっきりとしたアーティスト名で表示するようにしました。",
     "VocaDB artist names no longer include labels or channels, so they read cleanly, e.g. “kz feat. Hatsune Miku”."),
    ("2026-09-19", "曲名とアーティスト名を1行で並べるとき、アーティスト名だけが不自然に次行へ改行されないようレイアウトを調整しました。",
     "When a track’s title and artist share one line, the artist no longer drops awkwardly onto the next line."),
    ("2026-09-19", "VocaDBの検索処理を改善し、アクセス集中時の時間切れ（タイムアウト）が起きにくくなるようにしました。また、一度検索された曲は一時保存（キャッシュ）により次回以降すばやく表示されるようにしました。",
     "VocaDB searches are now less likely to time out when traffic is heavy, and songs that have been searched once come up quickly afterwards thanks to caching."),
    ("2026-09-19", "更新情報ページ（本ページ）を公開しました。",
     "Published this Updates page."),
    ("2026-09-18", "独自ドメイン（trackmento.com）へ移転しました。旧アドレスからアクセスした場合でも、作成中の配置を引き継いで自動転送されます。",
     "TRACKMENTO moved to its own domain, trackmento.com. Opening the old address forwards you automatically and brings your grid along."),
    ("2026-09-18", "曲名リストの表示形式を「横に並べる／マスに重ねる／表示しない」の3通りから選べるようにしました。「マスに重ねる」を選ぶと、ジャケットの下部に白文字で曲情報が表示されます。",
     "The track list can now be shown three ways: “Beside the grid”, “On the covers” or “Hidden”. “On the covers” puts the track info in white text along the bottom of each cover."),
    ("2026-09-18", "曲数が少ないときは、曲名とアーティスト名を1行に並べてアーティスト名を右端に揃えるレイアウトを追加しました。余白を減らし、文字が大きく見やすくなります。",
     "With fewer tracks, the title and artist now sit on one line with the artist aligned to the right, leaving less empty space and making the text larger and easier to read."),
    ("2026-09-18", "使い方ガイド、プライバシーポリシー、運営者情報の各ページを公開しました。",
     "Published the How to use, Privacy policy and About pages."),
    ("2026-09-17", "英語表示の場合、iTunesの曲名・アーティスト名をUSストアの英語表記で取得・表示するようにしました（例：「マリーゴールド / あいみょん」→「Marigold / Aimyon」）。",
     "In the English interface, iTunes titles and artists are shown as listed on the US store (e.g. “Marigold / Aimyon”)."),
    ("2026-09-17", "「マスを全部外す」を押した際、誤操作を防ぐ確認ダイアログを表示するようにしました。外してしまった後も「元に戻す」で復元できます。",
     "“Clear all cells” now asks for confirmation first, and you can still bring everything back with “Undo” afterwards."),
    ("2026-09-17", "曲名リストの描画を見直し、画像の縦幅を最大限使って文字を大きく配置するようにしました。",
     "The track list now uses the full height of the image so the text can be larger."),
    ("2026-09-16", "ボカロ曲データベース「VocaDB」からの楽曲検索に対応しました。サブスク未配信の楽曲も検索でき、原曲が上位にヒットしやすくなっています。",
     "You can now search VocaDB, the Vocaloid song database. It finds songs that aren’t on streaming services, with original songs ranked near the top."),
    ("2026-09-16", "「みんなのグリッド」機能を追加しました。共有時に許可のチェックを入れたグリッドのみ、曲名やアーティスト名から他のユーザーが閲覧・検索できます。",
     "Added “Everyone’s grids”. Only grids you tick to list when sharing can be found and viewed by others, by track or artist."),
    ("2026-09-16", "「大きく見る（全画面表示）」機能を追加しました。マス数が多い配置や細長いレイアウトでも、画面いっぱいに広げて快適に並べ替えられます。",
     "Added “Enlarge” (full screen). Grids with many cells or long, narrow layouts can be opened to fill the screen for easier rearranging."),
    ("2026-09-16", "BandcampのアルバムURLを貼り付けると、収録曲を各マスに一括で追加できるようになりました。",
     "Pasting a Bandcamp album URL now adds each of its tracks to the grid in one go."),
    ("2026-09-16", "カラーパレットを8色1組で管理できるようにし、画面全体の背景色ごと切り替えられるようにしました。暗い配色の「ナイト」も選べます。",
     "Color palettes now come in sets of eight and switch the background of the whole interface too, including the dark “Night” palette."),
    ("2026-09-16", "画像共有時に、アップロードの進捗状況（プログレスバー）を表示するようにしました。途中でキャンセルすることも可能です。",
     "Sharing now shows an upload progress bar, and you can cancel partway through."),
    ("2026-09-16", "「マスを全部外す」ボタンを誤タップしにくい位置へ移動し、実行後も「元に戻す」で復元できるようにしました。",
     "Moved “Clear all cells” to a spot that’s harder to tap by mistake, and made it possible to undo."),
    ("2026-09-16", "長い曲名の自動折り返しを最大3行までに拡張し、文字が途中で省略（…）されにくくしました。",
     "Long titles now wrap onto up to three lines, so they are cut off with “…” less often."),
    ("2026-09-16", "1〜3列の並びでは、曲名リストを各マスの真横に同じ並び順で配置するようにしました。どのジャケットがどの曲か一目で視線移動できます。",
     "In grids one to three cells wide, each title now sits right beside its cell in the same order, so it’s easy to see which cover is which song."),
    ("2026-09-16", "完成画像のプレビューと保存を端末内（ローカル）で直接処理するように改善しました。通信状態が不安定な環境でも保存に失敗しにくくなります。",
     "The finished image is now previewed and saved directly on your device, so saving is less likely to fail on an unstable connection."),
    ("2026-09-15", "カラーパレット機能を追加しました。好みのパレットを自作でき、カラーコードをコピーして他の人と共有することも可能です。",
     "Added color palettes. You can make your own and share it by copying its color codes."),
    ("2026-09-15", "共有ページの曲名から、各配信元（YouTube、ニコニコ動画、Bandcampなど）の元ページへ直接リンクで飛べるようにしました。",
     "Track titles on share pages now link to their original pages (YouTube, Niconico, Bandcamp and so on)."),
    ("2026-09-15", "共有画像および共有ページの保存期間を、7日間から30日間に延長しました。",
     "Share images and share pages are now kept for 30 days instead of 7."),
    ("2026-09-15", "曲名リストを「曲名＋アーティスト名」の2行組みレイアウトに対応させました。曲数が多い場合は自動で列数を増やし、文字サイズを大きく保ちます。",
     "The track list now shows the title and artist on two lines. With many tracks it adds columns automatically to keep the text large."),
    ("2026-09-15", "正方形に近い比率で曲数が多い場合、曲名リストをグリッドの周りに回り込ませることで、ジャケット画像をできるだけ大きく表示できるようにしました。",
     "For near-square ratios with many tracks, the track list now wraps around the grid so the covers can be as large as possible."),
    ("2026-09-15", "1×8や32×1などの極端に細長いレイアウトでも、マスと曲名がきれいに収まるよう表示を最適化しました。",
     "Very long, narrow layouts such as 1×8 or 32×1 now fit the cells and titles neatly."),
    ("2026-09-15", "URLの末尾に「?lang=en」「?lang=ja」を付けることで、表示言語を直接指定できるようにしました。",
     "Adding “?lang=en” or “?lang=ja” to a URL now sets the display language."),
    ("2026-09-15", "スマートフォンでの誤操作を防ぐため、スライダー（余白・マスの間隔・色調など）はつまみを正しくドラッグした時のみ動くように改善しました。",
     "To prevent accidental changes on phones, sliders (margin, cell spacing, color and so on) now move only when you drag the handle."),
    ("2026-09-14", "長い曲名が2行に折り返されるよう調整し、続くアーティスト名が見切れたり消えたりしないようにしました。",
     "Long titles now wrap onto two lines so the artist name that follows is no longer cut off or lost."),
    ("2026-09-14", "曲数が多い場合、曲名リストを文章のように連続して流し込み、画像内に無駄なく収めるレイアウトを追加しました。",
     "With many tracks, the track list can now flow continuously like running text to fit neatly in the image."),
    ("2026-09-13", "プレイリストURLの一括読み込みに対応しました（ニコニコ動画のマイリスト、SoundCloud、bilibili、Spotify、Bandcamp、YouTubeに対応、最大500曲まで）。",
     "You can now load a whole playlist from its URL (Niconico mylists, SoundCloud, bilibili, Spotify, Bandcamp and YouTube; up to 500 tracks)."),
    ("2026-09-13", "プレイリスト内の削除済み動画について、otoDB（音MADデータベース）の情報をもとに正式なタイトル・サムネイルを自動復元・補完するようにしました。",
     "Deleted videos in a playlist now get their proper title and thumbnail restored automatically from otoDB, the otomad database."),
    ("2026-09-13", "「URLを貼る」に、改行区切りで複数のURLをまとめて貼り付けて一括登録できるようにしました。",
     "“Paste a page URL” now accepts several URLs at once, one per line."),
    ("2026-09-13", "Apple MusicのURL（楽曲・アルバム・プレイリスト）に対応しました。",
     "Added support for Apple Music URLs (songs, albums and playlists)."),
    ("2026-09-13", "グリッドの上限を256マスに拡大し、16×16や自由な縦長・横長の配置を作れるようにしました。",
     "Grids can now have up to 256 cells, so you can make 16×16 or any tall or wide layout."),
    ("2026-09-13", "画面右上のボタンから英語表示への切り替えに対応しました。共有ページもアクセスした人のブラウザ言語に合わせて表示されます。",
     "The interface can now be switched to English with the button at the top right. Share pages follow the viewer’s browser language."),
    ("2026-09-11", "共有画像の生成処理をお使いの端末（ブラウザ側）で行うようにし、アクセス集中時でも画像生成が止まりにくくなるようにしました。",
     "Share images are now made on your device (in the browser), so making them is less likely to stall when traffic is heavy."),
    ("2026-09-11", "画像の既定比率をX（旧Twitter）に適した「16:9」に変更しました。Instagram投稿向けの「4:5」も選択可能です。",
     "The default image ratio is now 16:9, which suits X (formerly Twitter). 4:5 for Instagram posts is also available."),
    ("2026-09-11", "カスタムカラー設定に、色相・彩度・明度を微調整できるスライダーを追加しました。",
     "Custom colors now have hue, saturation and brightness sliders for fine-tuning."),
    ("2026-09-11", "共有ページ上に、ページの有効期限（掲載終了予定日）を表示するようにしました。",
     "Share pages now show when they will expire."),
    ("2026-09-09", "TRACKMENTOを一般公開しました。iTunes、MusicBrainz、Discogs、otoDBからの楽曲検索に加え、Bandcamp、SoundCloud、YouTube、ニコニコ動画、bilibili、SpotifyのURL貼り付けに対応しました。ジャケットが無い曲は手動で画像をアップロードして設定できます。",
     "TRACKMENTO launched. Search iTunes, MusicBrainz, Discogs and otoDB, or paste URLs from Bandcamp, SoundCloud, YouTube, Niconico, bilibili and Spotify. For tracks without a cover, you can upload an image yourself."),
]
_MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
           "November", "December")


def _date_label(date: str, lang: str) -> str:
    y, m, d = (int(x) for x in date.split("-"))
    return f"{_MONTHS[m - 1]} {d}, {y}" if lang == "en" else f"{y}年{m}月{d}日"


def _updates(lang: str, days: int) -> str:
    en = lang == "en"
    rows: list[str] = []
    last = None
    for date, ja, e in CHANGES:
        if date != last:
            if last is not None:
                rows.append("</ul>")
            rows.append(f"<h3>{_date_label(date, lang)}</h3><ul>")
            last = date
        rows.append(f"<li>{html.escape(e if en else ja)}</li>")
    if last is not None:
        rows.append("</ul>")
    changes = "\n".join(rows)
    if en:
        return f"""
<p>A list of new features, improvements and other changes to TRACKMENTO, along with problems we currently know about. We update it whenever we fix or release something.</p>
<h2>Recent changes</h2>
{changes}
<h2>Known problems</h2>
<ul>
<li><b>Old Niconico videos:</b> the source only has low-resolution images, so their covers may look blurry.</li>
<li><b>Covers of deleted videos:</b> deleted videos that aren’t registered on otoDB can’t have their thumbnail or other details restored.</li>
<li><b>Special characters:</b> titles with some unusual symbols (such as ◈) may be placed slightly differently in the image depending on your device and fonts.</li>
<li><b>In-app browsers:</b> in the browsers built into X, LINE and similar apps, sharing may be slow or fail. Reopening the page in a regular browser such as Safari or Chrome is more reliable.</li>
</ul>
<h2>If something doesn’t work</h2>
<ul>
<li><b>The page won’t open:</b> switch between Wi-Fi and mobile data, or try another browser. School or work networks may temporarily block newly registered domains with security filters.</li>
<li><b>Sharing takes a long time:</b> upload speed depends on your connection. Please try somewhere with good reception.</li>
<li><b>Still not solved:</b> please tell us through the <a href="{CONTACT_FORM}" rel="noopener noreferrer" target="_blank">contact form</a>, with the date and time, your device and browser, and what you were doing.</li>
</ul>
"""
    return f"""
<p>TRACKMENTOの機能追加・改善などの変更点や、現在確認されている不具合をまとめています。修正やアップデートを実施した際に随時更新します。</p>
<h2>最近の変更</h2>
{changes}
<h2>確認されている不具合</h2>
<ul>
<li><b>古いニコニコ動画の画質：</b>配信元の仕様により低解像度の画像しか存在しないため、サムネイルが粗く表示される場合があります。</li>
<li><b>削除済み動画のサムネイル：</b>otoDBに登録のない削除済み動画は、サムネイル等の情報を復元できません。</li>
<li><b>特殊文字による表示のズレ：</b>一部の特殊な記号（◈ など）を含むトラック名は、ご利用の端末やフォント環境によって画像内の文字位置がわずかにずれることがあります。</li>
<li><b>アプリ内ブラウザでの動作：</b>XやLINEなどのアプリ内ブラウザで開いている場合、画像の共有が遅くなったり失敗したりすることがあります。SafariやChromeなどの標準ブラウザで開き直すと安定しやすくなります。</li>
</ul>
<h2>うまくいかないとき</h2>
<ul>
<li><b>ページが開けない場合：</b>Wi-Fiとモバイル回線を切り替えるか、別のブラウザでお試しください。学校や職場のネットワークでは、新設ドメインがセキュリティフィルターによって一時的に制限されている場合があります。</li>
<li><b>共有に時間がかかる場合：</b>画像の送信速度はお使いの通信回線に左右されます。電波状況の良い場所でお試しください。</li>
<li><b>それでも解決しない場合：</b><a href="{CONTACT_FORM}" rel="noopener noreferrer" target="_blank">お問い合わせフォーム</a>より、発生した日時・ご利用環境・具体的な操作内容を添えてお知らせください。</li>
</ul>
"""


def _howto(lang: str, days: int) -> str:
    """使い方の動画。題（summary）を押したときだけ動画を読む（preload="none"。開くと下の数行が流す）。
    まだR2に上げていない動画の問いは出さない（backend/howto.py）"""
    keys = howto.videos()
    try:
        st = storage.get_storage()
        url = {i: st.public_url(k) for i, k in keys.items()}
    except Exception:
        url = {}
    en = lang == "en"
    out = ["<p>Press a question to play a short video of that feature. "
           "The tracks and covers in the videos are made up for the demonstration.</p>" if en else
           "<p>知りたいことの題を押すと、その操作の数秒の動画が流れます。"
           "動画の中のトラックとジャケットは、説明のための架空のものです。</p>"]
    for ja_h, en_h, qs in howto.SECTIONS:
        items = []
        for vid, jq, ja, eq, ea in qs:
            if not url.get(vid):
                continue
            q, a = (eq, ea) if en else (jq, ja)
            a = a.replace("{days}", str(days))
            items.append(f'<details class="clip" id="{vid}"><summary>{html.escape(q)}</summary><div class="clip-body">'
                         f'<p>{html.escape(a)}</p>'
                         f'<video src="{html.escape(url[vid])}" width="1280" height="720" preload="none" controls muted loop playsinline></video>'
                         f'</div></details>')
        if items:
            out.append(f'<h2>{html.escape(en_h if en else ja_h)}</h2>\n<div class="clips">' + "\n".join(items) + "</div>")
    if len(out) == 1:
        out.append("<p>Videos are being prepared.</p>" if en else "<p>動画は準備中です。</p>")
    return "\n".join(out)



def _articles(lang: str, days: int) -> str:
    """コラムの一覧（backend/articles.py）。記事は日本語だけなので、英語の画面ではそう断る"""
    en = lang == "en"
    out = ["<p>Articles that dig deeper into ways to use TRACKMENTO. They are currently available in Japanese only.</p>" if en else
           "<p>TRACKMENTOの使い方を、もう一歩踏み込んで紹介するコラムです。</p>"]
    items = [f'<dt><a href="/articles/{a["slug"]}">{html.escape(a["title"])}</a></dt>'
             f'<dd>{_date_label(a["date"], lang)}・{html.escape(a["description"])}</dd>' for a in articles.ARTICLES]
    out.append('<dl class="articles" lang="ja">' + "\n".join(items) + "</dl>")
    return "\n".join(out)


BODIES = {"guide": _guide, "howto": _howto, "articles": _articles, "privacy": _privacy, "terms": _terms, "about": _about, "updates": _updates}

_JA_BREAK = re.compile(r"(?<=[^\x00-\x7f>])\n(?=[^\x00-\x7f<])")


def _updated_of(lang: str) -> str:
    """更新情報のページの「最終更新」は、いちばん新しい変更の日付"""
    label = _date_label(CHANGES[0][0], lang)
    return f"Last updated: {label}" if lang == "en" else f"最終更新: {label}"


def body_of(kind: str, lang: str) -> str:
    """ページの本文。**日本語の字と字のあいだの改行は詰める**（ソースの折り返しが、表示では余計な空白になる）"""
    b = BODIES[kind](lang, share_retention_days())
    return _JA_BREAK.sub("", b) if lang == "ja" else b


def _card_meta(base: str, title: str, url: str, description: str | None = None, og_type: str = "website") -> str:
    """Xなどのリンクカード用のメタ（og: / twitter:）。画像はトップと同じ /og.png（1200×630）。
    descriptionが無いページ（題名だけの文章ページ）ではog:descriptionを出さない（題名の繰り返しになるため）。
    文章のページには長らくこれが無く、コラムを貼ってもカードが出なかった（2026-11-08）"""
    b = base.rstrip("/")
    desc = f'<meta property="og:description" content="{html.escape(description)}">' if description else ""
    return (f'<meta property="og:type" content="{og_type}"><meta property="og:site_name" content="TRACKMENTO">'
            f'<meta property="og:title" content="{html.escape(title)}">{desc}'
            f'<meta property="og:url" content="{url}"><meta property="og:image" content="{b}{OG_IMAGE}">'
            f'<meta name="twitter:card" content="summary_large_image"><meta name="twitter:image" content="{b}{OG_IMAGE}">')


def page_html(kind: str, base: str, app_url: str | None = None, lang: str = "ja", nonce: str = "") -> str:
    lang = lang if lang in ("ja", "en") else "ja"
    title = TITLES[kind][lang]
    other = "en" if lang == "ja" else "ja"
    b = base.rstrip("/")
    q = "?lang=en" if lang == "en" else ""
    head = (f'<link rel="canonical" href="{b}/{kind}{q}">\n'
            f'<link rel="alternate" hreflang="ja" href="{b}/{kind}"><link rel="alternate" hreflang="en" href="{b}/{kind}?lang=en">\n'
            + _card_meta(b, title, f"{b}/{kind}{q}"))
    meta = (f"{_updated_of(lang) if kind == 'updates' else UPDATED[lang]}・ "
            f"<a href=\"/{kind}{'?lang=' + other if other == 'en' else ''}\">{'English' if other == 'en' else '日本語'}</a>")
    js = _HOWTO_JS.format(nonce=nonce) if kind == "howto" else ""
    return _frame(lang, title, f"{html.escape(title)} — TRACKMENTO", head, body_of(kind, lang), meta, base, app_url, js, here=kind)


def article_html(slug: str, base: str, app_url: str | None = None, lang: str = "ja") -> str | None:
    """コラム1本（/articles/<slug>）。無い名前ならNone。本文は日本語だけなので、ページは常に日本語で組む。
    下の案内のリンクだけ、英語の画面から来た人には英語のまま出す"""
    a = articles.BY_SLUG.get(slug)
    if a is None:
        return None
    lang = lang if lang in ("ja", "en") else "ja"
    b = base.rstrip("/")
    url = f"{b}/articles/{slug}"
    # Xなどのリンクカード。画像はトップと同じ /og.png（記事ごとの画像は作らない）。題と説明は記事のもの
    head = f'<link rel="canonical" href="{url}">\n' + _card_meta(b, a["title"], url, a["description"], "article")
    meta = f'{_date_label(a["date"], "ja")}・Tobokegao・ <a href="/articles{"?lang=en" if lang == "en" else ""}">{html.escape(NAV[lang][3])}</a>'
    body = _JA_BREAK.sub("", a["body"])
    return _frame("ja", a["title"], a["description"], head, body, meta, base, app_url, "", nav_lang=lang)


def _frame(lang: str, title: str, description: str, head: str, body: str, meta: str, base: str,
           app_url: str | None, js: str, nav_lang: str | None = None, here: str | None = None) -> str:
    """文章のページの枠（見出し・本文・日付の行・下の案内）。nav_langは下の案内の言語（既定はページと同じ）。
    hereは今いるページ（guideなど）。下の案内でそこだけリンクを外して太字にする"""
    app_url = (app_url or base).rstrip("/")
    nav_lang = nav_lang or lang
    q = "?lang=en" if nav_lang == "en" else ""
    back, *names = NAV[nav_lang]
    # 今いるページの印（2026-10-12）。リンクのままだと今どこにいるか分からず、押しても同じページが開くだけだった
    nav = f'<a href="{app_url}/{q}">{back}</a>' + "".join(
        f'<b aria-current="page">{name}</b>' if k == here else f'<a href="/{k}{q}">{name}</a>'
        for k, name in zip(("guide", "howto", "articles", "privacy", "terms", "about", "updates"), names))
    return f"""<!doctype html>
<html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)} — TRACKMENTO</title>
<meta name="description" content="{html.escape(description)}">
<link rel="icon" href="/favicon.ico"><link rel="icon" type="image/png" href="/favicon.png" sizes="64x64"><link rel="apple-touch-icon" href="/apple-touch-icon.png">
{head}
<style>{share._page_css(base)}
main {{ max-width: 44rem; }}
h3 {{ font-size: .95rem; margin: 12px 0 4px; }}
h2 {{ font-size: 1.05rem; margin: 20px 0 4px; padding-bottom: 2px; border-bottom: 2px solid #12171b; }}
p, dd {{ margin: 0; }}
main a {{ color: #12171b; }}
/* 外へ出るリンクに印を付ける（2026-09-21）。本文のリンクは下線だけで色を変えていない（OS 9風の
   見た目に青が浮くため）ので、そのままだとサイト内の移動と区別が付かない。`target="_blank"` を
   付けているのは外部リンクだけなので、それを目印にする。文字は離さない（行末で折れて印だけ次の行に
   残るのを防ぐ）*/
main a[target="_blank"]::after {{ content: "\\2197"; font-size: .85em; margin-left: 2px; }}
ul, ol.steps {{ margin: 0; padding-left: 1.4em; display: grid; gap: 6px; }}
ol.steps {{ list-style: decimal; }}
ol.steps li, ul li {{ display: list-item; }}
dl {{ margin: 0; display: grid; gap: 10px; }}
dt {{ font-weight: 700; }}
/* 使い方の頭のキャッチコピー（2026-09-25）。囲みや色は足さず、字の大きさと太さだけで本文と分ける */
.catch {{ display: grid; gap: 6px; margin: 4px 0 16px; }}
.catch-main {{ font-size: 1.15rem; font-weight: 700; line-height: 1.6; }}
.catch-sub {{ font-size: .95rem; }}
/* キャッチコピーは語のまとまり（.ph）の途中で折らない（2026-09-27、利用者の指摘「いま心を突き動かすこの曲も。が途中で改行される」）。
   inline-blockなので、まとまりが1行より長い狭い画面では、その中で折れる（はみ出さない）。
   「この曲も。」だけが次の行に残ると中途半端に見えたので、「いま心を突き動かすこの曲も。」は1つのまとまりにした */
.catch .ph {{ display: inline-block; }}
nav.pages {{ display: flex; flex-wrap: wrap; gap: 8px 16px; font-size: .9rem; }}
nav.pages a {{ color: #12171b; }}
/* 使い方の動画（/howto）。題を押すと開く。開いた印は既定の三角のまま */
.clips {{ display: grid; gap: 6px; }}
details.clip summary {{ cursor: pointer; font-weight: 700; }}
.clip-body {{ display: grid; gap: 6px; margin: 4px 0 10px 1.1em; }}
.clip-body video {{ width: 100%; height: auto; aspect-ratio: 16 / 9; background: #12171b; border: 2px solid #12171b; }}
/* コラムの一覧（/articles） */
dl.articles dt {{ font-size: 1rem; }}
</style></head>
<body>
<header><a class="mark" href="{app_url}/" aria-label="TRACKMENTO">{share.LOGO_SVG}</a></header>
<main>
  <h1>{html.escape(title)}</h1>
  {body}
  <p class="meta">{meta}</p>
  <nav class="pages">{nav}</nav>
</main>
{js}
</body></html>"""


# 題を開いたら流し、閉じたら止める（音は無い。mutedなのでスマホでも自動で流せる）
_HOWTO_JS = """<script nonce="{nonce}">
document.querySelectorAll("details.clip").forEach(function (d) {{
  d.addEventListener("toggle", function () {{
    var v = d.querySelector("video");
    if (!v) return;
    if (d.open) {{ v.preload = "auto"; var p = v.play(); if (p) p.catch(function () {{}}); }} else v.pause();
  }});
}});
// /howto#<id> で来たら、その問いを開いておく（編集画面の吹き出しの「使い方の動画で見る」、SNSでの返事のリンク。2026-09-27）
var d0 = location.hash.length > 1 && document.getElementById(decodeURIComponent(location.hash.slice(1)));
if (d0 && d0.tagName === "DETAILS") d0.open = true;
</script>"""
