"""Reads the public vote numbers of the server from both list sites and keeps a running total.

The sites set their counters back to zero every month, so the total adds up what was gained since the last check.
usage: python votes.py <votes.json> <history.json>
"""
import json, re, sys, time, urllib.request
from datetime import datetime, timezone

SITES = {
    'mp': ('https://minecraft-mp.com/server-s369161', r'Vote\(s\)</strong></td>\s*<td>\s*([\d,]+)'),
    'ms': ('https://minecraftservers.org/server/698517', r'>\s*Votes\s*</div>\s*<div[^>]*>\s*([\d,]+)'),
}


def load(path, empty):
    try:
        with open(path, encoding='utf-8') as f: return json.load(f)
    except FileNotFoundError:
        return empty


def read(url, pattern):
    for wait in (0, 5, 15):
        time.sleep(wait)
        try:
            q = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (compatible; vote-counter/1.0)', 'Accept': 'text/html'})
            with urllib.request.urlopen(q, timeout=30) as r: page = r.read().decode('utf-8', 'replace')
            m = re.search(pattern, page)
            if m: return int(m.group(1).replace(',', ''))
            print(url, 'number not found on the page')
        except Exception as e:
            print(url, e)
    return None


data = load(sys.argv[1], {'total': 0, 'sites': {}})
now = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
for key, (url, pattern) in SITES.items():
    old = data['sites'].get(key, {'now': 0, 'all': 0, 'checked': None})
    n = read(url, pattern)
    if n is not None:    # a site that did not answer keeps its last number
        old['all'] += n - old['now'] if n >= old['now'] else n
        old['now'], old['checked'] = n, now
    data['sites'][key] = old
data['total'] = sum(s['all'] for s in data['sites'].values())
data['updated'] = now
with open(sys.argv[1], 'w', encoding='utf-8') as f: json.dump(data, f, indent=1)

history = load(sys.argv[2], {})
history.setdefault(now[:10], data['total'])
with open(sys.argv[2], 'w', encoding='utf-8') as f: json.dump(history, f, indent=1)
print(json.dumps(data))
if all(s['checked'] != now for s in data['sites'].values()): sys.exit('no site could be read')
