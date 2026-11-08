import re

def check_css(file_path):
    with open(file_path, 'r', encoding='utf-8') as f:
        text = f.read()

    # Find all data-theme="dark" rules
    dark_rules = re.findall(r'(\[data-theme=["\']?dark["\']?\][^{]+)\{([^}]+)\}', text)
    dark_map = {}
    for sel, body in dark_rules:
        # normalize selector
        for s in sel.split(','):
            s_clean = s.strip()
            # remove [data-theme="dark"] prefix
            core = re.sub(r'\[data-theme=["\']?dark["\']?\]\s*', '', s_clean).strip()
            dark_map[core] = body.strip()

    # Find all normal rules
    normal_rules = re.findall(r'([^{}]+)\{([^{}]+)\}', text)
    uncovered_light = []
    for sel, body in normal_rules:
        sel_clean = sel.strip()
        if 'data-theme' in sel_clean or '@' in sel_clean:
            continue
        # Check if background is set to a light color (not var())
        bg_match = re.search(r'background(-color)?\s*:\s*([^;]+)', body)
        if bg_match:
            bg_val = bg_match.group(2).strip().lower()
            if any(c in bg_val for c in ['#fff', '#ffffff', 'white', '#f8fafc', '#f1f5f9', '#f3f4f6']) and 'var(' not in bg_val:
                # check if each selector has a dark version
                for part in sel_clean.split(','):
                    p_clean = part.strip()
                    # does p_clean or any sub-selector exist in dark_map?
                    has_dark = False
                    for dark_sel in dark_map:
                        if p_clean in dark_sel or dark_sel in p_clean:
                            has_dark = True
                            break
                    if not has_dark:
                        uncovered_light.append((p_clean, bg_val))

    return uncovered_light

print("=== UNCOVERED LIGHT BACKGROUNDS IN style.css ===")
for sel, val in check_css('backend/static/css/style.css'):
    print(f"  {sel} -> {val}")

print("\n=== UNCOVERED LIGHT BACKGROUNDS IN template.css ===")
for sel, val in check_css('backend/static/css/template.css'):
    print(f"  {sel} -> {val}")
