"""One-shot generator for placeholder branding assets (logos, cobranded, symbols)."""
import os
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # = backend/

EXCHANGES = {
    "binance": "BN", "bybit": "BY", "coinex": "CE", "bingx": "BX",
    "bitunix": "BU", "toobit": "TB", "lbank": "LB", "gateio": "GA",
    "htx": "HTX", "nobitex": "NB", "ramzinex": "RZ", "bitpin": "BP",
    "abantether": "AT", "bit24": "B24", "arzplus": "AP", "bitbarg": "BB",
    "okexchange": "OK", "rastin": "RS",
}
SYMBOLS = {
    "btc": "₿", "eth": "Ξ", "sol": "S", "bnb": "B", "xrp": "X",
    "doge": "Ð", "ton": "T", "ada": "A",
}
COLORS = ["#4F46E5", "#2563EB", "#0EA5E9", "#059669", "#F59E0B",
          "#EF4444", "#8B5CF6", "#EC4899", "#14B8A6", "#6366F1",
          "#10B981", "#F97316", "#7C3AED", "#0D9488", "#EAB308",
          "#DC2626", "#3B82F6", "#84CC16"]


def _font(size: int):
    for p in [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def _disc(text: str, bg: str, fg="#FFFFFF", size=256, alpha_text=None) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    pad = size // 40
    d.ellipse([pad, pad, size - pad, size - pad], fill=bg)
    f = _font(size // 3)
    bbox = d.textbbox((0, 0), text, font=f)
    w, h = bbox[2] - bbox[0], bbox[3] - bbox[1]
    d.text(((size - w) / 2 - bbox[0], (size - h) / 2 - bbox[1]), text,
           font=f, fill=alpha_text or fg)
    return img


def generate():
    os.makedirs(f"{ROOT}/static/assets/logos", exist_ok=True)
    os.makedirs(f"{ROOT}/static/assets/cobranded", exist_ok=True)
    os.makedirs(f"{ROOT}/static/assets/symbols", exist_ok=True)
    os.makedirs(f"{ROOT}/../scanner/static/img", exist_ok=True)

    for i, (eid, code) in enumerate(EXCHANGES.items()):
        color = COLORS[i % len(COLORS)]
        _disc(code, color).save(f"{ROOT}/static/assets/logos/{eid}.png")
        # Co-branded: exchange disc + IBO-TS wordmark band
        img = _disc(code, color)
        d = ImageDraw.Draw(img)
        d.rectangle([0, 190, 256, 246], fill=(15, 15, 35, 230))
        f = _font(34)
        bbox = d.textbbox((0, 0), "IBO-TS", font=f)
        w = bbox[2] - bbox[0]
        d.text(((256 - w) / 2 - bbox[0], 218 - (bbox[3] - bbox[1]) / 2 - 6), "IBO-TS",
               font=f, fill="#FFFFFF")
        img.save(f"{ROOT}/static/assets/cobranded/{eid}_cobranded.png")
        print(f"✓ {eid} + cobranded")

    for i, (sym, glyph) in enumerate(SYMBOLS.items()):
        _disc(glyph.upper(), COLORS[(i + 4) % len(COLORS)]).save(
            f"{ROOT}/static/assets/symbols/{sym}.png")
        print(f"✓ symbol {sym}")

    # Platform logos (transparent background)
    img = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([16, 16, 240, 240], radius=52, fill=(79, 70, 229, 235))
    f = _font(72)
    for label, dy in (("IBO", 62), ("TS", 138)):
        bbox = d.textbbox((0, 0), label, font=f)
        w = bbox[2] - bbox[0]
        d.text(((256 - w) / 2 - bbox[0], dy), label, font=f, fill="#FFFFFF")
    img.save(f"{ROOT}/static/assets/ibots_logo_transparent.png")
    img.save(f"{ROOT}/../scanner/static/img/brand_logo_transparent.png")
    print("✓ platform logos")


if __name__ == "__main__":
    generate()
