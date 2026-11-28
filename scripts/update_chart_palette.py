with open('app/static/js/dashboard.js', 'r', encoding='utf-8') as f:
    text = f.read()

# Replace maroon with IIT Delhi research colors:
# In text strong styling: replace 'color: #800000' with 'color: #0284c7'
new_text = text.replace('color: #800000', 'color: #0284c7')

# In chart datasets and network highlight
new_text = new_text.replace('#800000', '#0ea5e9')

# Also replace dark maroon variants
new_text = new_text.replace('#9b111e', '#38bdf8')
new_text = new_text.replace('#a81c25', '#0284c7')
new_text = new_text.replace('#b91c1c', '#0369a1')
new_text = new_text.replace('#c2410c', '#0c4a6e')

with open('app/static/js/dashboard.js', 'w', encoding='utf-8') as f:
    f.write(new_text)

print("Updated dashboard.js with IIT Delhi chart & highlight palette successfully!")
