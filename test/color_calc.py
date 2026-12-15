# カラー剤の計算（下のタブ「計算」）：総量と比率から g を出す・何種類か混ぜる・施術記録の「使った薬剤」に入れる
# python3 test/color_calc.py（リポジトリの一番上で）
import os, glob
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
    b = p.chromium.launch(**LAUNCH); pg = b.new_page(viewport={'width': 390, 'height': 844})
    errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.route('**/supabase-js@*/**', lambda r: r.fulfill(body="window.__planUntil='2099-01-01T00:00:00Z';" + MOCK, content_type='application/javascript'))
    pg.route('**/fonts.googleapis.com/**', lambda r: r.fulfill(body='', content_type='text/css'))
    pg.goto(INDEX); pg.wait_for_timeout(500)

    tabs = pg.eval_on_selector_all('nav.tabs button:not([hidden])', 'bs => bs.map(b => b.innerText.trim())')
    check('下のタブ：5つ（計算は予約と売上のあいだ）', tabs == ['カルテ', '予約', '計算', '売上', '管理'], tabs)
    pg.click('nav.tabs button[data-tab=calc]'); pg.wait_for_timeout(200)
    check('タイトル', pg.inner_text('#ttl') == 'カラー剤の計算')
    check('何も入れていないときの案内', '総量と比率を入れると' in pg.inner_text('#cres'))

    # 総量140g・1：1.5 → カラー剤56g＋オキシ84g
    check('カラー剤の比率は最初は空', pg.input_value('[data-c=a]') == '')
    pg.fill('#cTot', '140'); pg.fill('[data-c=b]', '1.5')
    check('カラー剤の比率が空なら計算しない', '総量と比率を入れると' in pg.inner_text('#cres'))
    pg.fill('[data-c=a]', '1'); pg.focus('[data-c=b]')
    res = pg.inner_text('#cres').replace('\n', ' ')
    check('140g・1：1.5 → 56g＋84g', '56' in res and '84' in res and '140' in res, res)
    check('打っている欄からカーソルが飛ばない', pg.evaluate("document.activeElement.dataset.c") == 'b')

    # 8N を2、6/0 を1 → 37g・19g（合わせて56g）
    pg.fill('[data-m=name][data-i="0"]', '8N'); pg.fill('[data-m=r][data-i="0"]', '2')
    pg.click('#cAddMix'); pg.wait_for_timeout(100)
    check('剤を足すと名前の欄に入る', pg.evaluate("document.activeElement.dataset.m") == 'name')
    pg.fill('[data-m=name][data-i="1"]', '6/0'); pg.fill('[data-m=r][data-i="1"]', '1')
    g0, g1 = pg.inner_text('#cg0'), pg.inner_text('#cg1')
    check('剤ごとの g（37g・19g で合計56g）', g0 == '37g' and g1 == '19g', (g0, g1))
    pg.screenshot(path=OUT + 'color_calc.png', full_page=True)

    # オキシの濃度：ボタンで選ぶ・打ち込む・もう一度押すと外す
    pg.click('[data-ox="6"]'); pg.wait_for_timeout(100)
    check('6%を押すと結果に「オキシ6%」', 'オキシ6%' in pg.inner_text('#cres') and pg.input_value('#cOx') == '6' and 'on' in pg.get_attribute('[data-ox="6"]', 'class'))
    pg.fill('#cOx', '3'); check('打ち込むと 3% のボタンに色', 'on' in pg.get_attribute('[data-ox="3"]', 'class') and 'on' not in pg.get_attribute('[data-ox="6"]', 'class') and 'オキシ3%' in pg.inner_text('#cres'))
    pg.click('[data-ox="3"]'); pg.wait_for_timeout(100)
    check('もう一度押すと外れる', pg.input_value('#cOx') == '' and 'オキシ%' not in pg.inner_text('#cres'))
    pg.click('[data-ox="6"]'); pg.wait_for_timeout(100)

    # 全角の数字でも計算できる
    pg.fill('#cTot', '１００'); res = pg.inner_text('#cres').replace('\n', ' ')
    check('全角の数字でも計算（100g・1：1.5 → 40g＋60g）', '40' in res and '60' in res, res)
    pg.fill('#cTot', '140')

    # 施術記録に入れる → 覚える
    pg.fill('#cMemo', '根元'); pg.click('#cSave'); pg.wait_for_timeout(200)
    saved = pg.inner_text('.csaved')
    check('施術記録に入れる薬剤を覚える', '根元：8N 37g・6/0 19g（割合 2：1） ＋ オキシ6%（1.5倍）84g（総量140g）' in saved, saved.replace('\n', ' '))

    # 入れた値は、ほかのタブに行って戻っても残る
    pg.click('nav.tabs button[data-tab=cust]'); pg.wait_for_timeout(100); pg.click('nav.tabs button[data-tab=calc]'); pg.wait_for_timeout(100)
    check('入れた値が残る', pg.input_value('#cTot') == '140' and pg.input_value('[data-m=name][data-i="1"]') == '6/0')

    # カルテの「＋ 施術を記録」で入れる
    pg.click('nav.tabs button[data-tab=cust]'); pg.wait_for_timeout(100)
    pg.click('[data-open=c1]'); pg.wait_for_timeout(200); pg.click('#addV'); pg.wait_for_timeout(200)
    check('施術記録に「計算した薬剤を入れる」ボタン', pg.locator('#calcIns').count() == 1 and '1件' in pg.inner_text('#calcIns'))
    pg.fill('#v4', '放置 20分'); pg.click('#calcIns'); pg.wait_for_timeout(100)
    chem = pg.input_value('#v4')
    check('使った薬剤の欄に入る（前に書いた分は残す）', chem == '放置 20分\n根元：8N 37g・6/0 19g（割合 2：1） ＋ オキシ6%（1.5倍）84g（総量140g）', repr(chem))
    check('入れたらボタンが消える', pg.locator('#calcIns').count() == 0)
    pv = pg.inner_text('#v4pv').replace('\n', ' ')
    check('入力欄の下に「結果」と同じ枠', pg.locator('#v4pv .cres.mini').count() == 1 and all(w in pv for w in ['根元', 'カラー剤', '割合 2：1', '8N', '37', '6/0', '19', 'オキシ6%', '1.5倍', '84', '合計', '140']), pv)
    pg.fill('#v4', '放置 20分'); pg.wait_for_timeout(50)
    check('文字だけの行は枠にしない', pg.locator('#v4pv .cres.mini').count() == 0)
    pg.click('#cancel'); pg.wait_for_timeout(100)
    # 来店履歴でも枠で出す（文字の行はそのまま）
    pg.click('nav.tabs button[data-tab=calc]'); pg.wait_for_timeout(100); pg.click('#cSave'); pg.wait_for_timeout(100)
    pg.click('nav.tabs button[data-tab=cust]'); pg.wait_for_timeout(100); pg.click('[data-open=c1]'); pg.wait_for_timeout(200); pg.click('#addV'); pg.wait_for_timeout(200)
    pg.select_option('#mrows select >> nth=0', index=1); pg.fill('#v4', '放置 20分'); pg.click('#calcIns'); pg.wait_for_timeout(100)
    pg.click('#form button[type=submit]'); pg.wait_for_timeout(600)
    vis = pg.locator('.visit').first
    check('来店履歴に枠が出る', vis.locator('.cres.mini').count() == 1 and '1.5倍' in vis.inner_text() and '薬剤：放置 20分' in vis.inner_text(), vis.inner_text().replace('\n', ' '))
    vis.screenshot(path=OUT + 'chem_history.png')
    pg.click('#addV'); pg.wait_for_timeout(200)
    check('一度入れたら、次の記録にはもう出ない', pg.locator('#calcIns').count() == 0)
    pg.click('#cancel')

    # 消す・1種類だけ
    pg.click('nav.tabs button[data-tab=calc]'); pg.wait_for_timeout(100)
    pg.click('#cClear'); pg.wait_for_timeout(100)
    check('入力を消す', pg.input_value('#cOx') == '' and pg.input_value('#cTot') == '' and pg.locator('.cmx').count() == 1)
    check('消したあともカラー剤の比率は空', pg.input_value('[data-c=a]') == '')
    pg.fill('#cTot', '150'); pg.fill('[data-c=a]', '1'); pg.fill('[data-c=b]', '2'); res = pg.inner_text('#cres').replace('\n', ' ')
    check('1種類（150g・1：2 → 50g＋100g）', '50' in res and '100' in res, res)
    print('errs', errs); check('エラーなし', not errs, errs)
    b.close()

print('\n' + ('すべてOK' if not fails else 'NG: ' + ', '.join(fails)))
if fails: raise SystemExit(1)
