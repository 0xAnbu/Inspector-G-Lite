"""Breach exposure of an email from XposedOrNot and LeakCheck public APIs (no keys; standard library only).

Usage: leaks.py EMAIL. Only breach names and dates are printed; exposed fields and passwords never are.
"""
import json
import sys
import urllib.error
import urllib.parse
import urllib.request

UA = 'Inspector-G/1.0 (+local OSINT workstation)'
email = urllib.parse.quote(sys.argv[1], safe='')
checked, sources = [], {}


def get(url):
    request = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept': 'application/json'})
    try:
        with urllib.request.urlopen(request, timeout=25) as reply:
            return json.loads(reply.read(4_000_000))
    except urllib.error.HTTPError as error:
        return json.loads(error.read(100_000) or b'{}') if error.code == 404 else None
    except Exception:  # noqa: BLE001 - an unreachable service is reported as not checked
        return None


xon = get(f'https://api.xposedornot.com/v1/check-email/{email}')
if isinstance(xon, dict) and ('breaches' in xon or xon.get('Error') == 'Not found'):
    checked.append('XposedOrNot')
    for group in xon.get('breaches') or []:
        for name in group if isinstance(group, list) else []:
            sources.setdefault(str(name), {'name': str(name), 'date': None, 'via': []})['via'].append('XposedOrNot')

leakcheck = get(f'https://leakcheck.io/api/public?check={email}')
if isinstance(leakcheck, dict) and (leakcheck.get('success') or leakcheck.get('error') == 'Not found'):
    checked.append('LeakCheck')
    for source in leakcheck.get('sources') or []:
        if isinstance(source, dict) and source.get('name'):
            entry = sources.setdefault(str(source['name']), {'name': str(source['name']), 'date': None, 'via': []})
            entry['date'] = entry['date'] or source.get('date')
            entry['via'].append('LeakCheck')

print(json.dumps({'checked': checked, 'sources': list(sources.values())}))
