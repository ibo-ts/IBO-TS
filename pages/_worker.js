const FA_HOST = 'ibo-ts.ir';

function rewriteSeo(html, url) {
  const host = url.hostname.toLowerCase();
  const isIr = host === FA_HOST || host === `www.${FA_HOST}` || host.endsWith('.ibo-ts.ir');
  const locale = isIr ? 'fa' : 'en';
  const origin = isIr ? 'https://ibo-ts.ir' : 'https://ibo-ts.com';
  const other = isIr ? 'https://ibo-ts.com' : 'https://ibo-ts.ir';
  let path = url.pathname || '/';
  if (!path.startsWith('/')) path = '/' + path;
  const pagePath = path === '/' ? '/' : (path.endsWith('/') ? path : path + '/');
  const selfUrl = `${origin}${pagePath}`;
  const otherUrl = `${other}${pagePath}`;
  const defaultUrl = `https://ibo-ts.com${pagePath}`;

  html = html.replace(/<html([^>]*?)lang="[^"]*"([^>]*?)dir="[^"]*"/i, `<html$1lang="${locale === 'fa' ? 'fa' : 'en'}"$2dir="${locale === 'fa' ? 'rtl' : 'ltr'}"`);
  html = html.replace(/(<link id="seo-canonical" rel="canonical" href=")[^"]*(")/i, `$1${selfUrl}$2`);
  html = html.replace(/(<link id="seo-alt-self" rel="alternate" hreflang=")[^"]*(" href=")[^"]*(")/i, `$1${locale === 'fa' ? 'fa-IR' : 'en'}$2${selfUrl}$3`);
  html = html.replace(/(<link id="seo-alt-other" rel="alternate" hreflang=")[^"]*(" href=")[^"]*(")/i, `$1${locale === 'fa' ? 'en' : 'fa-IR'}$2${otherUrl}$3`);
  html = html.replace(/(<link id="seo-alt-default" rel="alternate" hreflang="x-default" href=")[^"]*(")/i, `$1${defaultUrl}$2`);
  html = html.replace(/(<meta property="og:url" content=")[^"]*(" id="seo-og-url")/i, `$1${selfUrl}$2`);
  html = html.replace(/(<meta property="twitter:url" content=")[^"]*(")/i, `$1${selfUrl}$2`);
  html = html.replace(/(<meta property="og:locale" content=")[^"]*(")/i, `$1${locale === 'fa' ? 'fa_IR' : 'en_US'}$2`);
  html = html.replace(/(<link id="pwa-manifest" rel="manifest" href=")[^"]*(")/i, `$1${locale === 'fa' ? '/manifest.json' : '/manifest.en.json'}$2`);

  const en = {
    '/': ['IBO-TS | Algorithmic Trading & Market Analysis','Explore IBO-TS, a trading analysis platform with market tools, configurable workflows, and risk-management features. Review documentation before using any capability.'],
    '/features': ['IBO-TS Features | Tools, Dashboard, and Reports','Explore IBO-TS features: multi-exchange dashboard, reports, supported connections, and analysis tools in one platform.'],
    '/signals': ['IBO-TS Signals & Analysis | Overview','Overview of analysis and signal features in IBO-TS. Review documentation and risk before using any capability.'],
    '/performance': ['Performance & Reports | IBO-TS','Overview of reports and performance metrics in IBO-TS. Past results do not guarantee future performance.'],
    '/pricing': ['Plans & Pricing | IBO-TS',"Compare IBO-TS plans and subscription options. Review each plan's details before purchase."],
    '/affiliate': ['Affiliate Program | IBO-TS','IBO-TS affiliate program information. Review participation terms and details before joining.'],
    '/faq': ['FAQ | IBO-TS','Answers to common questions about IBO-TS features, connections, subscriptions, and usage.'],
    '/support': ['Support | IBO-TS','How to contact IBO-TS support and access guides and resources.'],
    '/download': ['Download & Access | IBO-TS','Review IBO-TS access and download options. Check device compatibility before installing.'],
    '/about': ['About IBO-TS','Learn about IBO-TS, its mission, and product approach to market analysis and trading workflow tools.'],
    '/ai': ['AI Tools | IBO-TS','Overview of AI capabilities in IBO-TS with conservative, reviewable descriptions.'],
    '/terms': ['Terms of Use | IBO-TS','Read the terms of use for IBO-TS services and website.'],
    '/privacy': ['Privacy Policy | IBO-TS','Read IBO-TS privacy policy about data, cookies, and user rights.'],
  };
  const fa = {
    '/': ['IBO-TS | تحلیل بازار و معاملات الگوریتمی','با IBO-TS ابزارهای تحلیل بازار و گردش‌کار معاملاتی را در یک پلتفرم بررسی کنید. امکانات، اتصال‌های پشتیبانی‌شده و گزینه‌های اشتراک را پیش از استفاده مشاهده کنید.'],
    '/features': ['امکانات IBO-TS | ابزارها، داشبورد و گزارش‌ها','امکانات IBO-TS را بررسی کنید: داشبورد چندبازاره، گزارش‌ها، اتصال‌های پشتیبانی‌شده و ابزارهای تحلیل در یک پلتفرم.'],
    '/signals': ['سیگنال‌ها و تحلیل IBO-TS | نمای کلی','مرور کلی قابلیت‌های تحلیل و سیگنال در IBO-TS. پیش از استفاده، مستندات و ریسک هر قابلیت را بررسی کنید.'],
    '/performance': ['عملکرد و گزارش‌ها | IBO-TS','نمای کلی گزارش‌ها و معیارهای عملکرد در IBO-TS. نتایج گذشته تضمین عملکرد آینده نیستند.'],
    '/pricing': ['پلن‌ها و قیمت‌گذاری | IBO-TS','پلن‌ها و گزینه‌های اشتراک IBO-TS را مقایسه کنید. جزئیات هر پلن را پیش از خرید بررسی کنید.'],
    '/affiliate': ['برنامه همکاری | IBO-TS','اطلاعات برنامه همکاری IBO-TS. شرایط و جزئیات مشارکت را قبل از اقدام بررسی کنید.'],
    '/faq': ['سوالات متداول | IBO-TS','پاسخ سوالات متداول درباره امکانات، اتصال‌ها، اشتراک و استفاده از IBO-TS.'],
    '/support': ['پشتیبانی | IBO-TS','راه‌های ارتباط با پشتیبانی IBO-TS و دسترسی به راهنما و منابع.'],
    '/download': ['دانلود و دسترسی | IBO-TS','گزینه‌های دسترسی و دانلود IBO-TS را بررسی کنید. سازگاری دستگاه را پیش از نصب بررسی کنید.'],
    '/about': ['درباره IBO-TS','با IBO-TS، مأموریت و رویکرد محصول برای ابزارهای تحلیل بازار و گردش‌کار معاملاتی آشنا شوید.'],
    '/ai': ['ابزارهای هوش مصنوعی | IBO-TS','مرور قابلیت‌های هوش مصنوعی در IBO-TS با توضیحات محافظه‌کارانه و قابل بررسی.'],
    '/terms': ['شرایط استفاده | IBO-TS','شرایط استفاده از خدمات و وب‌سایت IBO-TS را مطالعه کنید.'],
    '/privacy': ['سیاست حریم خصوصی | IBO-TS','سیاست حریم خصوصی IBO-TS درباره داده‌ها، کوکی‌ها و حقوق کاربران را مطالعه کنید.'],
  };
  const dict = isIr ? fa : en;
  const key = path === '/' ? '/' : path.replace(/\/$/, '');
  const m = dict[key];
  if (m) {
    const [title, desc] = m;
    html = html.replace(/<title>[^<]*<\/title>/i, `<title>${title}</title>`);
    html = html.replace(/(<meta name="title" content=")[^"]*(")/i, `$1${title}$2`);
    html = html.replace(/(<meta name="description" content=")[^"]*(")/i, `$1${desc}$2`);
    html = html.replace(/(<meta property="og:title" content=")[^"]*(")/i, `$1${title}$2`);
    html = html.replace(/(<meta property="og:description" content=")[^"]*(")/i, `$1${desc}$2`);
    html = html.replace(/(<meta property="twitter:title" content=")[^"]*(")/i, `$1${title}$2`);
    html = html.replace(/(<meta property="twitter:description" content=")[^"]*(")/i, `$1${desc}$2`);
  }

  // Crawl-visible fallback body (static shell is shared). Keep conservative, no fake claims.
  const h1 = isIr ? {
    '/':'بازار را بهتر تحلیل کنید؛ با IBO-TS',
    '/features':'امکانات IBO-TS برای تحلیل و مدیریت گردش‌کار معاملاتی',
    '/signals':'سیگنال‌ها و تحلیل در IBO-TS',
    '/performance':'گزارش‌ها و نمای کلی عملکرد',
    '/pricing':'پلن‌ها و قیمت‌گذاری IBO-TS',
    '/affiliate':'برنامه همکاری IBO-TS',
    '/faq':'سوالات متداول IBO-TS',
    '/support':'پشتیبانی IBO-TS',
    '/download':'دانلود و دسترسی به IBO-TS',
    '/about':'درباره IBO-TS',
    '/ai':'ابزارهای هوش مصنوعی در IBO-TS',
    '/terms':'شرایط استفاده',
    '/privacy':'سیاست حریم خصوصی',
  } : {
    '/':'Analyze markets with more clarity — IBO-TS',
    '/features':'IBO-TS features for analysis and trading workflows',
    '/signals':'Signals and analysis in IBO-TS',
    '/performance':'Performance overview and reports',
    '/pricing':'IBO-TS plans and pricing',
    '/affiliate':'IBO-TS affiliate program',
    '/faq':'IBO-TS frequently asked questions',
    '/support':'IBO-TS support',
    '/download':'Download and access IBO-TS',
    '/about':'About IBO-TS',
    '/ai':'AI tools in IBO-TS',
    '/terms':'Terms of use',
    '/privacy':'Privacy policy',
  };
  const intro = isIr
    ? 'IBO-TS ابزارهای تحلیل بازار و گردش‌کار معاملاتی را در یک پلتفرم گرد هم می‌آورد. امکانات، مستندات و شرایط استفاده را پیش از تصمیم‌گیری بررسی کنید.'
    : 'IBO-TS brings market analysis and trading workflow tools into one platform. Review features, documentation, and terms before making decisions.';
  const h1Text = h1[key] || (isIr ? h1['/'] : h1['/']);
  html = html.replace(/(<h1[^>]*data-seo="h1"[^>]*>).*?(<\/h1>)/i, `$1${h1Text}$2`);
  html = html.replace(/(<p[^>]*data-seo="intro"[^>]*>).*?(<\/p>)/i, `$1${intro}$2`);
  if (!isIr) {
    html = html.replace(/>\s*خانه\s*</g, '>Home<')
               .replace(/>\s*امکانات\s*</g, '>Features<')
               .replace(/>\s*سیگنال‌ها\s*</g, '>Signals<')
               .replace(/>\s*کارنامه عملکرد\s*</g, '>Performance<')
               .replace(/>\s*پلن‌ها\s*</g, '>Pricing<')
               .replace(/>\s*همکاری در فروش\s*</g, '>Affiliate<')
               .replace(/>\s*سوالات متداول\s*</g, '>FAQ<')
               .replace(/>\s*پشتیبانی\s*</g, '>Support<')
               .replace(/>\s*دانلود\s*</g, '>Download<')
               .replace(/>\s*درباره ما\s*</g, '>About<')
               .replace(/>\s*هوش مصنوعی\s*</g, '>AI<')
               .replace(/>\s*شرایط استفاده\s*</g, '>Terms<')
               .replace(/>\s*حریم خصوصی\s*</g, '>Privacy<');
  }
  return { html, isIr };
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const host = url.hostname.toLowerCase();
    const path = url.pathname;

    // www -> apex (301)
    if (host === 'www.ibo-ts.com') {
      return Response.redirect(`https://ibo-ts.com${url.pathname}${url.search}`, 301);
    }
    if (host === 'www.ibo-ts.ir') {
      return Response.redirect(`https://ibo-ts.ir${url.pathname}${url.search}`, 301);
    }

    const isIr = host === 'ibo-ts.ir' || host.endsWith('.ibo-ts.ir');

    // Domain-aware robots
    if (path === '/robots.txt') {
      const body = isIr
        ? `User-agent: *\nAllow: /\nDisallow: /api/\nDisallow: /admin/\nDisallow: /settings\nDisallow: /profile\nDisallow: /dashboard\n\nSitemap: https://ibo-ts.ir/sitemap.ir.xml\nSitemap: https://ibo-ts.com/sitemap.xml\n`
        : `User-agent: *\nAllow: /\nDisallow: /api/\nDisallow: /admin/\nDisallow: /settings\nDisallow: /profile\nDisallow: /dashboard\n\nSitemap: https://ibo-ts.com/sitemap.xml\nSitemap: https://ibo-ts.ir/sitemap.ir.xml\n`;
      return new Response(body, { headers: { 'content-type': 'text/plain; charset=utf-8', 'cache-control': 'public, max-age=3600', 'x-seo-mw': '1' } });
    }

    // Domain-aware sitemap.xml
    if (path === '/sitemap.xml' && isIr) {
      const irUrl = new URL(url.toString());
      irUrl.pathname = '/sitemap.ir.xml';
      const irRes = await env.ASSETS.fetch(new Request(irUrl.toString(), request));
      const body = await irRes.text();
      return new Response(body, { status: 200, headers: { 'content-type': 'application/xml; charset=utf-8', 'cache-control': 'public, max-age=3600', 'x-seo-mw': '1' } });
    }

    // API proxy (same-origin /api/* on pages domain)
    if (path.startsWith('/api/')) {
      const targetUrl = `https://api.ibo-ts.com${url.pathname}${url.search}`;
      const headers = new Headers(request.headers);
      headers.set('X-Forwarded-Host', url.hostname);
      const init = { method: request.method, headers, redirect: 'manual' };
      if (!['GET', 'HEAD'].includes(request.method)) init.body = request.body;
      return fetch(targetUrl, init);
    }

    // Static assets passthrough
    const res = await env.ASSETS.fetch(request);
    const ct = res.headers.get('content-type') || '';
    if (!ct.includes('text/html')) return res;

    const html = await res.text();
    const { html: out } = rewriteSeo(html, url);
    const headers = new Headers(res.headers);
    headers.set('x-seo-mw', '1');
    headers.set('content-language', isIr ? 'fa-IR' : 'en');
    headers.set('vary', 'Accept-Language');
    return new Response(out, { status: res.status, statusText: res.statusText, headers });
  }
};
