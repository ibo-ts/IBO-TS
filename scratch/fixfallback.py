import pathlib
p = pathlib.Path(r'C:\Users\Administrator\Downloads\IBO-TS\pages/pricing.html')
s = p.read_text(encoding='utf-8')
start = s.find('      const fallbackPlans = [')
end = s.find('      ];', start) + 9
old = s[start:end]
new = """      const fallbackPlans = [
        { code: '1w', title_fa: 'اشتراک هفتگی پایه (افتتاحیه)', is_popular: false, duration_days: 7, base_price_usdt: 10, base_price_toman: 2686250, bot_addon_price_usdt: 15 },
        { code: '1m', title_fa: 'اشتراک ۱ ماهه طلایی VIP (افتتاحیه)', is_popular: true, duration_days: 30, base_price_usdt: 30, base_price_toman: 8058750, discount_label: 'افتتاحیه — محبوب‌ترین', bot_addon_price_usdt: 15 },
        { code: '3m', title_fa: 'اشتراک ۳ ماهه کوانتوم (افتتاحیه)', is_popular: false, duration_days: 90, base_price_usdt: 75, base_price_toman: 20146875, discount_label: 'افتتاحیه — ۱۵% تخفیف', bot_addon_price_usdt: 15 },
        { code: '6m', title_fa: 'اشتراک ۶ ماهه الماس دایموند (افتتاحیه)', is_popular: false, duration_days: 180, base_price_usdt: 120, base_price_toman: 32235000, discount_label: 'افتتاحیه — ۲۵% تخفیف', bot_addon_price_usdt: 15 },
        { code: '1y', title_fa: 'اشتراک سالانه صندوق‌های سرمایه‌گذاری و ولث (افتتاحیه)', is_popular: false, duration_days: 365, base_price_usdt: 200, base_price_toman: 53725000, discount_label: 'افتتاحیه — ۴۰% تخفیف طلایی', bot_addon_price_usdt: 15 }
      ];"""
s = s.replace(old, new)
p.write_text(s, encoding='utf-8')
print('done pages/pricing.html')