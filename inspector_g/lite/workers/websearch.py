"""Exact-phrase web search through DuckDuckGo's HTML endpoint (standard library only).

Usage: websearch.py VALUE. One request, no retries: when the search engine answers with a challenge or anomaly
page (captcha or rate limit) the worker reports "blocked" and never tries to bypass it.
"""
import html
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

UA = 'Mozilla/5.0 (X11; Linux x86_64; rv:128.0) Gecko/20100101 Firefox/128.0'
LINK = re.compile(r'<a rel="nofollow" class="result__a" href="([^"]+)">(.*?)</a>', re.S)
SNIPPET = re.compile(r'class="result__snippet"[^>]*>(.*?)</a>', re.S)
TAG = re.compile(r'<[^>]+>')

query = urllib.parse.urlencode({'q': f'"{sys.argv[1]}"', 'kl': 'wt-wt'})
request = urllib.request.Request(f'https://html.duckduckgo.com/html/?{query}', headers={'User-Agent': UA})
try:
    with urllib.request.urlopen(request, timeout=20) as reply:
        status, page = reply.status, reply.read(2_000_000).decode('utf-8', 'replace')
except urllib.error.HTTPError as error:
    status, page = error.code, ''
except Exception:  # noqa: BLE001
    print(json.dumps({'state': 'unreachable', 'results': []}))
    raise SystemExit(0)

if status != 200 or 'anomaly-modal' in page or 'challenge-form' in page or 'captcha' in page.lower():
    print(json.dumps({'state': 'blocked', 'results': []}))
    raise SystemExit(0)

results, seen = [], set()
snippets = SNIPPET.findall(page)
for index, (href, title) in enumerate(LINK.findall(page)):
    target = urllib.parse.parse_qs(urllib.parse.urlparse(html.unescape(href)).query).get('uddg', [''])[0]
    if not target.startswith(('https://', 'http://')) or target in seen or 'duckduckgo.com' in target:
        continue
    seen.add(target)
    text = html.unescape(TAG.sub('', snippets[index])) if index < len(snippets) else ''
    results.append({'url': target, 'title': html.unescape(TAG.sub('', title)).strip()[:200], 'snippet': text.strip()[:300]})
    if len(results) == 20:
        break
print(json.dumps({'state': 'ok', 'results': results}))
