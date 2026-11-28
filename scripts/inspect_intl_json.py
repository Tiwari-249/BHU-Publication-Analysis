import json

with open('data/processed/international_collaboration.json', 'r', encoding='utf-8') as f:
    intl = json.load(f)

print("Keys:", list(intl.keys()))
print("Summary:", intl['summary'])
print("First country institutions sample:", intl['countries'][0].get('institutions_count'), intl['countries'][0].get('researchers_count'))
inst_sum = sum(c.get('distinct_institutions', 0) for c in intl['countries'])
print("Sum of distinct institutions across countries:", inst_sum)
