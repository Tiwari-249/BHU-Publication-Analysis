with open('app/static/js/dashboard.js', 'r', encoding='utf-8') as f:
    text = f.read()

pos = text.find('navItems.forEach(item => {')
print(text[pos:pos+1500])
