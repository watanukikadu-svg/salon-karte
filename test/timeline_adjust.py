# タイムラインの長押しで予約の時間を調整する（始まる時間・終わる時間。15分きざみ）
# と、予約の入力の「かかる時間」（変更しても戻らない・同じお客様の同じメニューは前回の時間）
# python3 test/timeline_adjust.py（リポジトリの一番上で）
import os, glob
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
INDEX = 'file://' + os.path.join(ROOT, 'index.html')
OUT = os.path.join(HERE, 'out') + '/'; os.makedirs(OUT, exist_ok=True)
_exe = glob.glob('/opt/pw-browsers/chromium*/chrome-linux*/chrome'); LAUNCH = dict(executable_path=_exe[0]) if _exe else {}
from playwright.sync_api import sync_playwright
MOCK = open(os.path.join(HERE, 'mock-supabase.js')).read()
SEED = """
(()=>{const d=window.__db;const L=n=>{const x=new Date();x.setDate(x.getDate()+n);return x.getFullYear()+'-'+String(x.getMonth()+1).padStart(2,'0')+'-'+String(x.getDate()).padStart(2,'0')};
d.bookings.push({id:'b1',salon_id:'s1',customer_id:'c1',stylist_id:'st1',booked_on:L(0),start_time:'10:00',duration_min:60,menu_names:['カット'],menu_ids:['m0'],price:4800,status:'booked',memo:''});
})();"""
fails = []
def check(name, ok, extra=''):
    print(('OK  ' if ok else 'NG  ') + name, extra)
    if not ok: fails.append(name)

STEP = 29  # 15分＝29px（30分で58px）
with sync_playwright() as p:
    b = p.chromium.launch(**LAUNCH); pg = b.new_page(viewport={'width': 390, 'height': 844})
    errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.route('**/supabase-js@*/**', lambda r: r.fulfill(body=MOCK + SEED, content_type='application/javascript'))
    pg.route('**/fonts.googleapis.com/**', lambda r: r.fulfill(body='', content_type='text/css'))
    pg.goto(INDEX); pg.wait_for_timeout(600)
    pg.click('nav.tabs button[data-tab=book]'); pg.click('[data-bview=tl]'); pg.wait_for_timeout(200)
    db = lambda: pg.evaluate("(()=>{const x=__db.bookings.find(b=>b.id==='b1');return [x.start_time.slice(0,5),x.duration_min]})()")
    check('ひとことに長押しの案内', '長押し' in pg.inner_text('#view'))

    def press(sel, dx, hold=600):
        pg.locator(sel).scroll_into_view_if_needed(); pg.wait_for_timeout(100)
        bx = pg.locator(sel).bounding_box(); x, y = bx['x'] + bx['width'] / 2, bx['y'] + bx['height'] / 2
        if sel.endswith('.tlgrip'): x = bx['x'] + bx['width'] / 2
        pg.mouse.move(x, y); pg.mouse.down(); pg.wait_for_timeout(hold)
        for i in range(1, 6): pg.mouse.move(x + dx * i / 5, y)
        pg.mouse.up(); pg.wait_for_timeout(200)

    # ふつうのタップは今までどおり（選ぶだけ）
    pg.click('.tlb[data-tlsel=b1]'); pg.wait_for_timeout(150)
    check('タップは今までどおり予約を選ぶ', pg.locator('.book [data-open]').count() == 1 and not pg.locator('.tlbar').count())
    pg.click('.tlb[data-tlsel=b1]'); pg.wait_for_timeout(150)

    # 長押し → そのまま右へ30分
    press('.tlb[data-tlsel=b1]', STEP * 2)
    check('長押しで「調整中」になる', pg.locator('.tlbar').count() == 1 and pg.locator('.tlb.edit').count() == 1)
    check('動かした時間が出る（10:30〜11:30・1時間）', '10:30〜11:30（1時間）' in pg.inner_text('.tlbar'), pg.inner_text('.tlbar'))
    check('保存するまでは変わらない', db() == ['10:00', 60], db())
    pg.screenshot(path=OUT + 'timeline_adjust.png')
    # 右はしのつまみで長さを＋1時間
    press('.tlb.edit .tlgrip', STEP * 4, hold=50)
    check('つまみで終わる時間が変わる（10:30〜12:30・2時間）', '10:30〜12:30（2時間）' in pg.inner_text('.tlbar'), pg.inner_text('.tlbar'))
    # 予約を少し動かす（10分ぶん＝15分に丸めると0）→ 変わらない
    press('.tlb.edit', 8, hold=50)
    check('15分きざみ（少しだけ動かしても変わらない）', '10:30〜12:30' in pg.inner_text('.tlbar'), pg.inner_text('.tlbar'))
    pg.click('#tlOk'); pg.wait_for_timeout(300)
    check('保存で予約が変わる', db() == ['10:30', 120], db())
    check('保存のあとは調整中が終わる', not pg.locator('.tlbar').count() and not pg.locator('.tlb.edit').count())

    # やめる → 元のまま
    press('.tlb[data-tlsel=b1]', -STEP * 2)
    check('左へ動かすと早くなる（10:00〜）', '10:00〜12:00' in pg.inner_text('.tlbar'), pg.inner_text('.tlbar'))
    pg.click('#tlNo'); pg.wait_for_timeout(200)
    check('やめると元のまま', db() == ['10:30', 120] and not pg.locator('.tlbar').count(), db())

    # 予約の入力：変更しても時間は戻らない
    check('やめたあとは、その予約を選んだまま', pg.locator('[data-eb=b1]').count() == 1)
    pg.click('[data-eb=b1]'); pg.wait_for_timeout(200)
    check('予約の変更に「かかる時間」（今の2時間）', pg.input_value('#b4') == '120', pg.input_value('#b4'))
    pg.click('#sheet button[type=submit]'); pg.wait_for_timeout(300)
    check('変更を保存しても2時間のまま', db() == ['10:30', 120], db())

    # 新しい予約：同じお客様の同じメニューは前回の時間
    pg.evaluate("window.__test_cid='c1'")
    pg.click('nav.tabs button[data-tab=cust]'); pg.click('[data-open=c1]'); pg.wait_for_timeout(200); pg.click('#bookC'); pg.wait_for_timeout(200)
    menu = pg.eval_on_selector('#bmrows select', 'e => e.options[e.selectedIndex].text')
    check('前回と同じメニュー（カット）なら前回の時間（2時間）', menu == 'カット' and pg.input_value('#b4') == '120', (menu, pg.input_value('#b4')))
    check('前回の時間だと分かる案内', '前回' in pg.inner_text('#b4h'), pg.inner_text('#b4h'))
    pg.select_option('#bmrows select', 'm1'); pg.wait_for_timeout(100)
    check('ちがうメニュー（カラー）ならメニューの時間（1時間30分）', pg.input_value('#b4') == '90' and pg.inner_text('#b4h') == '', pg.input_value('#b4'))
    pg.select_option('#b4', '45'); pg.select_option('#bmrows select', 'm0'); pg.wait_for_timeout(100)
    check('自分で選んだ時間は、メニューを変えても変わらない', pg.input_value('#b4') == '45', pg.input_value('#b4'))
    pg.click('#sheet button[type=submit]'); pg.wait_for_timeout(300)
    nb = pg.evaluate("__db.bookings.filter(b=>b.id!=='b1').map(b=>b.duration_min)")
    check('新しい予約は選んだ時間で保存', nb == [45], nb)
    check('エラーなし', not errs, errs)
    b.close()

print('\n' + ('すべてOK' if not fails else 'NG: ' + ', '.join(fails)))
if fails: raise SystemExit(1)
