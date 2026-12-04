export type PublicLocale = 'en' | 'fa';

export interface RouteMeta {
  path: string;
  indexable: boolean;
  en: { title: string; description: string };
  fa: { title: string; description: string };
}

export const PUBLIC_ROUTE_META: RouteMeta[] = [
  {
    path: '/',
    indexable: true,
    en: {
      title: 'IBO-TS | Algorithmic Trading & Market Analysis',
      description: 'Explore IBO-TS, a trading analysis platform with market tools, configurable workflows, and risk-management features. Review its capabilities, supported integrations, and subscription options.',
    },
    fa: {
      title: 'IBO-TS | تحلیل بازار و معاملات الگوریتمی',
      description: 'با IBO-TS ابزارهای تحلیل بازار و گردش‌کار معاملاتی را در یک پلتفرم بررسی کنید. با امکانات، اتصال‌های پشتیبانی‌شده و گزینه‌های اشتراک آشنا شوید و پیش از استفاده، مستندات هر قابلیت را مطالعه کنید.',
    },
  },
  {
    path: '/features',
    indexable: true,
    en: { title: 'Features | IBO-TS', description: 'Review IBO-TS features for market analysis, trading workflows, and risk management. Feature availability may vary by exchange, instrument, and account configuration.' },
    fa: { title: 'امکانات | IBO-TS', description: 'امکانات IBO-TS برای تحلیل بازار، گردش‌کار معاملاتی و مدیریت ریسک را بررسی کنید. دسترسی به قابلیت‌ها ممکن است بر اساس صرافی، نماد و تنظیمات حساب متفاوت باشد.' },
  },
  {
    path: '/signals',
    indexable: true,
    en: { title: 'Signals & Market Monitoring | IBO-TS', description: 'Explore IBO-TS market monitoring and signal-related tools. Access and availability depend on your plan, account configuration, and supported integrations.' },
    fa: { title: 'سیگنال‌ها و پایش بازار | IBO-TS', description: 'ابزارهای پایش بازار و قابلیت‌های مرتبط با سیگنال در IBO-TS را بررسی کنید. دسترسی به این بخش به طرح، تنظیمات حساب و اتصال‌های پشتیبانی‌شده بستگی دارد.' },
  },
  {
    path: '/performance',
    indexable: true,
    en: { title: 'Performance Information | IBO-TS', description: 'Review performance information published by IBO-TS. Past or simulated results do not guarantee future outcomes, and trading involves risk.' },
    fa: { title: 'اطلاعات عملکرد | IBO-TS', description: 'اطلاعات عملکرد منتشرشده توسط IBO-TS را بررسی کنید. نتایج گذشته یا شبیه‌سازی‌شده تضمینی برای نتایج آینده نیستند و معامله‌گری با ریسک همراه است.' },
  },
  {
    path: '/pricing',
    indexable: true,
    en: { title: 'Subscription Options | IBO-TS', description: 'Review subscription options displayed on the official IBO-TS website for current plan details, availability, and terms. Features may depend on the selected plan and configuration.' },
    fa: { title: 'گزینه‌های اشتراک | IBO-TS', description: 'گزینه‌های اشتراک نمایش‌داده‌شده در وب‌سایت رسمی IBO-TS را برای جزئیات، دسترسی و شرایط هر طرح بررسی کنید. امکانات ممکن است به طرح انتخابی و تنظیمات حساب بستگی داشته باشد.' },
  },
  {
    path: '/affiliate',
    indexable: true,
    en: { title: 'Affiliate Program | IBO-TS', description: 'Review IBO-TS affiliate program information, eligibility, and current terms published on the official website. Program details may vary by region and account status.' },
    fa: { title: 'برنامه همکاری در فروش | IBO-TS', description: 'اطلاعات برنامه همکاری در فروش IBO-TS، شرایط مشارکت و جزئیات به‌روز منتشرشده در وب‌سایت رسمی را بررسی کنید. جزئیات برنامه ممکن است بر اساس منطقه و وضعیت حساب متفاوت باشد.' },
  },
  {
    path: '/faq',
    indexable: true,
    en: { title: 'Frequently Asked Questions | IBO-TS', description: 'Find answers to common questions about IBO-TS features, account setup, supported integrations, and risk considerations before using the platform.' },
    fa: { title: 'پرسش‌های متداول | IBO-TS', description: 'پاسخ پرسش‌های رایج درباره امکانات IBO-TS، راه‌اندازی حساب، اتصال‌های پشتیبانی‌شده و نکات ریسک را پیش از استفاده از پلتفرم بررسی کنید.' },
  },
  {
    path: '/support',
    indexable: true,
    en: { title: 'Support | IBO-TS', description: 'Contact IBO-TS through official support channels published on this website. Review documentation and support information before submitting a request.' },
    fa: { title: 'پشتیبانی | IBO-TS', description: 'از طریق کانال‌های رسمی پشتیبانی منتشرشده در این وب‌سایت با IBO-TS در ارتباط باشید. پیش از ارسال درخواست، مستندات و اطلاعات پشتیبانی را بررسی کنید.' },
  },
  {
    path: '/download',
    indexable: true,
    en: { title: 'Download | IBO-TS', description: 'Download official IBO-TS applications from verified sources. Availability and installation options may vary by platform and region.' },
    fa: { title: 'دانلود | IBO-TS', description: 'اپلیکیشن‌های رسمی IBO-TS را از منابع تأییدشده دانلود کنید. دسترسی و گزینه‌های نصب ممکن است بر اساس پلتفرم و منطقه متفاوت باشد.' },
  },
  {
    path: '/about',
    indexable: true,
    en: { title: 'About IBO-TS | IBO-TS', description: 'Learn about IBO-TS, its public platform capabilities, and where to review official documentation, terms, and support information.' },
    fa: { title: 'درباره IBO-TS | IBO-TS', description: 'با IBO-TS، قابلیت‌های عمومی پلتفرم و مسیرهای دسترسی به مستندات رسمی، قوانین و اطلاعات پشتیبانی آشنا شوید.' },
  },
  {
    path: '/ai',
    indexable: true,
    en: { title: 'AI Guide | IBO-TS', description: 'Read guidance on AI-related features available in IBO-TS, where applicable. Review documentation for feature availability and responsible use considerations.' },
    fa: { title: 'راهنمای هوش مصنوعی | IBO-TS', description: 'راهنمای قابلیت‌های مرتبط با هوش مصنوعی در IBO-TS را در صورت فعال بودن بررسی کنید. برای دسترسی به قابلیت‌ها و استفاده مسئولانه، مستندات را مطالعه کنید.' },
  },
  {
    path: '/terms',
    indexable: true,
    en: { title: 'Terms and Conditions | IBO-TS', description: 'Review the terms and conditions for using IBO-TS services, website content, and account-related features.' },
    fa: { title: 'قوانین و شرایط استفاده | IBO-TS', description: 'قوانین و شرایط استفاده از خدمات، محتوای وب‌سایت و قابلیت‌های مرتبط با حساب در IBO-TS را بررسی کنید.' },
  },
  {
    path: '/privacy',
    indexable: true,
    en: { title: 'Privacy Policy | IBO-TS', description: 'Review how IBO-TS handles personal data, privacy-related requests, and information published in the official privacy policy.' },
    fa: { title: 'سیاست حریم خصوصی | IBO-TS', description: 'نحوه مدیریت داده‌های شخصی، درخواست‌های مرتبط با حریم خصوصی و اطلاعات منتشرشده در سیاست رسمی حریم خصوصی IBO-TS را بررسی کنید.' },
  },
];

export function normalizePublicPath(pathname: string): string {
  const p = (pathname || '/').toLowerCase().replace(/\/+$/, '') || '/';
  if (p.startsWith('/features/')) return '/features';
  return p;
}

export function getRouteMeta(pathname: string): RouteMeta | undefined {
  const p = normalizePublicPath(pathname);
  return PUBLIC_ROUTE_META.find((r) => r.path === p);
}
