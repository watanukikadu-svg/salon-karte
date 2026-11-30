# 顧客カルテの「来店予定順」：これからの予約（今日以降・まだ来店していない）がある人だけを、予約の日時が近い順に出す
# python3 test/sort_next_booking.py（リポジトリの一番上で）
import os, glob
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
INDEX = 'file://' + os.path.join(ROOT, 'index.html')
OUT = os.path.join(HERE, 'out') + '/'; os.makedirs(OUT, exist_ok=True)
_exe = glob.glob('/opt/pw-browsers/chromium*/chrome-linux*/chrome'); LAUNCH = dict(executable_path=_exe[0]) if _exe else {}
from playwright.sync_api import sync_playwright
MOCK = open(os.path.join(HERE, 'mock-supabase.js')).read()
SEED = """
(()=>{const d=window.__db;const L=n=>{const x=new Date();x.setDate(x.getDate()+n);return x.getFullYear()+'-'+String(x.getMonth()+1).padStart(2,'0')+'-'+String(x.getDate()).padStart(2,'0')};
[['c2','鈴木 結衣','すずき ゆい'],['c3','高橋 陽菜','たかはし ひな'],['c4','伊藤 美月','いとう みづき'],['c5','渡辺 葵','わたなべ あおい']].forEach(([id,n,k])=>d.customers.push({id,salon_id:'s1',name:n,kana:k,tel:'',birthday:null,hair:'',allergy:'',memo:'',face_path:null}));
const bk=(id,c,day,t,st)=>d.bookings.push({id,salon_id:'s1',customer_id:c,stylist_id:'st1',booked_on:L(day),start_time:t,duration_min:60,menu_names:['カット'],price:4800,status:st||'booked',memo:''});
bk('b1','c3',5,'10:00'); bk('b2','c2',0,'14:00'); bk('b3','c2',20,'11:00'); bk('b4','c4',-1,'10:00'); bk('b5','c1',0,'09:00','done'); bk('b6','c5',1,'16:30');
})();"""
fails = []
def check(name, ok, extra=''):
    print(('OK  ' if ok else 'NG  ') + name, extra)
    if not ok: fails.append(name)

with sync_playwright() as p:
    b = p.chromium.launch(**LAUNCH); pg = b.new_page(viewport={'width': 390, 'height': 844})
    errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.route('**/supabase-js@*/**', lambda r: r.fulfill(body=MOCK + SEED, content_type='application/javascript'))
    pg.route('**/fonts.googleapis.com/**', lambda r: r.fulfill(body='', content_type='text/css'))
    pg.goto(INDEX); pg.wait_for_timeout(600)
    sorts = pg.eval_on_selector_all('.sorts button', 'bs => bs.map(b => b.innerText.trim())')
    check('並び替えのボタン：最終来店日の右に「来店予定順」', sorts == ['ふりがな順', '最終来店日', '来店予定順', '誕生日が近い順'], sorts)
    pg.click('[data-sort=next]'); pg.wait_for_timeout(200)
    names = pg.eval_on_selector_all('#clist .nm', 'e => e.map(x => x.innerText)')
    check('予約の近い順・予約がある人だけ（来店済み・過ぎた予約は数えない）', names == ['鈴木 結衣', '渡辺 葵', '高橋 陽菜'], names)
    rights = pg.eval_on_selector_all('#clist .last', 'e => e.map(x => x.innerText.replace(/\\n/g, " "))')
    check('右に予約の日時と、あと何日', '14:00' in rights[0] and '今日' in rights[0] and '明日' in rights[1] and 'あと5日' in rights[2], rights)
    check('行の絞り込みは出さない', pg.locator('#kana').is_hidden())
    pg.screenshot(path=OUT + 'sort_next_booking.png')
    # 最終来店日：前回の日付の下に「◯日前」
    pg.evaluate("(()=>{const L=n=>{const x=new Date();x.setDate(x.getDate()+n);return x.getFullYear()+'-'+String(x.getMonth()+1).padStart(2,'0')+'-'+String(x.getDate()).padStart(2,'0')};[['c2',0],['c3',-1],['c4',-12]].forEach(([c,n],i)=>__db.visits.push({id:'v'+i,salon_id:'s1',customer_id:c,stylist_id:'st1',visited_on:L(n),visited_at:'10:00',price:4800}))})()")
    pg.click('nav.tabs button[data-tab=admin]'); pg.click('#reload'); pg.wait_for_timeout(300); pg.click('nav.tabs button[data-tab=cust]'); pg.click('[data-sort=last]'); pg.wait_for_timeout(200)
    rights = pg.eval_on_selector_all('#clist .last', 'e => e.map(x => x.innerText.replace(/\\n/g, " "))')
    check('最終来店日：今日・昨日・◯日前', len(rights) == 3 and rights[0].endswith('今日') and rights[1].endswith('昨日') and rights[2].endswith('12日前'), rights)
    pg.click('[data-sort=kana]'); pg.wait_for_timeout(200)
    check('ふりがな順は今までどおり（日付だけ）', '日前' not in pg.inner_text('#clist'))
    pg.click('[data-sort=next]'); pg.wait_for_timeout(100)
    pg.evaluate("__db.bookings.length = 0"); pg.click('nav.tabs button[data-tab=admin]'); pg.click('#reload'); pg.wait_for_timeout(300)
    pg.click('nav.tabs button[data-tab=cust]'); pg.wait_for_timeout(200)
    check('予約がだれにもないときの案内', '予約が入っているお客様がいません' in pg.inner_text('#clist'), pg.inner_text('#clist'))
    check('エラーなし', not errs, errs)
    b.close()

print('\n' + ('すべてOK' if not fails else 'NG: ' + ', '.join(fails)))
if fails: raise SystemExit(1)
