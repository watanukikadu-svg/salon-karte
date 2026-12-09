# 使っているお店の数を毎朝記録する（GitHub Actions の usage.yml から動く）
# 使い方：python3 scripts/usage.py <記録のフォルダ>
#   フォルダの usage.json（これまでの記録）に今日の数を足し、README.md（表）を作り直す。
# 数はサーバーの usage_counts（supabase/migrations/usage_counts.sql）から。ログインの記録の端末で分ける。
import json, os, re, sys, urllib.request
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
# 数えないお店（自分のお店など）の id
EXCLUDE = [
    'be7b3652-3550-4de3-9f46-3528cedf995a',  # STAYGOLD
    'd36fdea0-ee16-41a4-bb1b-70c8aa243b07',  # Test（test）
    '72878090-6f8c-400a-a02c-d415944ca50b',  # Test（testjohndoe）
]
KINDS = [('ios_app', 'iPhoneアプリ'), ('pc', 'PC'), ('web_phone', 'スマホのブラウザ'),
         ('android_app', 'Androidアプリ'), ('other', 'その他')]


def fetch():
    src = open(os.path.join(HERE, '..', 'index.html'), encoding='utf-8').read()
    url = re.search(r"const SB_URL = '([^']+)'", src).group(1)
    key = re.search(r"const SB_KEY = '([^']+)'", src).group(1)
    req = urllib.request.Request(url + '/rest/v1/rpc/usage_counts', method='POST',
                                 data=json.dumps({'exclude': EXCLUDE}).encode(),
                                 headers={'apikey': key, 'Authorization': 'Bearer ' + key,
                                          'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def table(data):
    days = sorted(data, reverse=True)
    last = data[days[0]]
    used = [k for k, _ in KINDS if any(data[d]['active'][w]['by'].get(k) for d in days for w in ('1d', '7d', '30d'))]
    names = dict(KINDS)
    lines = [
        '# 美容室カルテ 使っているお店の数', '',
        '毎朝6時半ごろ、自動で数えて記録します。自分のお店（STAYGOLD）と「Test」のお店は数えていません。', '',
        f'最新：{days[0]}（記録 {len(days)}日分）', '',
        '## 今の数', '',
        '| | この1日 | この7日 | この30日 |', '|:--|--:|--:|--:|',
        '| **使ったお店** | ' + ' | '.join(f"**{last['active'][w]['all']}**" for w in ('1d', '7d', '30d')) + ' |',
    ] + [f'| {names[k]} | ' + ' | '.join(str(last['active'][w]['by'].get(k, 0)) for w in ('1d', '7d', '30d')) + ' |'
         for k in used] + [
        '', f"登録されているお店：{last['salons']}店", '',
        '## 毎日の記録', '',
        '| 日付 | 使ったお店 | ' + ' | '.join(names[k] for k in used) + ' | 7日 | 30日 | 新しいお店 | 全部のお店 |',
        '|:--|--:|' + '--:|' * len(used) + '--:|--:|--:|--:|',
    ]
    for d in days:
        x = data[d]
        a = x['active']
        lines.append(f"| {d} | **{a['1d']['all']}** | " + ' | '.join(str(a['1d']['by'].get(k, 0)) for k in used)
                     + f" | {a['7d']['all']} | {a['30d']['all']} | {x['new_1d']} | {x['salons']} |")
    lines += [
        '',
        '- 「使ったお店」は、その期間にアプリやサイトを開いたお店の数です（ログインの記録から数えます）。',
        '- 1つのお店が iPhone と PC の両方で使うと、それぞれに1つずつ数えます（「使ったお店」には1つ）。',
        '- ログアウトした端末は数えられないので、少なめに出ることがあります。',
        '- 「新しいお店」は前の日の朝から始めたお店の数（お試しも入ります）。',
        '- 数えないお店は scripts/usage.py の EXCLUDE に足せます。',
    ]
    return '\n'.join(lines) + '\n'


def main(folder):
    path = os.path.join(folder, 'usage.json')
    try:
        with open(path, encoding='utf-8') as f:
            data = json.load(f)
    except (OSError, ValueError):
        data = {}
    day = datetime.now(timezone(timedelta(hours=9))).date().isoformat()
    data[day] = fetch()
    print(day, data[day])
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=1, sort_keys=True)
    with open(os.path.join(folder, 'README.md'), 'w', encoding='utf-8') as f:
        f.write(table(data))


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else '.')
