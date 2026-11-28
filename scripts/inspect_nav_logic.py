with open('app/static/js/dashboard.js', 'r', encoding='utf-8') as f:
    text = f.read()

pos = text.find('// Allow DOM')
print(text[pos:pos+1200])
