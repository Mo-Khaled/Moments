"""Read-only audit of the store's Arabic translations, from the backup made by scripts/translation-backup.py.
For each translatable field with English text: no Arabic, outdated Arabic, Arabic that is still English, Egyptian dialect,
Western digits inside Arabic, or a glossary term written another way. -> data/translations/arabic-audit.json + counts.
usage: python scripts/audit-arabic.py [backup folder]"""
import collections
import glob
import html
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
BACKUP = sys.argv[1] if len(sys.argv) > 1 else sorted(p for p in glob.glob(os.path.join(ROOT, 'data', 'backups', 'translations-*')) if os.path.isdir(p))[-1]
AR = re.compile('[؀-ۿ]')
LATIN_WORD = re.compile(r'[A-Za-z]{3,}')
DIALECT = re.compile(r'(?<![؀-ۿ])(?:و|ف)?(مش|ده|دي|دول|إيه|ايه|إزاي|ازاي|اللي|كمان|عشان|علشان|دلوقتي|عايز|عاوز|لسه|مفيش|مينفعش|بيخرج|هنكمّل|ابعتلنا|كلّمنا|تاخد|خد|اختار|بقى|بتاع\w*|متبرشم)(?![؀-ۿ])')
# glossary (docs/arabic-glossary.md): the form the store should use, and the forms it should not
GLOSSARY = [
    (re.compile(r'سياسة (?:الإرجاع|الاسترداد|استرداد الأموال|الإرجاع والاستبدال)'), 'سياسة الاسترجاع'),
    (re.compile(r'شروط الخدمة'), 'الشروط والأحكام'),
    (re.compile(r'تواصل معنا'), 'اتصل بنا'),
]
SKIP_KEYS = re.compile(r'(handle|\.link|\.url|\.image|\.video|\.icon|_url|color|\.id)$', re.I)
# store data with no visible text, or not shown to shoppers
SKIP_TYPES = {'EMAIL_TEMPLATE', 'PACKING_SLIP_TEMPLATE', 'ONLINE_STORE_THEME', 'ONLINE_STORE_THEME_LOCALE_CONTENT'}


def plain(value):
    value = re.sub(r'\{\{.*?\}\}|\{%.*?%\}', ' ', value or '')
    value = html.unescape(re.sub(r'<[^>]+>', ' ', value))
    return re.sub(r'\s+', ' ', value).strip()


rows = []
for path in sorted(glob.glob(os.path.join(BACKUP, '*.json'))):
    kind = os.path.basename(path)[:-5]
    if kind in SKIP_TYPES:
        continue
    for node in json.load(open(path, encoding='utf-8')):
        ar = {t['key']: t for t in node['translations']}
        for c in node['translatableContent']:
            en = plain(c['value'])
            if not en or SKIP_KEYS.search(c['key']) or en.startswith(('shopify://', 'http', '#', '/')) or not LATIN_WORD.search(en):
                continue
            if AR.search(en):  # already Arabic in the default language (a few fields are entered in Arabic)
                continue
            t = ar.get(c['key'])
            a = plain(t['value']) if t else ''
            issues = []
            if not t or not a:
                issues.append('missing')
            else:
                if t.get('outdated'):
                    issues.append('outdated')
                if not AR.search(a):
                    issues.append('still English')
                if DIALECT.search(a):
                    issues.append('dialect')
                if AR.search(a) and re.search(r'[0-9]', a):
                    issues.append('Western digits')
                for wrong, right in GLOSSARY:
                    if wrong.search(a):
                        issues.append(f'glossary: {right}')
            if issues:
                rows.append({'type': kind, 'resource': node['resourceId'], 'key': c['key'], 'digest': c['digest'], 'en': en[:400], 'ar': a[:400], 'issues': issues})

out = os.path.join(ROOT, 'data', 'translations', 'arabic-audit.json')
os.makedirs(os.path.dirname(out), exist_ok=True)
json.dump(rows, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
count = collections.Counter((r['type'], i.split(':')[0]) for r in rows for i in r['issues'])
for (kind, issue), n in sorted(count.items()):
    print(f'{kind:45} {issue:16} {n}')
print('rows', len(rows), '->', out)
