with open('app/static/js/dashboard.js', 'r', encoding='utf-8') as f:
    text = f.read()

pos = text.find('function renderInstitutes(')
print(text[pos:pos+2500])
