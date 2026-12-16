# お試しを始めたときの見本のお客様と、はじめの3ステップの案内
# python3 test/sample_guide.py（リポジトリの一番上で）
import os, glob, json
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
INDEX = 'file://' + os.path.join(ROOT, 'index.html')
OUT = os.path.join(HERE, 'out') + '/'; os.makedirs(OUT, exist_ok=True)
_exe = glob.glob('/opt/pw-browsers/chromium*/chrome-linux*/chrome'); LAUNCH = dict(executable_path=_exe[0]) if _exe else {}
from playwright.sync_api import sync_playwright
MOCK = open(os.path.join(HERE, 'mock-supabase.js')).read()
fails = []
def check(name, ok, extra=''):
    print(('OK  ' if ok else 'NG  ') + name, extra)
    if not ok: fails.append(name)

with sync_playwright() as p:
    b = p.chromium.launch(**LAUNCH); pg = b.new_page(viewport={'width': 390, 'height': 844}, device_scale_factor=float(os.environ.get('DSF', '1')), color_scheme=os.environ.get('SCHEME', 'light'))
    errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.route('**/supabase-js@*/**', lambda r: r.fulfill(body="window.__startSignedOut=true;window.__emptyShop=true;window.__tour=true;" + MOCK, content_type='application/javascript'))
    pg.route('**/fonts.googleapis.com/**', lambda r: r.fulfill(body='', content_type='text/css'))
    pg.route('**/functions/v1/**', lambda r: r.fulfill(status=200, body=json.dumps({'ok': True}), content_type='application/json'))
    pg.goto(INDEX); pg.wait_for_timeout(500)
    pg.click('#startBtn'); pg.wait_for_timeout(800)
    db = lambda k: pg.evaluate(f"window.__db.{k}")
    # 使い方の案内（はじめた直後に自動で出る）
    check('案内が自動で出る', pg.locator('#tour').is_visible() and '1 / 11' in pg.inner_text('#tourBox') and 'ようこそ' in pg.inner_text('#tourBox'))
    pg.screenshot(path=OUT + 'tour_0.png')
    seen = []
    for i in range(11):
        seen.append(pg.inner_text('#tourBox h2'))
        if i in (1, 3, 4, 7): pg.screenshot(path=OUT + f'tour_{i}.png')
        btn = pg.locator('#tourBox [data-tour=next], #tourBox [data-tour=end]').last
        btn.click(); pg.wait_for_timeout(400)
    check('11の案内を順に見られる', len(seen) == 11 and seen[2] == '予約を入れる' and seen[-1] == '困ったときは', seen)
    check('最後で閉じる・一覧に戻る', not pg.locator('#tour').is_visible() and pg.locator('.guide').count() == 1)
    pg.click('#helpBtn'); pg.wait_for_timeout(300)
    check('「？ 使い方」でもう一度見られる', pg.locator('#tour').is_visible())
    pg.click('#tourBox [data-tour=next]'); pg.wait_for_timeout(300); pg.click('#tourBox [data-tour=prev]'); pg.wait_for_timeout(300)
    check('戻るで前へ', '1 / 11' in pg.inner_text('#tourBox'))
    pg.click('#tourBox [data-tour=end]'); pg.wait_for_timeout(300)
    check('スキップで閉じる', not pg.locator('#tour').is_visible())
    cs = db('customers')
    check('見本のお客様が1人入る', len(cs) == 1 and cs[0]['name'] == '見本 さくら' and cs[0]['memo'].startswith('【見本】'), [c['name'] for c in cs])
    check('来店2回・予約1つ', len(db('visits')) == 2 and len(db('bookings')) == 1 and len(db('visit_menus')) == 2)
    g = pg.inner_text('.guide')
    check('はじめの3ステップが出る', 'はじめの3ステップ' in g and 'お客様を登録する' in g and '予約を入れる' in g and '施術を記録する' in g and pg.locator('.guide li.ok').count() == 0, g.replace('\n', ' '))
    check('一覧に「見本」の印', '見本' in pg.inner_text('.list'))
    pg.screenshot(path=OUT + 'sample_list.png')
    # 売上には数えない
    pg.click('nav.tabs button[data-tab=sales]'); pg.wait_for_timeout(200)
    check('売上に見本は入らない', '¥11,000' not in pg.inner_text('#view') and '¥22,000' not in pg.inner_text('#view'), pg.inner_text('#view')[:80].replace('\n', ' '))
    # 見本のカルテを開く
    pg.click('nav.tabs button[data-tab=cust]'); pg.wait_for_timeout(200)
    pg.click('.guide [data-open]'); pg.wait_for_timeout(300)
    v = pg.inner_text('#view')
    check('見本のカルテ（来店履歴・薬剤の枠・これからの予約）', '見本 さくら' in v and pg.locator('.visit').count() == 3 and pg.locator('.visit .cres.mini').count() == 2 and 'これからの予約' in v, (pg.locator('.visit').count(), pg.locator('.visit .cres.mini').count(), 'これからの予約' in v, v[:300]))
    pg.screenshot(path=OUT + 'sample_carte.png', full_page=True)
    # 自分のお客様を登録すると①にチェック
    pg.click('#back'); pg.wait_for_timeout(200); pg.click('#addC'); pg.wait_for_timeout(200)
    pg.fill('#f1', '山田 花子'); pg.fill('#f2', 'やまだ はなこ'); pg.click('#form button[type=submit]'); pg.wait_for_timeout(500)
    pg.click('#back'); pg.wait_for_timeout(200)
    check('お客様を登録すると①にチェック', pg.locator('.guide li.ok').count() == 1 and 'お客様を登録する' in pg.inner_text('.guide li.ok'))
    pg.screenshot(path=OUT + 'sample_step1.png')
    # ×で閉じる・読み直しても出ない
    pg.click('#guideOff'); pg.wait_for_timeout(200)
    check('×で閉じる', pg.locator('.guide').count() == 0)
    # 前からあるお店でも、初めて開いた端末では案内が出る（見本がないところは飛ばす）・一度見たら次からは出ない
    pg2 = b.new_page(viewport={'width': 390, 'height': 844})
    pg2.route('**/supabase-js@*/**', lambda r: r.fulfill(body="window.__tour=true;" + MOCK, content_type='application/javascript'))
    pg2.route('**/fonts.googleapis.com/**', lambda r: r.fulfill(body='', content_type='text/css'))
    pg2.goto(INDEX); pg2.wait_for_timeout(700)
    check('ログインして初めて開くと案内が出る', pg2.locator('#tour').is_visible() and '1 / 11' in pg2.inner_text('#tourBox'))
    pg2.click('#tourBox [data-tour=end]'); pg2.wait_for_timeout(200)
    pg2.reload(); pg2.wait_for_timeout(700)
    check('一度見たら次からは出ない', not pg2.locator('#tour').is_visible())
    print('errs', errs); check('エラーなし', not errs, errs)
    b.close()
print('\n' + ('すべてOK' if not fails else 'NG: ' + ', '.join(fails)))
