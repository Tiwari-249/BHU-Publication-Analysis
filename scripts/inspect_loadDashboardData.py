with open('app/static/js/dashboard.js', 'r', encoding='utf-8') as f:
    lines = f.readlines()

in_func = False
func_lines = []
for i, line in enumerate(lines, 1):
    if 'async function loadDashboardData' in line:
        in_func = True
    if in_func:
        func_lines.append(f"{i}: {line}")
        if line.startswith('}'):
            break

print("".join(func_lines))
