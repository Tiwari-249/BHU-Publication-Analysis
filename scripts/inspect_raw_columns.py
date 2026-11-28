import csv

for fn in ['BHU 1903-2012.csv', 'BHU 2013-2022.csv', 'BHU 2023-2027.csv']:
    with open(fn, encoding='utf-8-sig', errors='replace') as f:
        reader = csv.reader(f)
        headers = next(reader)
        print(f"=== {fn} ({len(headers)} columns) ===")
        for i, h in enumerate(headers):
            print(f"  {i}: {h}")
        break
