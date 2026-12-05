"""WhatsMyName checker (standard library only; runs inside the engine sandbox).

Usage: whatsmyname.py DATA ACCOUNT NSFW(0|1). Prints one JSON object with the found profile URLs.
Sites marked invalid, archived or behind anti-bot protection are skipped: they give false results.
"""
from concurrent.futures import ThreadPoolExecutor
import json
import sys
import urllib.error
import urllib.parse
import urllib.request

UA = 'Mozilla/5.0 (X11; Linux x86_64; rv:128.0) Gecko/20100101 Firefox/128.0'
data, account, nsfw = sys.argv[1], sys.argv[2], sys.argv[3] == '1'
with open(data, encoding='utf-8') as handle:
    sites = [site for site in json.load(handle)['sites']
             if site.get('valid', True) and site['cat'] != 'archived' and not site.get('protection')
             and (nsfw or site['cat'] != 'xx NSFW xx')]


def check(site):
    name = account
    for char in site.get('strip_bad_char', ''):
        name = name.replace(char, '')
    url = site['uri_check'].replace('{account}', urllib.parse.quote(name, safe=''))
    body = site.get('post_body')
    request = urllib.request.Request(url, data=body.replace('{account}', name).encode() if body else None,
                                     headers={'User-Agent': UA, **site.get('headers', {})})
    try:
        with urllib.request.urlopen(request, timeout=12) as reply:
            code, text = reply.status, reply.read(500_000).decode('utf-8', 'replace')
    except urllib.error.HTTPError as error:
        code, text = error.code, (error.read(500_000) if error.fp else b'').decode('utf-8', 'replace')
    except Exception:  # noqa: BLE001 - any network failure only means this site was not checked
        return None
    missing = code == site['m_code'] and site['m_string'] and site['m_string'] in text
    if code == site['e_code'] and site['e_string'] in text and not missing:
        return {'site': site['name'], 'url': site.get('uri_pretty', site['uri_check']).replace('{account}', name)}
    return False


with ThreadPoolExecutor(24) as pool:
    results = list(pool.map(check, sites))
print(json.dumps({'total': len(sites), 'checked': sum(result is not None for result in results),
                  'found': [result for result in results if result]}))
