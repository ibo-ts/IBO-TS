with open('backend/static/profile.html', 'r', encoding='utf-8') as f:
    text = f.read()

target = """      const token = localStorage.getItem('ibots_token');
      if (!token) {
        window.location.href = '/#login';
        return;
      }"""

replacement = """      const token = localStorage.getItem('ibots_token');
      if (!token) {
        const msg = document.getElementById('profileMsg');
        if (msg) {
          msg.hidden = false;
          msg.className = 'profile-msg profile-msg-err';
          msg.innerHTML = '<i class="bi bi-info-circle-fill"></i> برای مشاهده و ویرایش مشخصات پروفایل کاربری، لطفاً ابتدا <a href="/#login" style="color:inherit;text-decoration:underline;font-weight:900;">وارد حساب کاربری خود شوید</a>.';
        }
        return;
      }"""

text_norm = text.replace('\r\n', '\n')
target_norm = target.replace('\r\n', '\n')
replacement_norm = replacement.replace('\r\n', '\n')

if target_norm in text_norm:
    text_norm = text_norm.replace(target_norm, replacement_norm)
    with open('backend/static/profile.html', 'w', encoding='utf-8', newline='\r\n') as f:
        f.write(text_norm)
    print('Updated profile.html successfully')
else:
    print('Target not found in profile.html')
