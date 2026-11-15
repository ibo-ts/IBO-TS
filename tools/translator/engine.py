"""
IBO-TS V3: Offline AI Translation Engine & Semantic Embedding Matcher
=====================================================================
Combines:
1. Tokenizer for immutable financial metrics & technical tokens.
2. Lightweight semantic subword/n-gram hashing embeddings (deterministic cosine similarity).
3. Idiomatic, colloquial Persian <-> contemporary American English dictionary and grammar rules.
4. Translation Memory (exact match fast-path).
"""

from __future__ import annotations

import math
import re
from typing import Any, Dict, List, Optional, Tuple

from .memory import TranslationMemory

# Comprehensive Colloquial & Professional Bilingual Vocabulary
BILINGUAL_VOCABULARY: List[Tuple[str, str]] = [
    # Core Platform & Branding
    ("سامانه معاملاتی IBO-TS", "IBO-TS Quantitative Trading Platform"),
    ("پلتفرم معاملاتی IBO-TS", "IBO-TS Trading Platform"),
    ("سیگنال‌های بازارهای مالی", "Financial Markets Quantitative Signals"),
    ("سیگنال‌های دقیق ارز دیجیتال", "High-Precision Crypto Signals"),
    ("سیگنال معاملاتی و ربات تریدر هوشمند", "Algorithmic Trading Signals & Smart Auto-Trader"),
    ("مدیریت سرمایه و ریسک هوشمند", "Smart Capital & Quantitative Risk Management"),
    ("اجرای خودکار معاملات", "Automated Algorithmic Execution"),
    ("معاملات الگوریتمی", "Algorithmic Trading"),
    ("پلتفرم معاملات الگوریتمی", "Algorithmic Trading Platform"),
    ("تکنولوژی مالی پیشرفته", "Cutting-Edge Fintech"),
    ("کلیه حقوق محفوظ است.", "All rights reserved."),
    ("کلیه حقوق محفوظ است", "All rights reserved"),
    ("کارنامه و عملکرد واقعی", "Real Track Record & Performance"),
    ("کارنامه و عملکرد", "Track Record & Performance"),
    ("کارنامه تحلیلی", "Analytics Report"),

    # Colloquial & Human-Like Financial Terms
    ("کف بازار", "rock bottom"),
    ("سقف تاریخی", "all-time high"),
    ("پولبک تمیز", "clean pullback"),
    ("سیگنال ناب", "prime signal"),
    ("ریسک به ریوارد عالی", "killer risk-to-reward ratio"),
    ("نوسان‌گیری سریع", "scalping"),
    ("ضدلیکوئید", "liquidation-proof"),
    ("ترید با خیال راحت", "peace-of-mind trading"),
    ("سود تضمینی نداریم اما بهترین وین‌ریت رو داریم", "No fake guarantees, just battle-tested top win rates"),
    ("اهرم ایمن", "safe leverage"),
    ("حد سود", "Take Profit"),
    ("حد ضرر", "Stop Loss"),
    ("سود و زیان", "Profit & Loss"),
    ("سودآوری پیوسته", "consistent profitability"),
    ("رشد سرمایه", "capital growth"),
    ("منحنی اکوئیتی", "Equity Curve"),
    ("آنالیز ۸ گانه کوانتومی", "8-Level Quantitative Analysis"),
    ("آنالیز 8 گانه کوانتومی", "8-Level Quantitative Analysis"),
    ("فیلترهای پیشرفته", "advanced filters"),
    ("رژیم بازار", "market regime"),
    ("روند صعودی", "bullish trend"),
    ("روند نزولی", "bearish trend"),
    ("رنج زدن", "choppy sideways action"),
    ("پرتفوی", "portfolio"),
    ("صرافی‌ها", "exchanges"),
    ("صرافی متصل", "connected exchange"),

    # Navigation & Menus
    ("خانه", "Home"),
    ("سیگنال‌ها", "Signals"),
    ("سیگنال ها", "Signals"),
    ("پلن‌های اشتراک", "Pricing Plans"),
    ("امکانات", "Features"),
    ("امکانات سامانه", "Platform Features"),
    ("امکانات و ابزارها", "Features & Tools"),
    ("سوالات متداول", "FAQ"),
    ("پشتیبانی", "Support"),
    ("پشتیبانی و ارتباط", "Support & Contact"),
    ("داشبورد", "Dashboard"),
    ("داشبورد تریدر", "Trader Dashboard"),
    ("داشبورد معاملاتی", "Trading Dashboard"),
    ("تنظیمات", "Settings"),
    ("تنظیمات سیستم", "System Settings"),
    ("پروفایل", "Profile"),
    ("پروفایل کاربری", "User Profile"),
    ("ورود به سامانه", "Sign In"),
    ("ثبت‌نام", "Sign Up"),
    ("خروج از حساب", "Sign Out"),
    ("مشاهده کارنامه", "View Track Record"),
    ("مشاهده زنده", "Live View"),
    ("فعال", "Active"),
    ("غیرفعال", "Inactive"),
    ("در حال پردازش", "Processing..."),
    ("اتصال برقرار است", "Connected"),
    ("خطا در اتصال", "Connection Error"),

    # Auth & Account
    ("رمز عبور", "Password"),
    ("ایمیل", "Email"),
    ("نام کاربری", "Username"),
    ("کد تایید یک‌بار مصرف", "OTP Verification Code"),
    ("ارسال مجدد کد", "Resend Code"),
    ("ورود با گوگل", "Sign In with Google"),
    ("حساب کاربری یافت نشد", "Account not found"),
    ("ثبت‌نام موفقیت‌آمیز بود", "Successfully signed up"),
]

def _compute_ngram_vector(text: str, n: int = 3, dim: int = 64) -> List[float]:
    """Generates a deterministic compact embedding vector using n-gram feature hashing."""
    vec = [0.0] * dim
    t = text.lower().strip()
    if len(t) < n:
        t = t.center(n)
    for i in range(len(t) - n + 1):
        gram = t[i:i+n]
        # Hash to bucket
        h = sum((idx + 1) * ord(c) for idx, c in enumerate(gram))
        bucket = h % dim
        sign = 1.0 if (h // dim) % 2 == 0 else -1.0
        vec[bucket] += sign
    
    # L2 normalize
    norm = math.sqrt(sum(x * x for x in vec)) or 1.0
    return [x / norm for x in vec]

def _cosine_similarity(v1: List[float], v2: List[float]) -> float:
    return sum(a * b for a, b in zip(v1, v2))

class OfflineTranslatorEngine:
    def __init__(self, tm: Optional[TranslationMemory] = None):
        self.tm = tm or TranslationMemory()
        self._init_vocabulary()

    def _init_vocabulary(self) -> None:
        # Precompute vectors and dictionary
        self.fa_to_en: Dict[str, str] = {}
        self.en_to_fa: Dict[str, str] = {}
        self.fa_entries: List[Tuple[str, str, List[float]]] = []
        self.en_entries: List[Tuple[str, str, List[float]]] = []

        seed_pairs = []
        for fa, en in BILINGUAL_VOCABULARY:
            self.fa_to_en[fa.strip()] = en.strip()
            self.en_to_fa[en.strip()] = fa.strip()
            v_fa = _compute_ngram_vector(fa)
            v_en = _compute_ngram_vector(en)
            self.fa_entries.append((fa.strip(), en.strip(), v_fa))
            self.en_entries.append((en.strip(), fa.strip(), v_en))
            seed_pairs.append((fa.strip(), en.strip(), "fa", "en"))
            seed_pairs.append((en.strip(), fa.strip(), "en", "fa"))

        self.tm.seed_initial_glossary(seed_pairs)

    def _protect_tokens(self, text: str) -> Tuple[str, Dict[str, str]]:
        """Replaces immutable tokens (numbers, tickers, URLs) with {{TOKEN_i}}."""
        token_map: Dict[str, str] = {}
        idx = 0

        # Protect HTML tags first if present
        def tag_replacer(match: re.Match) -> str:
            nonlocal idx
            token = f"__TOKEN_TAG_{idx}__"
            token_map[token] = match.group(0)
            idx += 1
            return token

        sanitized = re.sub(r"<[^>]+>", tag_replacer, text)

        # Protect numbers and currency/percentages
        def num_replacer(match: re.Match) -> str:
            nonlocal idx
            token = f"__TOKEN_NUM_{idx}__"
            token_map[token] = match.group(0)
            idx += 1
            return token

        sanitized = re.sub(r"[-+]?\d*\.?\d+(?:%|x|X)?", num_replacer, sanitized)
        return sanitized, token_map

    def _restore_tokens(self, text: str, token_map: Dict[str, str]) -> str:
        for token, original in token_map.items():
            text = text.replace(token, original)
        return text

    def translate_segment(self, text: str, source_lang: str = "fa", target_lang: str = "en") -> str:
        """Translates a single segment using TM -> Semantic Embedding -> Heuristic rules."""
        cleaned = text.strip()
        if not cleaned:
            return text

        # 1. Exact TM lookup
        exact = self.tm.get_exact(cleaned, source_lang, target_lang)
        if exact:
            return exact

        # 2. Token protection
        protected, tokens = self._protect_tokens(cleaned)

        # Direct dictionary match on protected or original
        if source_lang == "fa" and cleaned in self.fa_to_en:
            res = self.fa_to_en[cleaned]
            self.tm.store(cleaned, res, source_lang, target_lang)
            return res
        elif source_lang == "en" and cleaned in self.en_to_fa:
            res = self.en_to_fa[cleaned]
            self.tm.store(cleaned, res, source_lang, target_lang)
            return res

        # 3. Semantic Embedding Matching
        v = _compute_ngram_vector(cleaned)
        candidates = self.fa_entries if source_lang == "fa" else self.en_entries
        best_score = -1.0
        best_target = None

        for src, tgt, vec in candidates:
            score = _cosine_similarity(v, vec)
            if score > best_score:
                best_score = score
                best_target = tgt

        # If semantic match is sufficiently high (>0.85), adopt it
        if best_score >= 0.85 and best_target:
            self.tm.store(cleaned, best_target, source_lang, target_lang)
            return best_target

        # 4. Multi-word substitution heuristic for phrases
        curr_text = cleaned
        target_dict = self.fa_to_en if source_lang == "fa" else self.en_to_fa
        # Sort keys by length descending to replace longest phrases first
        sorted_keys = sorted(target_dict.keys(), key=len, reverse=True)
        replaced = False
        for k in sorted_keys:
            if k in curr_text:
                curr_text = curr_text.replace(k, target_dict[k])
                replaced = True

        if replaced:
            self.tm.store(cleaned, curr_text, source_lang, target_lang)
            return curr_text

        # Fallback: preserve original with token restoration
        return self._restore_tokens(protected, tokens)

    def translate_html(self, html_content: str, source_lang: str = "fa", target_lang: str = "en") -> str:
        """Translates only text nodes in HTML while preserving all structure, scripts, and attributes."""
        # 1. Direction and language attribute adjustment
        if target_lang == "en":
            html_content = re.sub(r'dir=["\']rtl["\']', 'dir="ltr"', html_content, flags=re.IGNORECASE)
            html_content = re.sub(r'lang=["\']fa["\']', 'lang="en"', html_content, flags=re.IGNORECASE)
        else:
            html_content = re.sub(r'dir=["\']ltr["\']', 'dir="rtl"', html_content, flags=re.IGNORECASE)
            html_content = re.sub(r'lang=["\']en["\']', 'lang="fa"', html_content, flags=re.IGNORECASE)

        # 2. Parse text outside tags
        parts = re.split(r'(<[^>]+>)', html_content)
        in_script = False
        in_style = False

        for i, part in enumerate(parts):
            if not part:
                continue
            if part.startswith('<'):
                t_lower = part.lower()
                if t_lower.startswith('<script'):
                    in_script = True
                elif t_lower.startswith('</script'):
                    in_script = False
                elif t_lower.startswith('<style'):
                    in_style = True
                elif t_lower.startswith('</style'):
                    in_style = False
                continue

            if not in_script and not in_style and part.strip():
                # This is pure DOM text
                translated = self.translate_segment(part, source_lang=source_lang, target_lang=target_lang)
                parts[i] = translated

        return "".join(parts)
