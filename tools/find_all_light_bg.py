import re

def print_all_light_bg(file_path):
    with open(file_path, 'r', encoding='utf-8') as f:
        text = f.read()

    rules = re.findall(r'([^{}]+)\{([^{}]+)\}', text)
    print(f"=== {file_path} ===")
    for sel, body in rules:
        sel_clean = sel.strip()
        if 'data-theme' in sel_clean or '@' in sel_clean:
            continue
        bg_match = re.search(r'background(-color)?\s*:\s*([^;]+)', body)
        if bg_match:
            bg_val = bg_match.group(2).strip()
            if any(c in bg_val.lower() for c in ['#fff', 'white', '#f8fafc', '#f1f5f9', '#f3f4f6']) and 'var(' not in bg_val:
                print(f"  Selector: {sel_clean}")
                print(f"     BG: {bg_val}")

print_all_light_bg('backend/static/css/style.css')
print_all_light_bg('backend/static/css/template.css')
