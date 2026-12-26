# 用 data/raw/ 的 momo 快照更新網站價格（只動價格，不新增品項、不碰成分）。
# 用法：python3 scripts/update_prices.py
# 規則：
# - 只採用最新一份快照往前 14 天內看到的售價；看不到的規格不顯示，整款都看不到就標 gone（不列入推薦）。
# - 每個售價附上看到的日期，以及跟過去 90 天快照的比較基準（中位數）。
# - data/site_map.json 記錄「網站品項 id → momo i_code」。id 固定不變，使用者的收藏才不會失效；
#   新賣場的品牌＋名稱與已知賣場相同時，自動加入對照表。
import re, json, glob, statistics, datetime as dt, sys
HTML, MAP = 'public/index.html', 'data/site_map.json'
WINDOW, HIST = 14, 90
# 品名寫法特殊、自動解析會算錯入數的賣場：i_code -> 入數
PACKS = {'7890953': 24}
src = open('scripts/gen_site.py', encoding='utf-8').read()
ns = {'re': re}
exec(src[src.index('def bkey'):src.index('groups=')], ns)  # 共用 gen_site.py 的品牌、品名整理函式
AL = {}
exec(re.search(r'^AL=.*$', src, re.M)[0], ns); AL = ns['AL']

snaps = {}
for f in sorted(glob.glob('data/raw/momo_*.json')):
    d = re.search(r'(\d{4}-\d\d-\d\d)', f)[1]
    snaps[d] = {x['id']: x for x in json.load(open(f, encoding='utf-8'))}
D = dt.date.fromisoformat
last = max(snaps)
if len(snaps) > 1:
    before = sorted(snaps)[-2]
    if len(snaps[last]) < .6 * len(snaps[before]):
        sys.exit(f'{last} 只有 {len(snaps[last])} 筆，前次 {len(snaps[before])} 筆，可能沒抓完整，不更新網站')
recent = [d for d in sorted(snaps, reverse=True) if (D(last) - D(d)).days <= WINDOW]
smap = json.load(open(MAP, encoding='utf-8'))

gk = lambda x: (x['f'], ns['bkey'](AL.get(x['brand'], x['brand'])), ns['key'](x['name']))
allx = {}
for d in sorted(snaps): allx.update(snaps[d])
known = {c: i for i, cs in smap.items() for c in cs}
keys = {}
for c, i in known.items():
    if c in allx: keys.setdefault(gk(allx[c]), set()).add(i)
added = []
for d in recent:
    for c, x in snaps[d].items():
        if c in known or x['rx'] or not x['total_kg']: continue
        k = gk(x); ids = keys.get(k, ())
        if len(ids) == 1 and len(k[2]) >= 4:
            i = next(iter(ids)); smap[i].append(c); known[c] = i; added.append((i, c, x['name'][:40]))

def size(x):
    pk = PACKS.get(x['id'], x['packs'])
    return (round(x['unit_kg'] * pk, 2),) if x['f'] == 'dry' else (round(x['unit_kg'] * 1000), pk)
px = {}
for i, codes in smap.items():
    best = {}
    for c in codes:
        d = next((d for d in recent if c in snaps[d]), None)
        if not d or not snaps[d][c]['total_kg']: continue
        x = snaps[d][c]; k = size(x)
        old = [(e, snaps[e][c]['price']) for e in sorted(snaps) if e < d and (D(d) - D(e)).days <= HIST and c in snaps[e] and size(snaps[e][c]) == k]
        base = round(statistics.median(p for _, p in old)) if old else 0
        row = dict(k=list(k), p=x['price'], d=d[5:].replace('-', '/').lstrip('0'), dd=d)
        if x['f'] == 'wet' and ns['pouch'](x['name']): row['po'] = 1
        if base: row['b'] = base; row['bn'] = len(old); row['bd'] = old[0][0][5:].replace('-', '/').lstrip('0'); row['lo'] = min(p for _, p in old)
        if k not in best or x['price'] < best[k]['p']: best[k] = row
    if best: px[i] = [best[k] for k in sorted(best)]
html = open(HTML, encoding='utf-8').read()
J = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))
block = f'// PRICE:BEGIN 由 scripts/update_prices.py 產生，請勿手改\nconst PRICE_DATE={J(last)};\nconst PX={J(px)};\n// PRICE:END'
html, n = re.subn(r'// PRICE:BEGIN[\s\S]*?// PRICE:END', lambda m: block, html)
if n != 1: sys.exit('找不到 PRICE 區塊')
open(HTML, 'w', encoding='utf-8').write(html)
json.dump(smap, open(MAP, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
rows = [r for v in px.values() for r in v]; cmp_ = [r for r in rows if r.get('b')]
print(f'快照 {last}：{len(px)}/{len(smap)} 款有兩週內售價，{len(rows)} 個規格')
print('比近期便宜 10% 以上', sum(r['p'] <= .9 * r['b'] for r in cmp_), '｜漲 10% 以上', sum(r['p'] >= 1.1 * r['b'] for r in cmp_))
print('自動加入對照', len(added), *(f'\n  {a}' for a in added))
