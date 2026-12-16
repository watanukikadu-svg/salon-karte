# 美容室カルテ：Claude への指示と引き継ぎメモ

## 返事のしかた（必ず守る）
- ユーザーへの返事は、毎回かならず **日本語** で書く。最初の一文字から最後まで日本語。英語で書かない（謝りの一文やビルドの報告も含めて）。
  - この約束を何度も破って、ユーザーを強く怒らせた。作業のあと、送る前に必ず「全部日本語か」を確かめる。
  - **作業の途中に出す短い一言**（「テストします」「画面を直します」など、道具を使う前後の文）も必ず日本語。ユーザーはスマホでそれも全部読んでいる。ここが英語になりやすいので特に気をつける。
- 専門用語は使わず、やさしい言葉で書く。
- 何を直したか・どう使うかを、短く箇条書きでまとめる。
- ユーザーは iPhone の Safari と TestFlight で確かめている。画面の見た目に敏感で、スクリーンショットで指示してくる。
- 意味があいまいなときは、作り始める前に短く確かめる（すれ違いでやり直しになったことがある）。

## アプリの概要
- 名前：**美容室カルテ**（App Store の名前も同じ。「サロンカルテ」は使われていたので変えた）
- 運営者：STAYGOLD（連絡先 watakadu@icloud.com。プライバシーポリシー・利用規約に載せている）
- 美容室向けの顧客カルテ・予約・売上・スタッフ管理。スマホ1台で使う前提。

## 置き場所と仕組み
- サイト：https://watanukikadu-svg.github.io/salon-karte/ （GitHub Pages。main に push すると1分ほどで反映）
- 画面は `index.html` 1ファイル（HTML・CSS・JavaScript がすべて入っている）。`privacy.html`（プライバシーポリシー）、`terms.html`（利用規約）、`manifest.webmanifest`、`icons/`。
- サーバー：Supabase（プロジェクト `lnawjlzsgaeziovfxkvk`、東京）
  - 表：salons, staff, menus, products, customers, visits, visit_menus, visit_items, visit_photos, bookings（すべて RLS あり。お店ごとに分ける）
  - 写真：ストレージ `salon-photos/<お店のID>/...`
  - Edge Function `supabase/functions/salon-admin/index.ts`（verify_jwt は false。中で自分で確かめる）
    - 動き：create_salon（運営者用・ADMIN_KEY が必要）、start_trial、register、create_staff、set_password、set_active、delete_account
    - 直したら Supabase の MCP（deploy_edge_function）で、ファイルの中身を丸ごと送ってデプロイする
  - あとから足したデータベースの変更は `supabase/migrations/` に控えがある（どれも本番に適用済み）
  - Supabase の設定で「Allow anonymous sign-ins」をオンにしてある（お試しに必要）
  - Supabase は **11/29 に Pro（有料）にした**（毎日のバックアップ7日分・止まらない・Spend cap はオン）。同じ組織に別のプロジェクト model-match-mvp もある（2つ目はサーバー代が追加でかかることがあると伝えた）

## アプリ（iPhone・Android）
- Capacitor で `index.html` を包んでいる。`npm run build`（`scripts/build.mjs`）で `www/` を作り、`npx cap sync` で ios/ android/ に入れる。`www/` は git に入れない。
- アプリでは Supabase の部品をネットからでなくアプリの中から読む（build.mjs が書きかえる）。
- アプリID：`com.watanukikadu.salonkarte`。App Store Connect のアプリ「美容室カルテ」。
- **iPhone 版の作り方**：GitHub Actions の「iPhone 版を App Store に送る」（`.github/workflows/ios-release.yml` と `fastlane/Fastfile`）。Mac は不要。
  - 動かし方：`gh api -X POST repos/watanukikadu-svg/salon-karte/actions/workflows/ios-release.yml/dispatches -f ref=main`
  - ビルド番号＝実行の番号。終わると TestFlight に届く（ユーザーは TestFlight の一番新しい番号を入れる）
  - 結果のログは `ci-logs` ブランチ（`git fetch --depth 1 origin ci-logs` → `git show origin/ci-logs:ios-ci.log`）
  - ビルドは1つずつ順番に動く（concurrency）。同時に動くと先に終わったほうが、もう一方の証明書を取り消して「Certificate Revoked」で失敗するため（ビルド45）
  - ときどき GitHub 側で「取り消し（cancelled）」になることがある。アプリの中身の問題ではない。次のビルドに変更は全部入る
  - GitHub の Secrets：APPLE_TEAM_ID, ASC_KEY_ID, ASC_ISSUER_ID, ASC_KEY_P8（ユーザーが登録済み）
- **iPhone 専用・縦向きだけ**（TARGETED_DEVICE_FAMILY = 1。iPad 用の画面写真がいらないように）
- **App Store のページ**：GitHub Actions の「App Store の情報を送る」（`.github/workflows/store.yml`、Fastfile の `store`）。ubuntu で fastlane deliver を使う
  - 文：`fastlane/metadata/`（説明文・キーワード・サブタイトルなど）、審査の人へのメモ：`fastlane/review_information/`
  - 画面写真：`store/make_screenshots.py` で作る（6.9インチ 1320×2868、見本のデータはすべて架空）→ `store/screenshots/`
  - 動かし方：`gh api -X POST repos/watanukikadu-svg/salon-karte/actions/workflows/store.yml/dispatches -f ref=main -f 'inputs[version]=1.0.0' -f 'inputs[submit]=false'`（画面写真だけ：`-f 'inputs[only_screenshots]=true'`、審査に出す：`-f 'inputs[submit]=true' -f 'inputs[build]=番号'`）
  - 結果のログは `store-logs` ブランチ
  - 審査の連絡先（姓・名・電話番号）が App Store Connect に入っていないと、文を送る作業は「No data」などで止まる（画面写真だけなら送れる）
  - 価格・年齢制限・App のプライバシー・審査の連絡先は、ユーザーが App Store Connect で手で入れる
  - 配信は**中国本土と EU の27か国を外している**（中国は特別な手続きが必要。EU はデジタルサービス法でトレーダーとして住所・電話番号の公開が必要になるため、11/29 にユーザーと相談して EU では配信しないことにした）。審査に出すとき「きまりの手続きが済んでいない」と止められたら、配信する国を確かめる
- サポートのページ：`support.html`
- **App Store の検索順位**（12/4 追加）：GitHub Actions の「App Store の検索順位」（`.github/workflows/ranks.yml`・`scripts/ranks.py`）が毎朝6時半（日本時間）に iTunes Search API（日本・上から200件）で言葉ごとの順位を調べ、`ranks` ブランチの README.md（表：今日・前日比・7日前・最高・この30日）と ranks.json に記録する。言葉は keywords.txt＋ranks.py の EXTRA。見かた：https://github.com/watanukikadu-svg/salon-karte/blob/ranks/README.md 。ユーザーは「人に見せない場所」を選んだ（サイトからはつながない。ただしリポジトリは公開なので、探せば見られる）。このコンテナからは itunes.apple.com につながらない
- **使っているお店の数**（12/9 追加）：GitHub Actions の「使っているお店の数」（`.github/workflows/usage.yml`・`scripts/usage.py`）が毎朝6時35分に、サーバーの `usage_counts`（`supabase/migrations/usage_counts.sql`。数だけ返す・anon で呼べる）から、この1日・7日・30日に使ったお店の数を端末別（iPhoneアプリ・PC・スマホのブラウザ）に数え、`usage` ブランチの README.md と usage.json に記録する。ログインの記録（auth.sessions の user_agent と最後に使った時刻）で数えるので、ログアウトした端末は数えられない。STAYGOLD と「Test」のお店2つ（test・testjohndoe）は数えない（usage.py の EXCLUDE）。見かた：https://github.com/watanukikadu-svg/salon-karte/blob/usage/README.md
- Android 版は作る仕組みはあるが出さない（Google Play の「テスター12人・14日」の決まりがあるため）。ANDROID_KEYSTORE_PASSWORD も今は登録していない。
- アイコン：紺の背景に金色のはさみ（ユーザーが ChatGPT で作った絵）。`icons/icon-1024.png` が元。

## これまでに決めた仕様（変えるときはユーザーに確かめる）
- **お試し**：最初の画面は「はじめる」だけ。押すと登録なし（匿名ログイン）で自分のお店が自動でできる。**6か月**は登録なしで使える（利用規約に「お試しの6か月は無料です。」）。残り30日からお知らせ、6か月をすぎると登録の画面だけになる。スタッフ追加・別の端末で使うにも登録が必要。
- **見本のお客様とはじめの案内**（12/16 追加・Web 版だけ先に出した。アプリは次の版で）：使いはじめたお店の17/20がお客様を1人も入れずにやめていたため。「はじめる」を押したとき（seedSample。お客様が0人のときだけ）、架空の「見本 さくら」（メモが【見本】で始まる＝isSample）を入れる：来店2回（カット＋カラー・カラー剤の枠が出る薬剤）と1週間後の予約1つ。見本の来店は売上に数えない（realVisits）。一覧とカルテの名前の横に「見本」の印。顧客一覧のいちばん上に「はじめの3ステップ」（お客様を登録する・予約を入れる・施術を記録する。見本以外で済むとチェック。3つ済むか「×」で消える：localStorage guide-off-お店のID）と「見本のカルテを見てみる」ボタン。3ステップの枠はうすい赤（accSoft）に赤い枠。**使い方の案内（チュートリアル・12/16。みん単と同じ形）**：画面を暗くして説明するところだけ赤い枠で明るく見せ、「◯ / 11」・スキップ・戻る・次へ。全11（ようこそ・お客様の一覧・予約を入れる・施術を記録・来店履歴・新しいお客様・予約・カラー剤の計算・売上・管理・困ったときは。2〜5は見本のカルテを開いて見せる。出ていないところは飛ばす）。**初めて開いた人には必ず出す**（12/16 ユーザーが決めた。loadAll で、この端末でこのお店の案内をまだ見ていなければ出す＝ログインした人・前からあるお店も。「はじめる」のときは見本を入れてから出す。スキップ・閉じるで localStorage tour-done-お店のID。お試しの期限切れの画面では出さない）。テストの偽物は案内を見たことにしておく（window.__tour で出す）。右上の「？ 使い方」（header の #helpBtn・どの画面にも出る）でいつでも見直せる（TOUR・tourShow）。テスト：test/sample_guide.py（偽物は window.__emptyShop で空のお店）。案内が出るので、はじめるを押すテストは案内を閉じてから進める（trial.py）
- **ログイン**：お店コード＋スタッフID＋個人パスワード。オーナーはスタッフIDを空欄でよい（中では owner）。辞めたスタッフは「利用を止める」。
- **お店の登録**：お店の名前・お店コード・パスワードの3つ。名前が英字ならお店コードを自動で入れる。
- **アカウントを消す**：管理タブの一番下。確認の言葉は「**消去**」（サーバーは前の「削除」も受け付ける）。オーナーはお店ごと全部、スタッフは自分のログインだけ。
- **最初のメニュー**：カット・カット＋カラー・カラー・パーマ・縮毛矯正（トリートメントとヘッドスパは入れない）。
- **メニュー**：同じ名前でも金額か時間がちがえば登録できる（例：カット4800円とカット4000円）。予約・施術記録ではメニューを名前ではなく id で選ぶ（予約は menu_ids も保存）。名前が同じものがあるときだけ選択肢に金額を出す。売上の「メニュー別」は名前でまとめる。
- **写真**：1回の来店につき**9枚**まで（サーバー側も9枚）。
- **予約を追加**：
  - お客様は検索して選ぶ（名前・ふりがな・カタカナ・電話の一部）。すでに予約がある人には「予約あり」の印。
  - 何も入れていないときは「来店周期から、そろそろ来店しそうなお客様」：目安の日（前回の来店＋周期）の**前後14日以内**で、**予約がない人**を近い順に最大6人。**いなければ何も出さない**。周期は来店の間隔の真ん中の値（7日未満は数えない、1回だけの人はお店全体の値）。今日より先の日付の来店は数えない。
  - メニューは複数入れられる（各行の右に金額）。店販（買う予定の商品）も入れられる（在庫は施術を記録したときだけ減る）。
- **予約と施術記録**：「来店完了」ボタンはない。カルテの「＋ 施術を記録」で、その日のまだ来店していない予約があれば自動でつながる（予約が「来店済み」に）。予約がない日に記録すると、その日時で「予約なしで来店」の予約を自動で作る（walk_in）。記録を消すと、walk_in の予約は消え、ふつうの予約は「まだ来店していない」に戻る。
- **施術を記録のメニュー**：予約とつながらないときは、メニューは空欄（「メニューを選ぶ」）で始まる。最初のメニューを勝手に入れない（11/30）。選ばずに保存すると「メニューを1つ以上選んでください」
- **売上**：施術記録だけから数える（予約は数えない）。
- **予約画面**：リスト／タイムライン（横が時間、縦がスタッフ）を切り替えられる。予約カードに顔アイコン。取消ボタンはカードの右端。
- **タイムラインで時間を調整**（12/5 追加）：予約を長押し（0.45秒）すると「調整中」になり、そのまま左右に動かすと始まる時間、右はしのつまみで終わる時間（長さ）が変わる。15分きざみ。下のバーの「保存」で保存、「やめる」で元に戻す。来店済みの予約も直せる（実際にかかった時間を残せる）。長押しの瞬間に画面を描き直すと iPhone で指の動きが届かなくなるので、その場で見た目だけ変える
- **予約の「かかる時間」**（12/5 追加）：予約の入力に「かかる時間」（15分きざみの選択）。変更のときは今の時間のまま（前はメニューの合計に戻っていた）。新しい予約は、同じお客様の同じメニュー（順番は問わない）のいちばん新しい予約の時間を最初から入れ、「前回（日付）と同じ時間にしています」と出す。なければメニューの合計。自分で選んだら、メニューを変えても変わらない
- **誕生日の入力**：カレンダーの小窓（iPhone で閉じにくい）は使わず、「年・月・日」の3つの選択。年は今年から1920年まで新しい順。すべて空なら未登録。
- **顧客一覧**：「＋ 新しいお客様」は画面右下（下のタブのすぐ上）にいつも出る丸いボタン。PCでは真ん中の列の右端にそろえる。
- **顧客一覧の並び替え**：ふりがな順・最終来店日・**来店予定順**（11/30 追加。これからの予約＝今日以降・まだ来店していない予約がある人だけを、いちばん近い予約の日時順。右に予約の日時と「今日・明日・あと◯日」）・誕生日が近い順。最終来店日で並べたときは前回の日付の下に「今日・昨日・◯日前」。ボタンは1列で横にずらせる
- **カルテ画面**：プロフィール → 「予約を入れる」（濃い青緑）→「＋ 施術を記録」（赤）→「これからの予約」→「来店履歴」。
- **管理タブ**：サロンメニュー・店販商品・スタッフ・アカウントをそれぞれ枠で囲む。メニュー・店販・スタッフは並び替えできる（スタッフはオーナーだけ）。ログイン・ログアウトのボタンあり（お試し中は、消える前に登録をすすめる）。
- **カラー剤の計算**（11/29 追加・1.1.0）：下のタブ「計算」（カルテ・予約・計算・売上・管理。一番左のタブは「カルテ」、上の見出しは「顧客カルテ」）。総量と比率（カラー剤：オキシ、毎回数字で入れる。最初から「1」は入れない）から g を出す。オキシの濃度（なくてもよい。1.5・3・4.5・6% のボタンか打ち込み）は「オキシ6%」のように書く（1g 単位・合計がぴったり総量になる）。カラー剤は何種類でも混ぜられる（剤の名前と割合で分ける）。部位・メモも入れられる。画面は管理タブのように項目ごとの枠（総量・比率・オキシの濃度・カラー剤の中身・部位・メモ・結果・施術記録に入れる薬剤）に分ける。「施術記録に入れる」で覚えておき（この端末の localStorage：calc-saved）、施術記録の「使った薬剤」の上の「計算した薬剤を入れる」で入る。入力はこの端末に覚えておく（calc）。結果の枠と施術記録の文には、カラー剤を2つ以上混ぜたときは剤どうしの割合（「カラー剤（割合 4：1）」）、オキシはカラー剤の何倍か（「＋ オキシ3%（3倍）」）を出す。文の例：シルバー 25g・アメジスト 6g（割合 4：1） ＋ オキシ3%（3倍）94g（総量125g）（12/15 ユーザーの案。前の「1：3」は「3倍」に置きかえた）。部位は「根元：」のように「：」で区切る。**施術記録の入力欄の下と来店履歴では、この形の行を読みとって「結果」と同じ枠で見せる**（chemParse・chemCard。読めない行・手で書いた行は文字のまま。前の書き方「（総量140g・1：1.5）」も読める。g の合計が総量と合わないと枠にしない）（12/15）
- **入力シートの見た目**（12/16 ユーザーが案Bを選んだ）：項目どうしが近くて見づらいとのことで、入力シート（予約・施術記録・お客様など全部）の項目名を太く濃い字（15px）にして、項目ごとにうすい線で区切った（.sheet form label。いちばん上の項目と .two の中は線なし。0.5行・1行あける案はまだ見づらいと言われた）
- **戻る**：左端から右へスワイプ、ブラウザの戻るで、写真の拡大 → 入力シート → カルテ詳細 の順に閉じる。

## テスト
- `test/mock-supabase.js`：ブラウザの中だけで動く Supabase の偽物（並び替えの order() は効かないので、読み直すと順番が元に戻って見える。本物では大丈夫）
- `test/*.py`：Playwright のテスト。`python3 test/run_all.py` で全部動かす（先に一度 `pip install playwright`）。くわしくは `test/README.md`
- 直したら、全部のテストを通してから push する。

## これから（ユーザーと話したが、まだやっていないこと）
- App Store への申請：2026年11月24日にビルド28（1.0.0）で出したが「2.1 情報が足りない」で戻された。iPhone で撮った画面の録画と、5つの質問の答え（`fastlane/review_information/notes.txt` に書いた）を求められた。11月25日に、録画とメモをつけて出し直した。11月27日に審査に通り、**11月28日に App Store で公開した（1.0.0）**。App Store のページ：https://apps.apple.com/jp/app/id6838323418（アプリの番号 6838323418）
- 長く使われていないお試し店の掃除、お試し6か月の期限をサーバー側でも守る
- ほかの端末の変更をすぐ画面に出す（リアルタイム更新）
- 予約から見込める売上の表示
- **評価のお願い**（12/9 ユーザーが「アプリを使う人が増えたらつけたい」）：アプリの中で App Store の評価（星）をお願いする。始める時期は「使っているお店の数」の表を見てユーザーと決める。中身（いつ・何回出すかなど）は始めるときに相談する
- **ネット予約**（11/30 ユーザーが「そのうちつけたい」。まだ何も決めていない。別のチャットでも相談したとのことなので、始めるときに中身を聞く）
- **課金（1.1.0。12/1 に App Store で公開・main にも入れた）**：値段 iPhone（Apple）月600円／年6000円、Web（カード）も月600円／年6000円（11/28 に500円から変更。手数料を考えて同じ値段にそろえた）。人数で値段は変えない。iPhone アプリの中で Web の申し込み・値段は案内しない（Apple の決まり）
  - しくみ：RevenueCat。お客様ID＝お店のID（salons.id）、権利（entitlement）の名前は `pro`。iPhone は `@revenuecat/purchases-capacitor`（build.mjs が esbuild で www/purchases.js にまとめ、window.RCPurchases で使う。Web 版には入らない）。Web は RevenueCat の Web Purchase Link（Stripe）に、お店のIDをつけて開く
  - 払ったかどうか：`salons.plan_until`（期限）・`plan_store`・`plan_checked_at`（migrations/salons_plan.sql。アプリからは書きかえられない）。Edge Function の `sync_plan`（RevenueCat の V1 API に聞いて書く）と webhook（body に event）で更新
  - 画面：使いはじめて6か月（salons.created_at から）すぎて未払い → 「有料プラン」の画面だけ（ログアウト・消去はできる）。スタッフ追加も未払いなら有料プランの案内。管理タブのアカウント欄に「プラン」と「有料プラン」ボタン。申し込みはオーナーだけ
  - index.html の `PAY`（iosKey＝RevenueCat の Apple 用公開キー appl_…、webLink＝Web Purchase Link）が空の間は「準備中」と出る
  - Supabase の Secrets（ユーザーがダッシュボードで入れる）：RC_SECRET_KEY（V1 の秘密の鍵）、RC_WEBHOOK_AUTH（webhook の Authorization の値）。PLAN_ENFORCE=1 でサーバーもスタッフ追加を止める（12/4 にオン）
  - サーバーの処理（sync_plan・webhook）と salons の欄は本番に入れ済み（今のアプリには影響なし）
  - 済んだ設定（11/24）：RevenueCat のアカウント・アプリ「美容室カルテ (App Store)」（アプリ内課金キー・App Store Connect API キー・Apple のサーバー通知 URL）、商品 salonkarte_pro_monthly（¥600）・salonkarte_pro_yearly（¥6,000）（グループ「有料プラン」）、権利 pro、Offering default（$rc_monthly・$rc_annual）、PAY.iosKey、Supabase の RC_SECRET_KEY・RC_WEBHOOK_AUTH、RevenueCat の webhook（テストで 200 を確認）
  - RevenueCat が自動で作った見本（Test Store の商品・権利「美容室カルテ_pro」）は使わない。消さずに置いてある
  - 注意：課金の部品（window.RCPurchases）は then も含めどんな名前にも反応するので、async 関数から返したり await したりすると永久に止まる（ビルド33までの「準備で時間切れ」の原因）。テストの偽物も同じ作り（Proxy）にしてある
  - 11/27：有料アプリ契約・銀行口座・納税フォーム（W-8BEN と米国外の証明書）はすべて有効。月額・年額とも Ready to Submit。年額プランは「審査用に追加」で提出物の下書きに入っている（1.1.0 と一緒に出す）
  - 11/28：**TestFlight（ビルド37）でお試しの支払いが成功**（STAYGOLD のお店。salons.plan_until・plan_store=app_store が入り、画面も有料プランに変わった）。TestFlight の月額は1日で1か月分が過ぎる。
    - 途中で「支払い画面が出ずにすぐ『やめた』（SKErrorDomain 2 / SKInternalErrorDomain 13）」になったが、**iPhone の再起動で直った**（アプリの不具合ではなかった）。同じことを言われたら、まず再起動をすすめる
    - そのとき試しに StoreKit 1 にしたが、元の既定（StoreKit 2）に戻した。**出す前にもう一度 TestFlight で支払いを確かめる**
  - 11/28：Apple のスモールビジネスプログラム（手数料15%）に申し込んだ（関連する開発者アカウントは「なし」）。**12/13 までに通った**（「Welcome to the App Store Small Business Program」のメール。手数料は15%。1年の売上が100万ドルを超えると、その後は通常の手数料に戻る）
  - 11/28：Stripe のアカウントを作り、本番の有効化（本人確認）を出して審査中。セキュリティ対策措置状況申告書は「従業員」が対策・ログイン対策は「ログイン試行回数の制限」（Supabase Auth の Rate Limits：sign-ups and sign-ins 30回/5分）で答えた
  - 11/28：RevenueCat の Web（RevenueCat Billing・Stripe とつないだ）・商品 salonkarte_web_monthly（¥600）・salonkarte_web_yearly（¥6,000）・pro と default につないだ・Web Purchase Link（本番 https://pay.rev.cat/wlszzzqfjmgsxngb/ ・お試し https://pay.rev.cat/sandbox/iioniuxwwqfhjjqx/）。PAY.debug のときはお試し用を使う
  - 11/29：Web の申し込みを **RevenueCat の Web 用の部品（purchases-js 1.74.0・jsdelivr から必要なときだけ読む）** に切りかえ。美容室カルテの画面の上で **日本語（selectedLocale: 'ja'）** の申し込み画面を出す（Web Purchase Link は日本語にできないため。部品が読めないときだけ Web Purchase Link に切りかえる）。キー：PAY.webKey（rcb_…）・PAY.webKeySandbox（rcb_sb_…、PAY.debug のとき）。領収書の PDF は英語のまま（RevenueCat の決まり）。11/29 にお試しで成功（申し込み画面・RevenueCat からのメールとも日本語。メールの言い方は「定期購読」で変えられない）
  - **お試し用の Web 版を main の `beta/` に置いた**（https://watanukikadu-svg.github.io/salon-karte/beta/ 。`bash scripts/deploy_beta.sh` でブランチの中身をコピーする。データは本番と同じ）。**1.1.0 を出すときに beta/ を消す**
  - 自分のお店（STAYGOLD）は、RevenueCat の Customers →「+ Grant」で pro を Lifetime（無料・期限なし）であげた（11/30 にアプリで「有料プラン（期限なし）」と出るのを確認・済み）。期限なし（plan_until が2100年より先、または plan_store が promotional）のときは「有料プラン（期限なし）」と出し、解約・自動更新の案内は出さない
  - 11/30：App のプライバシーに「購入」（アプリの機能・ユーザに関連付け・トラッキングなし）を足して公開した（全7種類・済み）。データの種類を編集すると、全部の種類を設定し直す必要がある
  - サブスクリプションの審査用スクリーンショット：`store/make_iap_screenshot.py` → `store/iap/paywall.png`
  - tokushoho.html の運営責任者は「綿貫和也」（11/26 決定）
  - 11/30：**Stripe の審査が通った**（支払い・入金とも有効）。1.1.0 の準備：PAY.debug を false にした（済み）、審査メモ（notes.txt）を 1.1.0 用に（課金の手順・RevenueCat）、説明文にカラー剤の計算・来店予定順、release_notes.txt（このバージョンの新機能）を作った。PAY.debug が false になったので、**beta/ に deploy_beta.sh で入れない**（beta の申し込みが本物の支払いになる）
  - 11/30：利用規約・プライバシーポリシー（11/30 改定）・特定商取引法の表記（11/30 制定）・サポートを **main に出した**（アプリ本体はまだ 1.0.0）。App Store Connect に 1.1.0 を作り、文・新機能・審査メモ・画面写真を送った（store.yml run 7）。審査メモは **4000文字まで**（超えると deliver が止まる）。**審査に通ったら自動で公開**（ユーザーが選んだ。Fastfile の automatic_release）。出す用のビルドは **50**
  - 11/30：**ビルド50の TestFlight で支払いを確認（合格）**。testestes で申し込むと、同じ Apple アカウントの前の申し込み（11/28 に STAYGOLD で試したもの）が testestes に移って有料プラン（app_store）になった。1つの Apple アカウントの申し込みは1つのお店だけ（別のお店で使うとそちらに移る）。STAYGOLD は promotional のまま
  - 11/30：**1.1.0（ビルド50）を審査に出した**（提出物：iOS アプリ 1.1.0・月額・年額・グループ「有料プラン」の4項目。サブスクリプションの審査用スクリーンショットも入れた）。
  - **12/1：1.1.0 が審査に通り、App Store で公開された**。同じ日に、ブランチを main に入れて本番の Web 版も 1.1.0 にし、main の beta/ を消した（deploy_beta.sh はもう使わない）
- **1.2.0（12/5）**：タイムラインの長押しで時間を調整・予約の「かかる時間」。Web 版（main）に出し、TestFlight にビルド52。**12/5 に審査に出し、12/7 までに審査に通って App Store で公開された**（store.yml run 8・ビルド52）。画面写真にカラー剤の計算（6-calc）を足して7枚に。release_notes.txt・説明文も 1.2.0 用。版の番号は package.json の version（公開済みと同じ番号だと Apple がアップロードを断る：ビルド51）
- **1.2.1（12/8）・検索対策**：**12/8 にビルド54で審査に出した**（store.yml run 9。ビルド53は Certificate Revoked で失敗、同時に動いたものはなく原因不明。やり直しで通った）。アプリの中身は 1.2.0 と同じ。キーワードを変えるために出す版。ja のキーワードからアプリ名とかぶる「美容室」「カルテ」を消して100文字近くまで使い、**英語（アメリカ）のページ（fastlane/metadata/en-US）を作って日本語の言葉をもう100文字入れた**（日本のストアは英語（アメリカ）のページの言葉も検索に使うと言われている。Apple の約束ではないので、検索順位の表で効き目を見る）。en-US の名前は同じ「美容室カルテ」、サブタイトルは別（サロンの顧客台帳・施術メモ・予約表）、説明文・画面写真は ja と同じ（store.yml が en-US にも画面写真をコピー）。ranks.py は ja と en-US の両方のキーワードを調べる
- **画面写真の作り直し（12/8）**：検索結果で字が小さく読めなかったので、上の字を大きく2行（1行目は紺・2行目は金色、46px）にし、背景を水色（ユーザーが選んだ。make_screenshots.py の THEMES の sky、SHOT_THEME で変えられる）に。4枚目は「長押しで／施術時間を調整」。審査待ちの 1.2.1 を取り下げて（store.yml の cancel_review=true で、Claude が取り下げられる）、新しい画面写真で出し直した（run 10）。**12/9 までに審査に通り、App Store で公開された（1.2.1）**。検索結果で字が読めるようになった（ユーザー確認）
- **1.2.2（12/15）**：カラー剤の計算の「割合 4：1」「3倍」と、施術記録・来店履歴で計算した薬剤を「結果」と同じ枠で見せる。ユーザーが「アプリに反映させて」。TestFlight にビルド55。**12/15 にビルド55で審査に出した**（store.yml run 11）。**12/16 までに審査に通り App Store で公開（1.2.2）**
- **1.2.3（12/16）**：見本のお客様・はじめの3ステップ・使い方の案内をアプリに入れる（ユーザーが「アプリにも反映させて」）。ビルド56は 1.2.2 のまま作りかけたので止めた。ビルド57は Certificate Revoked（止めた56と近かったため）、**ビルド58で 12/16 に審査に出した**（store.yml run 12）。このとき Apple の 500 エラーで英語（アメリカ）のページの画面写真 3-booking・7-sales が送れていない（日本語のページは7枚そろっている）。12/16 入力シートの見た目（案B）も入れるため、審査を取り下げて出し直した：ビルド59は GitHub の Mac が空かず動かないまま取り消し（「not acquired by Runner」）、**ビルド60で 12/17 に審査に出した**（store.yml run 13・cancel_review。画面写真は日本語・英語とも7枚そろった）
  - **12/4：Supabase の Secrets に PLAN_ENFORCE=1 を入れた（済み）**。ユーザーがダッシュボードで入れ、一覧の名前と DIGEST（「1」の SHA256）で確かめた。これで未払いのお店はサーバーでもスタッフ追加が止まる（402）。このコンテナからは supabase.co に直接つながらず、動きそのものは試していない

