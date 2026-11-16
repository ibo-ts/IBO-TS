"""
IBO-TS V3: Typographic & Layout Polish Engine
===============================================
Normalizes and enhances text typography, punctuation spacing, zero-width non-joiners (zwnj),
and bidirectional token isolation for Persian (.ir) and English (.com).
"""

from __future__ import annotations

import re

ZWNJ = "\u200c"

def polish_persian_typography(text: str) -> str:
    """Applies strict Persian typographic and punctuation rules."""
    if not text:
        return text

    # 1. Standardize Persian half-spaces (zwnj) for common prefixes
    text = re.sub(r"\bمی\s+([^\s]+)", rf"می{ZWNJ}\1", text)
    text = re.sub(r"\bنمی\s+([^\s]+)", rf"نمی{ZWNJ}\1", text)

    # 2. Suffixes: ها, های, تر, ترین, ساز
    text = re.sub(r"([^\s]+)\s+ها\b", rf"\1{ZWNJ}ها", text)
    text = re.sub(r"([^\s]+)\s+های\b", rf"\1{ZWNJ}های", text)
    text = re.sub(r"([^\s]+)\s+تر\b", rf"\1{ZWNJ}تر", text)
    text = re.sub(r"([^\s]+)\s+ترین\b", rf"\1{ZWNJ}ترین", text)

    # 3. Punctuation attachment (attach to preceding word, exactly 1 space after)
    text = re.sub(r"\s+([،؛:!\?\.])", r"\1", text)
    text = re.sub(r"([،؛:!\?\.])([^\s0-9/])", r"\1 \2", text)

    # 4. English numbers rule: replace any accidental Persian digits with English digits
    persian_to_eng = str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789")
    text = text.translate(persian_to_eng)

    return text

def polish_english_typography(text: str) -> str:
    """Applies standard contemporary American English punctuation and spacing."""
    if not text:
        return text

    # Attach punctuation to preceding word
    text = re.sub(r"\s+([,;:!\?\.])", r"\1", text)
    text = re.sub(r"([,;:!\?\.])([^\s0-9/\"'])", r"\1 \2", text)

    # Clean double spaces
    text = re.sub(r"[ ]{2,}", " ", text)
    return text.strip()

def inject_living_gradients(html_content: str, lang: str = "en") -> str:
    """Ensures key hero phrases have living gradient highlights and bold focus."""
    if lang == "en":
        # Target high-value conversion phrases for hero gradients if not already tagged
        gradient_targets = [
            ("Rigorously Audited", '<span class="hero-gradient-text">Rigorously Audited</span>'),
            ("Smart Auto-Trader", '<span class="hero-gradient-text">Smart Auto-Trader</span>'),
            ("Quantitative Analysis", '<span class="hero-gradient-text">Quantitative Analysis</span>'),
            ("Liquidation-Proof", '<span class="hero-gradient-text">Liquidation-Proof</span>'),
        ]
        for plain, wrapped in gradient_targets:
            if plain in html_content and wrapped not in html_content:
                html_content = html_content.replace(plain, wrapped, 1)

    return html_content

