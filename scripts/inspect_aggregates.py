with open('scripts/06_precompute_aggregates.py', 'r', encoding='utf-8') as f:
    text = f.read()

pos = text.find('annual_df = pd.read_sql_query')
print(text[pos-50:pos+800])
