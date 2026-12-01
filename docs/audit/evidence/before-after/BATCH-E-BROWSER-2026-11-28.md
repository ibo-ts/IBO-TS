# قبل/بعد — Batch E: مرور عمیق مرورگری

| # | مورد | قبل | بعد (DOM زنده) |
|---|---|---|---|
| ۱ | canonical `/pricing` روی `.com` | `https://ibo-ts.com/` | `https://ibo-ts.com/pricing/` |
| ۲ | canonical `/pricing` روی `.ir` | `https://ibo-ts.com/` | `https://ibo-ts.ir/pricing/` |
| ۳ | hreflang self روی `.ir` | `en` | `fa-IR` |
| ④ | `og:url` | `https://ibo-ts.com/` | per-path |
| ⑤ | `twitter:url` | `https://ibo-ts.com/` | per-path |
| ⑥ | `og:locale` روی `.com` | `fa_IR` | `en_US` |
| ⑦ | `/api/v1/auth/session-resolve` (guest) | 401 در console | **200** `{"status":"no_session","token":null}` |
| ⑧ | `/signals` h1 | وجود ندارد | معوق (rebuild فرانت) |
| ⑨ | ۵ مسیر `/features/*` | محتوای تکراری | معوق |
| ۱۰ | هدفهای لمسی <40px | ۱۷–۲۷ | معوق (rebuild فرانت) |

## لینکها
- https://ibo-ts.com/pricing
- https://ibo-ts.ir/pricing
- https://ibo-ts.com/api/v1/auth/session-resolve

## اسکریپتهای اعمال
- `docs/audit/scripts/apply_seo_fix_batch_e.py` (per-path canonical)
- `docs/audit/scripts/apply_seo_fix_batch_f.py` (deferred meta)
