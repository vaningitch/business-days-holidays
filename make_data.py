"""Builds holidays.json for the Business Days Mac app.

Run by GitHub Actions monthly and on 30 November (see .github/workflows/update.yml),
always with the newest python-holidays release, so newly announced holidays flow in
without rebuilding the app. Can also be run by hand:  pip install holidays && python make_data.py
"""
import datetime as dt
import json
import holidays

TODAY = dt.date.today()
Y0, Y1 = 2020, TODAY.year + 9

# Month by which each government has normally announced NEXT year's holidays.
# After that month, next year is treated as official (not "estimated") in the app.
# NY/NYSE/AU follow fixed rules in law, so they are official well ahead.
ANNOUNCED_BY_MONTH = {'HK': 6, 'SG': 7, 'MY': 9, 'PH': 10, 'ID': 10, 'VN': 11}
RULE_BASED = {'NY', 'NYSE', 'AU'}

MARKETS = [
    ('HK', 'Hong Kong', '🇭🇰', 'HK general holidays (bank holidays)'),
    ('NY', 'New York', '🇺🇸', 'US Federal Reserve bank holidays (New York banking days)'),
    ('NYSE', 'New York (NYSE)', '🇺🇸', 'New York Stock Exchange trading holidays'),
    ('SG', 'Singapore', '🇸🇬', 'Singapore gazetted public holidays'),
    ('PH', 'Philippines', '🇵🇭', 'Regular holidays + special non-working days'),
    ('ID', 'Indonesia', '🇮🇩', 'Libur nasional + cuti bersama (Jakarta)'),
    ('VN', 'Vietnam', '🇻🇳', 'Public holidays incl. Tet and swapped days (civil-service schedule)'),
    ('MY', 'Malaysia', '🇲🇾', 'Kuala Lumpur public holidays incl. replacement days'),
    ('AU', 'Australia (Sydney)', '🇦🇺', 'New South Wales public holidays + NSW Bank Holiday'),
]


def fetch(mid, y):
    if mid == 'NY':
        return holidays.financial_holidays('XFED', years=y, language='en_US')
    if mid == 'NYSE':
        return holidays.financial_holidays('XNYS', years=y, language='en_US')
    kw = {
        'HK': dict(categories=('public', 'optional'), language='en_HK'),
        'SG': dict(language='en_US'),
        'PH': dict(language='en_US'),
        'ID': dict(categories=('public', 'government'), language='en_US'),
        'VN': dict(language='en_US'),
        'MY': dict(subdiv='14', language='en_US'),
        'AU': dict(subdiv='NSW', categories=('public', 'bank'), language='en_US'),
    }[mid]
    return holidays.country_holidays(mid, years=y, **kw)


def confirmed_through(mid):
    if mid in RULE_BASED:
        return TODAY.year + 5
    return TODAY.year + (1 if TODAY.month >= ANNOUNCED_BY_MONTH[mid] else 0)


# Corrections from official announcements that python-holidays may not have yet.
# Each is only applied if the library does not already have a holiday on that date.
ADD = {
    'VN': [('2026-11-23', 'Day off (swapped, work Sat 28 Nov)')]
          + [(f'{y}-07-27', 'Fatherland Gratitude Day (War Invalids and Martyrs Day)') for y in range(2027, 2100)],
    'MY': [('2027-06-08', 'Awal Muharram (replacement)')],
}
# Philippines: Eid dates are proclaimed late. Until the library has a firm date, use these estimates.
PH_EID_ESTIMATES = {2027: [('2027-03-10', "Eid'l Fitr (estimated, pending proclamation)"),
                           ('2027-05-17', "Eid'l Adha (estimated, pending proclamation)")]}


def build():
    out = {'generated': dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%MZ'),
           'source': f'python-holidays {holidays.__version__} + official announcements',
           'firstYear': Y0, 'lastYear': Y1, 'markets': []}
    for mid, name, flag, detail in MARKETS:
        days = {}
        for y in range(Y0, Y1 + 1):
            for d, n in fetch(mid, y).items():
                k = d.isoformat()
                days[k] = (days[k] + '; ' + n) if k in days and n not in days[k] else n
        for k, n in ADD.get(mid, []):
            if Y0 <= int(k[:4]) <= Y1 and k not in days:
                days[k] = n
        if mid == 'PH':
            for y, est in PH_EID_ESTIMATES.items():
                firm = [k for k, n in days.items() if k.startswith(str(y)) and 'eid' in n.lower()
                        and 'estimated' not in n.lower()]
                if not firm:
                    for k in [k for k, n in days.items() if k.startswith(str(y)) and 'eid' in n.lower()]:
                        days.pop(k)
                    days.update(dict(est))
        conf = confirmed_through(mid)
        hol = []
        for k in sorted(days):
            n = days[k]
            e = {'d': k, 'n': n.replace(' (estimated)', '')}
            if int(k[:4]) > conf or 'estimated' in n.lower():
                e['e'] = 1
            hol.append(e)
        out['markets'].append({'id': mid, 'name': name, 'flag': flag, 'detail': detail,
                               'confirmedThrough': conf, 'holidays': hol})
    return out


def validate(data):
    """Refuse to publish anything that looks broken. The app runs the same checks."""
    ids = [m['id'] for m in data['markets']]
    assert ids == [m[0] for m in MARKETS], ids
    for m in data['markets']:
        assert len(m['holidays']) >= 100, (m['id'], len(m['holidays']))
        for y in (TODAY.year, TODAY.year + 1):
            wk = [h for h in m['holidays'] if h['d'].startswith(str(y))
                  and dt.date.fromisoformat(h['d']).weekday() < 5]
            assert 5 <= len(wk) <= 40, (m['id'], y, len(wk))


if __name__ == '__main__':
    data = build()
    validate(data)
    with open('holidays.json', 'w') as f:
        json.dump(data, f, ensure_ascii=False, indent=0)
    for m in data['markets']:
        print(m['id'], len(m['holidays']), 'confirmed through', m['confirmedThrough'])
