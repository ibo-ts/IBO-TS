import { getRouteMeta, normalizePublicPath } from './publicRouteMeta';

function upsertMeta(selector: string, attrs: Record<string, string>, content: string) {
  let el = document.head.querySelector(selector) as HTMLMetaElement | null;
  if (!el) {
    el = document.createElement('meta');
    Object.entries(attrs).forEach(([k, v]) => el!.setAttribute(k, v));
    document.head.appendChild(el);
  }
  el.setAttribute('content', content);
}

function upsertLink(id: string, rel: string, href: string, extra?: Record<string, string>) {
  let el = document.head.querySelector(`#${id}`) as HTMLLinkElement | null;
  if (!el) {
    el = document.createElement('link');
    el.id = id;
    el.rel = rel;
    document.head.appendChild(el);
  }
  el.setAttribute('href', href);
  if (extra) Object.entries(extra).forEach(([k, v]) => el!.setAttribute(k, v));
}

export function applyRouteMeta(pathname: string, locale: 'en' | 'fa') {
  if (typeof document === 'undefined') return;
  const path = normalizePublicPath(pathname);
  const meta = getRouteMeta(path);
  const isIr = locale === 'fa';
  const origin = isIr ? 'https://ibo-ts.ir' : 'https://ibo-ts.com';
  const other = isIr ? 'https://ibo-ts.com' : 'https://ibo-ts.ir';
  const pagePath = path === '/' ? '/' : `${path}/`;
  const selfUrl = `${origin}${pagePath}`;
  const otherUrl = `${other}${pagePath}`;

  const title = meta ? (isIr ? meta.fa.title : meta.en.title) : (isIr ? 'IBO-TS | تحلیل بازار و معاملات الگوریتمی' : 'IBO-TS | Algorithmic Trading & Market Analysis');
  const description = meta ? (isIr ? meta.fa.description : meta.en.description) : (isIr ? 'با IBO-TS ابزارهای تحلیل بازار و گردش‌کار معاملاتی را در یک پلتفرم بررسی کنید.' : 'Explore IBO-TS, a trading analysis platform with market tools, configurable workflows, and risk-management features.');

  document.title = title;
  upsertMeta('meta[name="title"]', { name: 'title' }, title);
  upsertMeta('meta[name="description"]', { name: 'description' }, description);
  const socialImage = `${origin}/assets/ibots_logo_transparent.png`;
  upsertMeta('meta[property="og:title"]', { property: 'og:title' }, title);
  upsertMeta('meta[property="og:description"]', { property: 'og:description' }, description);
  upsertMeta('meta[property="og:type"]', { property: 'og:type' }, 'website');
  upsertMeta('meta[property="og:url"]', { property: 'og:url' }, selfUrl);
  upsertMeta('meta[property="og:site_name"]', { property: 'og:site_name' }, 'IBO-TS');
  upsertMeta('meta[property="og:locale"]', { property: 'og:locale' }, isIr ? 'fa_IR' : 'en_US');
  upsertMeta('meta[property="og:image"]', { property: 'og:image' }, socialImage);
  upsertMeta('meta[property="twitter:card"]', { property: 'twitter:card' }, 'summary_large_image');
  upsertMeta('meta[property="twitter:title"]', { property: 'twitter:title' }, title);
  upsertMeta('meta[property="twitter:description"]', { property: 'twitter:description' }, description);
  upsertMeta('meta[property="twitter:url"]', { property: 'twitter:url' }, selfUrl);
  upsertMeta('meta[property="twitter:image"]', { property: 'twitter:image' }, socialImage);
  upsertMeta('meta[name="robots"]', { name: 'robots' }, meta?.indexable === false ? 'noindex, nofollow' : 'index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1');

  // Canonical & reciprocal hreflang: same-path equivalents only for indexable public routes.
  upsertLink('seo-canonical', 'canonical', selfUrl);
  if (meta?.indexable !== false) {
    upsertLink('seo-alt-self', 'alternate', selfUrl, { hreflang: isIr ? 'fa-IR' : 'en' });
    upsertLink('seo-alt-other', 'alternate', otherUrl, { hreflang: isIr ? 'en' : 'fa-IR' });
    upsertLink('seo-alt-default', 'alternate', `https://ibo-ts.com${pagePath}`, { hreflang: 'x-default' });
  }
}
