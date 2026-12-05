import json

data = json.load(open('data/analyzed_reviews.json', encoding='utf-8'))

categories = {}
severities = {}
languages = {}

for r in data:
    c = r.get('category', 'unknown')
    s = r.get('severity', 'unknown')
    l = r.get('language', 'unknown')
    categories[c] = categories.get(c, 0) + 1
    severities[s] = severities.get(s, 0) + 1
    languages[l] = languages.get(l, 0) + 1

print('CATEGORIES:', json.dumps(categories, indent=2))
print('SEVERITIES:', json.dumps(severities, indent=2))
print('LANGUAGES:', json.dumps(languages, indent=2))