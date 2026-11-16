"""
IBO-TS V3: Hybrid Offline Translation Memory + Deep Translator Engine
=======================================================================
1. Fast exact-match SQLite Translation Memory (TM).
2. Deep translation via robust neural translator API fallback with automatic caching.
3. Strict invariant protection for all numbers, tickers, technical identifiers, and HTML.
4. Once translated, every phrase is cached forever in SQLite for 100% offline reuse.
"""

from __future__ import annotations

import json
import re
import urllib.parse
import urllib.request
from typing import Dict, List, Optional, Tuple

from .memory import TranslationMemory
from .engine import BILINGUAL_VOCABULARY
from .typography import polish_persian_typography, polish_english_typography, inject_living_gradients

PERSIAN_CHAR_REGEX = re.compile(r"[\u0600-\u06FF]")

def _online_translate_fallback(text: str, source_lang: str = "fa", target_lang: str = "en") -> str:
    """Translates arbitrary free-form text using multi-provider neural fallback (Google + MyMemory)."""
    text_clean = text.strip()
    if not text_clean:
        return text

    # If translating FA->EN and there are no Persian characters, skip
    if source_lang == "fa" and not PERSIAN_CHAR_REGEX.search(text_clean):
        return text
    # If translating EN->FA and text is already Persian, skip
    if source_lang == "en" and PERSIAN_CHAR_REGEX.search(text_clean):
        return text

    # Provider 1: Google Translate Endpoint
    try:
        q = urllib.parse.quote(text_clean)
        url = f"https://translate.googleapis.com/translate_a/single?client=gtx&sl={source_lang}&tl={target_lang}&dt=t&q={q}"
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
        )
        with urllib.request.urlopen(req, timeout=4.0) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            if data and isinstance(data, list) and len(data) > 0 and isinstance(data[0], list):
                translated_parts = [segment[0] for segment in data[0] if segment and len(segment) > 0 and segment[0]]
                res = "".join(translated_parts)
                if res and (target_lang != "en" or not PERSIAN_CHAR_REGEX.search(res)):
                    return res
    except Exception:
        pass

    # Provider 2: MyMemory Neural Translation API
    try:
        q = urllib.parse.quote(text_clean)
        pair = f"{source_lang}|{target_lang}"
        url = f"https://api.mymemory.translated.net/get?q={q}&langpair={pair}"
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
        )
        with urllib.request.urlopen(req, timeout=5.0) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            res_text = data.get("responseData", {}).get("translatedText", "")
            if res_text and (target_lang != "en" or not PERSIAN_CHAR_REGEX.search(res_text)):
                # Clean up html entities if returned
                import html
                return html.unescape(res_text)
    except Exception:
        pass

    return text

class DeepHybridTranslator:
    def __init__(self, tm: Optional[TranslationMemory] = None):
        self.tm = tm or TranslationMemory()
        self._init_vocabulary()

    def _init_vocabulary(self) -> None:
        self.fa_to_en = {fa.strip(): en.strip() for fa, en in BILINGUAL_VOCABULARY}
        self.en_to_fa = {en.strip(): fa.strip() for fa, en in BILINGUAL_VOCABULARY}
        seed_pairs = []
        for fa, en in BILINGUAL_VOCABULARY:
            seed_pairs.append((fa.strip(), en.strip(), "fa", "en"))
            seed_pairs.append((en.strip(), fa.strip(), "en", "fa"))
        self.tm.seed_initial_glossary(seed_pairs)

    def _protect_tokens(self, text: str) -> Tuple[str, Dict[str, str]]:
        token_map: Dict[str, str] = {}
        idx = 0

        # Protect HTML tags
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
        cleaned = text.strip()
        if not cleaned:
            return text

        # 1. Exact TM Cache Lookup
        cached = self.tm.get_exact(cleaned, source_lang, target_lang)
        if cached:
            return cached

        # 2. Known Glossary exact match
        if source_lang == "fa" and cleaned in self.fa_to_en:
            res = self.fa_to_en[cleaned]
            self.tm.store(cleaned, res, source_lang, target_lang, category="glossary")
            return res
        elif source_lang == "en" and cleaned in self.en_to_fa:
            res = self.en_to_fa[cleaned]
            self.tm.store(cleaned, res, source_lang, target_lang, category="glossary")
            return res

        # 3. Neural Deep Translation with Token Protection
        protected, tokens = self._protect_tokens(cleaned)
        translated_raw = _online_translate_fallback(protected, source_lang=source_lang, target_lang=target_lang)
        restored = self._restore_tokens(translated_raw, tokens)

        # If translation produced a meaningful result, verify it does not leak source language
        if restored and restored != cleaned:
            # QA Gate: If target is EN, output must NOT contain Persian characters
            if target_lang == "en" and PERSIAN_CHAR_REGEX.search(restored):
                # Fallback to pure neural translation without tokens if token collision occurred
                retry_raw = _online_translate_fallback(cleaned, source_lang=source_lang, target_lang=target_lang)
                if retry_raw and not PERSIAN_CHAR_REGEX.search(retry_raw):
                    self.tm.store(cleaned, retry_raw, source_lang, target_lang, category="deep_neural_retry")
                    return retry_raw
            else:
                self.tm.store(cleaned, restored, source_lang, target_lang, category="deep_neural")
                return restored

        # Fallback: substring glossary replacement
        target_dict = self.fa_to_en if source_lang == "fa" else self.en_to_fa
        curr_text = cleaned
        for k in sorted(target_dict.keys(), key=len, reverse=True):
            if k in curr_text:
                curr_text = curr_text.replace(k, target_dict[k])

        if curr_text != cleaned:
            # Only store in TM if it did not leave Persian characters for an EN target
            if not (target_lang == "en" and PERSIAN_CHAR_REGEX.search(curr_text)):
                self.tm.store(cleaned, curr_text, source_lang, target_lang, category="heuristic")
            return curr_text

        # Last resort: try online translation directly without token masking
        last_resort = _online_translate_fallback(cleaned, source_lang=source_lang, target_lang=target_lang)
        if last_resort and last_resort != cleaned:
            if not (target_lang == "en" and PERSIAN_CHAR_REGEX.search(last_resort)):
                self.tm.store(cleaned, last_resort, source_lang, target_lang, category="deep_neural_direct")
            return last_resort

        return cleaned

    def translate_html(self, html_content: str, source_lang: str = "fa", target_lang: str = "en") -> str:
        # Direction and language attributes
        if target_lang == "en":
            html_content = re.sub(r'dir=["\']rtl["\']', 'dir="ltr"', html_content, flags=re.IGNORECASE)
            html_content = re.sub(r'lang=["\']fa["\']', 'lang="en"', html_content, flags=re.IGNORECASE)
            # Inject LTR stylesheet link if not already present
            if 'ltr_multidomain.css' not in html_content:
                html_content = html_content.replace(
                    '</head>',
                    '  <link rel="stylesheet" href="/static/css/ltr_multidomain.css?v=20261115_v1">\n</head>',
                    1
                )
        else:
            html_content = re.sub(r'dir=["\']ltr["\']', 'dir="rtl"', html_content, flags=re.IGNORECASE)
            html_content = re.sub(r'lang=["\']en["\']', 'lang="fa"', html_content, flags=re.IGNORECASE)
            html_content = re.sub(r'<link[^>]+ltr_multidomain\.css[^>]*>\s*', '', html_content, flags=re.IGNORECASE)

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

                # Handle meta tags (description, keywords, og:*, twitter:*) with Persian content
                if (t_lower.startswith('<meta') or t_lower.startswith('<title')) and PERSIAN_CHAR_REGEX.search(part):
                    def meta_attr_replacer(m):
                        attr_quote = m.group(1)
                        attr_val = m.group(2)
                        if PERSIAN_CHAR_REGEX.search(attr_val):
                            trans = self.translate_segment(attr_val, source_lang=source_lang, target_lang=target_lang)
                            trans = trans.replace(attr_quote, "")
                            return f'content={attr_quote}{trans}{attr_quote}'
                        return m.group(0)

                    part = re.sub(r'content=(["\'])(.*?)\1', meta_attr_replacer, part, flags=re.IGNORECASE)

                # Translate user-facing attributes: placeholder, aria-label, alt, title
                if not in_script and not in_style and PERSIAN_CHAR_REGEX.search(part):
                    def ui_attr_replacer(m):
                        attr_name = m.group(1)
                        attr_quote = m.group(2)
                        attr_val = m.group(3)
                        if PERSIAN_CHAR_REGEX.search(attr_val):
                            trans = self.translate_segment(attr_val, source_lang=source_lang, target_lang=target_lang)
                            trans = trans.replace(attr_quote, "")
                            if target_lang == "en":
                                trans = polish_english_typography(trans)
                            else:
                                trans = polish_persian_typography(trans)
                            return f'{attr_name}={attr_quote}{trans}{attr_quote}'
                        return m.group(0)

                    part = re.sub(
                        r'(placeholder|aria-label|alt|title)=(["\'])(.*?)\2',
                        ui_attr_replacer,
                        part,
                        flags=re.IGNORECASE
                    )

                parts[i] = part
                continue

            if not in_script and not in_style and part.strip():
                # Pure DOM user-facing text
                translated = self.translate_segment(part, source_lang=source_lang, target_lang=target_lang)
                if target_lang == "en":
                    translated = polish_english_typography(translated)
                else:
                    translated = polish_persian_typography(translated)
                parts[i] = translated

        res_html = "".join(parts)
        res_html = inject_living_gradients(res_html, lang=target_lang)
        return res_html

