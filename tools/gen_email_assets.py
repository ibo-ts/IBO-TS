#!/usr/bin/env python3
"""Generate branded email assets into backend/static/email/.

Outputs
  backend/static/email/logo.png            — 96px rounded brand icon (email header)
  backend/static/email/exchanges-ticker.gif — animated RTL ticker of the 18 landing exchanges
  backend/static/email/og-card.png          — 1200x630 social/og card

Run: python3 tools/gen_email_assets.py   (Pillow + tools/fonts/Vazirmatn-*.ttf)
"""
import os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

try:
    import arabic_reshaper
    from bidi.algorithm import get_display

    def rtl(s: str) -> str:
        """Visual order for drawing Persian text left-to-right on a bitmap."""
        return get_display(arabic_reshaper.reshape(s))
except Exception:  # pragma: no cover
    def rtl(s: str) -> str:
        return s


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATIC = os.path.join(ROOT, "backend", "static")
OUT = os.path.join(STATIC, "email")
FONTS = os.path.join(ROOT, "tools", "fonts")

LOGO_DIR = os.path.join(STATIC, "assets", "logos")
ICON = os.path.join(STATIC, "assets", "icons", "icon-512.png")

# The exact 18 exchanges featured on the landing page (order = page order).
EXCHANGES = [
    "binance", "bybit", "okx", "kucoin", "mexc", "gateio",
    "bitunix", "bingx", "bitget", "nobitex", "ramzinex", "bitpin",
    "tabdeal", "wallex", "exir", "ompfinex", "sarmayex", "abantether",
]

BRAND_INDIGO = (79, 70, 229)
BRAND_INDIGO_DARK = (55, 48, 163)
AMBER = (245, 158, 11)
TEXT_HEAD = (15, 23, 42)
TEXT_BODY = (100, 116, 139)
RAINBOW = ["#4F46E5", "#3B82F6", "#10B981", "#F59E0B", "#EC4899"]


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def font(name, size):
    return ImageFont.truetype(os.path.join(FONTS, name), size)


def rounded(img, r):
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, img.size[0], img.size[1]], r, fill=255)
    out = Image.new("RGBA", img.size, (0, 0, 0, 0))
    out.paste(img, (0, 0), mask)
    return out


def circle_logo(path, px):
    im = Image.open(path).convert("RGBA")
    s = min(im.size)
    im = im.crop(((im.size[0] - s) // 2, (im.size[1] - s) // 2,
                  (im.size[0] + s) // 2, (im.size[1] + s) // 2)).resize((px, px), Image.LANCZOS)
    mask = Image.new("L", (px, px), 0)
    ImageDraw.Draw(mask).ellipse([0, 0, px, px], fill=255)
    out = Image.new("RGBA", (px, px), (0, 0, 0, 0))
    out.paste(im, (0, 0), mask)
    return out


def rainbow_bar(d, x, y, w, h):
    seg = w / len(RAINBOW)
    for i, c in enumerate(RAINBOW):
        d.rectangle([x + i * seg, y, x + (i + 1) * seg + 1, y + h], fill=hex_rgb(c))


def build_logo():
    im = Image.open(ICON).convert("RGBA").resize((192, 192), Image.LANCZOS)
    im = rounded(im, 44)
    im.resize((96, 96), Image.LANCZOS).save(os.path.join(OUT, "logo.png"))


def build_ticker():
    W, H = 640, 208
    LOGO_PX, GAP = 46, 18
    row_h = LOGO_PX + 30
    logos = []
    for name in EXCHANGES:
        p = os.path.join(LOGO_DIR, f"{name}.png")
        # No fake visuals: exchanges without an official logo render as text-only chips.
        logos.append((name, circle_logo(p, LOGO_PX) if os.path.exists(p) else None))
    n = len(logos)
    cell = LOGO_PX + GAP
    strip_w = n * cell
    row_y = H - row_h - 16

    f_title = font("Vazirmatn-Bold.ttf", 30)
    f_sub = font("Vazirmatn-Regular.ttf", 17)
    f_name = font("Vazirmatn-Regular.ttf", 13)

    title = "۱۸ صرافی معتبر در یک پلتفرم"
    sub = "اتصال امن API • اجرای خودکار • مدیریت هوشمند سرمایه"

    frames = []
    FRAMES = 36
    step = 3.0
    for k in range(FRAMES):
        im = Image.new("RGB", (W, H), (255, 255, 255))
        d = ImageDraw.Draw(im)
        # signature rainbow header
        rainbow_bar(d, 0, 0, W, 7)
        # soft indigo glow panel behind the strip
        d.rectangle([0, row_y - 8, W, H], fill=(248, 250, 252))
        d.line([0, row_y - 8, W, row_y - 8], fill=(238, 242, 255), width=2)

        tw = d.textlength(rtl(title), font=f_title)
        d.text(((W - tw) / 2, 26), rtl(title), font=f_title, fill=TEXT_HEAD)
        sw = d.textlength(rtl(sub), font=f_sub)
        d.text(((W - sw) / 2, 70), rtl(sub), font=f_sub, fill=TEXT_BODY)

        # RTL ticker: logos enter from the RIGHT edge and travel rightwards.
        base = (k * step) % cell
        for rep in range(-1, (W // strip_w) + 2):
            for i, (name, lg) in enumerate(logos):
                # position from right edge: strip laid out right→left
                x = W - (rep * strip_w + (i + 1) * cell - GAP) + base
                if x < -cell or x > W + cell:
                    continue
                y = row_y + 6
                if lg is not None:
                    im.paste(lg, (int(x), y), lg)
                wname = d.textlength(name, font=f_name)
                if lg is not None:
                    d.text((x + (LOGO_PX - wname) / 2, y + LOGO_PX + 5),
                           name, font=f_name, fill=TEXT_BODY)
                else:
                    d.text((x + (LOGO_PX - wname) / 2, y + (LOGO_PX - 16) / 2),
                           name, font=f_name, fill=TEXT_BODY)

        frames.append(im)

    out_path = os.path.join(OUT, "exchanges-ticker.gif")
    frames[0].save(
        out_path, save_all=True, append_images=frames[1:], duration=70,
        loop=0, optimize=True, disposal=2,
    )
    return out_path


def build_og():
    W, H = 1200, 630
    im = Image.new("RGB", (W, H), (15, 23, 42))
    d = ImageDraw.Draw(im)
    rainbow_bar(d, 0, 0, W, 14)
    # indigo glow
    glow = Image.new("RGB", (W, H), (15, 23, 42))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([-200, H - 500, 600, H + 200], fill=(49, 46, 129))
    gd.ellipse([W - 500, -300, W + 250, 420], fill=(30, 64, 175))
    glow = glow.filter(ImageFilter.GaussianBlur(120))
    im = Image.blend(im, glow, 0.55)
    d = ImageDraw.Draw(im)

    logo = Image.open(os.path.join(OUT, "logo.png")).convert("RGBA").resize((140, 140), Image.LANCZOS)
    im.paste(logo, ((W - 140) // 2, 92), logo)

    f_t = font("Vazirmatn-Black.ttf", 64)
    f_s = font("Vazirmatn-Regular.ttf", 30)
    t = "IBO-TS | سیگنال و ربات هوشمند ۱۸ صرافی"
    s = "اتصال امن به صرافی‌های معتبر، اجرای خودکار معاملات و مدیریت ریسک بدون احساسات"
    tw = d.textlength(rtl(t), font=f_t)
    d.text(((W - tw) / 2, 280), rtl(t), font=f_t, fill=(255, 255, 255))
    sw = d.textlength(rtl(s), font=f_s)
    d.text(((W - sw) / 2, 380), rtl(s), font=f_s, fill=(203, 213, 225))

    # logo row
    y = 470
    xs = (W - (10 * 78)) // 2
    for i, name in enumerate(EXCHANGES[:10]):
        p = os.path.join(LOGO_DIR, f"{name}.png")
        if not os.path.exists(p):
            continue
        lg = circle_logo(p, 60)
        x = xs + i * 78 + 9
        im.paste(lg, (x, y), lg)

    f_b = font("Vazirmatn-Bold.ttf", 26)
    b = "ibo-ts.com"
    bw = d.textlength(b, font=f_b)
    d.text(((W - bw) / 2, H - 74), b, font=f_b, fill=(245, 158, 11))

    im.save(os.path.join(OUT, "og-card.png"))


def main():
    os.makedirs(OUT, exist_ok=True)
    build_logo()
    gif = build_ticker()
    build_og()
    for f in sorted(os.listdir(OUT)):
        p = os.path.join(OUT, f)
        print(f"  {f:28s} {os.path.getsize(p)/1024:7.1f} KB")
    g = Image.open(gif)
    print(f"  gif frames: {getattr(g, 'n_frames', '?')}")


if __name__ == "__main__":
    main()
