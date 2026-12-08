# App Store の検索順位を調べて記録する（GitHub Actions の ranks.yml から毎朝動く）
# 使い方：python3 scripts/ranks.py <記録のフォルダ>
#   フォルダの ranks.json（これまでの記録）に今日の順位を足し、README.md（表）を作り直す。
# 順位は Apple の iTunes Search API（日本のストア・上から200件）で調べる。200件に入らなければ「圏外」。
import json, os, sys, time, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone

APP_ID = 6838323418  # 美容室カルテ
LIMIT = 200
HERE = os.path.dirname(os.path.abspath(__file__))
# App Store のキーワードに、よく検索されそうな言葉を足す
EXTRA = ['美容室カルテ', '美容室 カルテ', '美容室', 'カルテ', '顧客カルテ', '美容室 顧客管理', '美容室 予約',
         'サロン 予約', 'サロン 顧客管理', '美容師 アプリ', 'ヘアカラー 計算']


def keywords():
    words = []
    for lang in ('ja', 'en-US'):  # 英語（アメリカ）のページの言葉も、日本のストアで調べる
        try:
            with open(os.path.join(HERE, '..', 'fastlane', 'metadata', lang, 'keywords.txt'), encoding='utf-8') as f:
                words += [w.strip() for w in f.read().split(',') if w.strip()]
        except OSError:
            pass
    out = []
    for w in EXTRA + words:
        if w not in out:
            out.append(w)
    return out


def rank(term):
    q = urllib.parse.urlencode({'term': term, 'country': 'jp', 'entity': 'software',
                                'lang': 'ja_jp', 'limit': LIMIT})
    for i in range(4):
        try:
            with urllib.request.urlopen('https://itunes.apple.com/search?' + q, timeout=30) as r:
                res = json.load(r).get('results', [])
            for n, x in enumerate(res, 1):
                if x.get('trackId') == APP_ID:
                    return n
            return None  # 圏外
        except Exception as e:  # 混んでいるときは待ってやり直す
            print('retry', term, e, file=sys.stderr)
            time.sleep(20 * (i + 1))
    return 'err'


BARS = '▁▂▃▄▅▆▇█'


def spark(vals):
    nums = [v for v in vals if isinstance(v, int)]
    if not nums:
        return ''
    lo, hi = min(nums), max(nums)
    s = ''
    for v in vals:
        if not isinstance(v, int):
            s += '·'
        elif hi == lo:
            s += BARS[-1]
        else:  # 順位は小さいほど上なので、棒は高くする
            s += BARS[round((hi - v) / (hi - lo) * (len(BARS) - 1))]
    return s


def main(folder):
    path = os.path.join(folder, 'ranks.json')
    try:
        with open(path, encoding='utf-8') as f:
            data = json.load(f)
    except (OSError, ValueError):
        data = {}
    jst = timezone(timedelta(hours=9))
    today = datetime.now(jst).date()
    day = today.isoformat()
    words = keywords()
    rec = {}
    for i, w in enumerate(words):
        if i:
            time.sleep(4)  # Apple の決まり（1分に20回くらいまで）を守る
        rec[w] = rank(w)
        print(w, rec[w])
    # 調べられなかった言葉は、同じ日の前の記録を残す
    old = data.get(day, {})
    for w, v in rec.items():
        if v == 'err' and w in old:
            rec[w] = old[w]
    data[day] = rec
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=1, sort_keys=True)

    def at(d, w):
        v = data.get(d.isoformat(), {}).get(w, 'none')
        return v

    def show(v):
        return f'**{v}位**' if isinstance(v, int) else ('圏外' if v is None else '–')

    days30 = [today - timedelta(days=k) for k in range(29, -1, -1)]
    days30 = [d for d in days30 if d.isoformat() >= min(data)]  # 記録を始める前の日は出さない
    rows = []
    for w in words:
        t = at(today, w)
        y = at(today - timedelta(days=1), w)
        if isinstance(t, int) and isinstance(y, int):
            diff = '' if t == y else (f'↑{y - t}' if t < y else f'↓{t - y}')
        elif isinstance(t, int) and y is None:
            diff = 'ランクイン'
        elif t is None and isinstance(y, int):
            diff = '圏外へ'
        else:
            diff = ''
        w7 = at(today - timedelta(days=7), w)
        best = [v.get(w) for v in data.values() if isinstance(v.get(w), int)]
        hist = [at(d, w) for d in days30]
        rows.append((t if isinstance(t, int) else 9999, w,
                     f'| {w} | {show(t)} | {diff} | {show(w7).replace("**", "")} | '
                     f'{(str(min(best)) + "位") if best else "–"} | {spark(hist)} |'))
    rows.sort(key=lambda r: (r[0], words.index(r[1])))
    lines = [
        '# 美容室カルテ App Store の検索順位', '',
        f'キーワードで検索したとき、美容室カルテが何番目に出るか。毎朝6時半ごろ、自動で調べて記録します。', '',
        f'最新：{day}（記録 {len(data)}日分）', '',
        '| キーワード | 今日 | 前日比 | 7日前 | 最高 | この30日 |',
        '|:--|--:|--:|--:|--:|:--|',
    ] + [r[2] for r in rows] + [
        '',
        f'- Apple が公開している検索の仕組み（iTunes Search API）で調べた順位です。iPhone の App Store で実際に検索したときの順位とは、少し違うことがあります。',
        f'- 上から{LIMIT}番目までに入らないときは「圏外」です。順位のよい順に並べています。',
        '- 「この30日」は棒が高いほど上の順位（· は圏外か、記録なし）。',
        '- 調べる言葉は App Store のキーワード（fastlane/metadata/ja と en-US の keywords.txt）と scripts/ranks.py の EXTRA です。',
    ]
    with open(os.path.join(folder, 'README.md'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else '.')
