with open('app/app.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Find if __name__ == '__main__':
main_idx = content.find("if __name__ == '__main__':")
if main_idx != -1:
    before_main = content[:main_idx]
    after_main = content[main_idx:]
    
    # Check if year_wise endpoints are in after_main
    yw_marker = "# ==========================================\n# YEAR-WISE RESEARCH OUTPUT & CITATION ANALYSIS ENDPOINTS"
    if yw_marker in after_main:
        yw_idx = after_main.find(yw_marker)
        main_block = after_main[:yw_idx]
        yw_block = after_main[yw_idx:]
        
        new_content = before_main + "\n" + yw_block + "\n" + main_block
        with open('app/app.py', 'w', encoding='utf-8') as f:
            f.write(new_content)
        print("Moved year_wise endpoints before if __name__ == '__main__': successfully.")
    else:
        print("yw_marker not in after_main.")
else:
    print("Could not find main_idx.")
