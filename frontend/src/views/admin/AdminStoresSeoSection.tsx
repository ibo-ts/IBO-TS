import React, { useState, useEffect, useCallback } from 'react';
import { useI18n } from '../../i18n';
import {
  AdminMasterService,
  StoresSeoHubResponse,
} from '../../services/adminMaster';
import { dispatchToast } from '../../services/toast';
import {
  AlertTriangle,
  CheckCircle2,
  Download,
  ExternalLink,
  FileText,
  Globe,
  Key,
  RefreshCw,
  ShieldCheck,
  Smartphone,
} from '../../components/common/TailwindIcons';

export const AdminStoresSeoSection: React.FC = () => {
  const { locale } = useI18n();
  const isEn = locale === 'en';

  const [loading, setLoading] = useState(true);
  const [data, setData] = useState<StoresSeoHubResponse | null>(null);
  const [connectingBazaar, setConnectingBazaar] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await AdminMasterService.getStoresSeoHub();
      setData(res);
    } catch (err: any) {
      dispatchToast(err.message || 'Failed to load stores & SEO hub', 'error');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const handleConnectBazaar = async () => {
    setConnectingBazaar(true);
    try {
      const res = await AdminMasterService.getBazaarConnectUrl();
      if (res.authorize_url) {
        window.open(res.authorize_url, '_blank', 'noopener,noreferrer');
        dispatchToast('صفحه مجوز کافه‌بازار در تب جدید باز شد.', 'info');
      } else {
        dispatchToast(res.error || 'خطا در دریافت لینک OAuth کافه‌بازار', 'error');
      }
    } catch (err: any) {
      dispatchToast(err.message || 'Bazaar OAuth initiation failed', 'error');
    } finally {
      setConnectingBazaar(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Signing & Store Billing Readiness Header */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4 text-xs">
        <div className="bg-white rounded-3xl border border-slate-200 p-6 shadow-sm space-y-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2 font-black text-sm text-slate-900">
              <Key className="h-5 w-5 text-indigo-600" />
              <span>امضا و امنیت بیلد Android APK</span>
            </div>
            <button onClick={load} className="p-1.5 rounded-lg border border-slate-200 cursor-pointer">
              <RefreshCw className={`h-3.5 w-3.5 ${loading ? 'animate-spin' : ''}`} />
            </button>
          </div>
          {data && (
            <div className="space-y-2 pt-1">
              <div className="p-3 rounded-2xl bg-slate-50 border border-slate-100 flex items-center justify-between">
                <span className="font-bold text-slate-600">فایل Keystore اختصاصی (.jks)</span>
                {data.signing.keystore_exists ? (
                  <span className="text-emerald-700 font-black">✓ موجود ({data.signing.keystore_size_kb} KB)</span>
                ) : (
                  <span className="text-rose-600 font-black">موجود نیست</span>
                )}
              </div>
              <div className="p-3 rounded-2xl bg-slate-50 border border-slate-100 flex items-center justify-between">
                <span className="font-bold text-slate-600">کلید RSA پرداخت مایکت</span>
                <span className={data.signing.myket_rsa_configured ? 'text-emerald-700 font-black' : 'text-amber-700 font-black'}>
                  {data.signing.myket_rsa_configured ? '✓ تنظیم‌شده' : 'تنظیم‌نشده'}
                </span>
              </div>
            </div>
          )}
        </div>

        {/* Cafe Bazaar OAuth2 Status Card */}
        <div className="bg-white rounded-3xl border border-slate-200 p-6 shadow-sm space-y-3">
          <div className="flex items-center gap-2 font-black text-sm text-slate-900">
            <ShieldCheck className="h-5 w-5 text-emerald-600" />
            <span>درگاه احراز کافه‌بازار (OAuth2 Refresh)</span>
          </div>
          {data && (
            <div className="space-y-2.5 pt-1">
              <div className="p-3 rounded-2xl bg-slate-50 border border-slate-100 flex items-center justify-between">
                <span className="font-bold text-slate-600">وضعیت توکن رفرش بازار</span>
                {data.signing.bazaar_oauth_ready ? (
                  <span className="text-emerald-700 font-black flex items-center gap-1">
                    <CheckCircle2 className="h-4 w-4" /> متصل و آماده
                  </span>
                ) : (
                  <span className="text-amber-700 font-black flex items-center gap-1">
                    <AlertTriangle className="h-4 w-4" /> نیازمند اتصال اولیه
                  </span>
                )}
              </div>
              <div className="text-[11px] font-mono text-slate-500 truncate" title={data.signing.bazaar_redirect_uri}>
                Callback: {data.signing.bazaar_redirect_uri}
              </div>
              <button
                disabled={connectingBazaar}
                onClick={handleConnectBazaar}
                className="w-full flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white font-black cursor-pointer disabled:opacity-50"
              >
                <ExternalLink className="h-4 w-4" />
                <span>{connectingBazaar ? 'در حال دریافت لینک...' : 'اتصال / تمدید مجوز OAuth کافه‌بازار'}</span>
              </button>
            </div>
          )}
        </div>

        {/* Dual-Domain GTM/GA4 Matrix */}
        <div className="bg-white rounded-3xl border border-slate-200 p-6 shadow-sm space-y-3">
          <div className="flex items-center gap-2 font-black text-sm text-slate-900">
            <Globe className="h-5 w-5 text-sky-600" />
            <span>معماری سئو و تلمتری دو دامنه</span>
          </div>
          {data && (
            <div className="space-y-2 pt-1">
              {(['ir', 'com'] as const).map((k) => {
                const dom = data.dual_domain[k];
                return (
                  <div key={k} className="p-3 rounded-2xl bg-slate-50 border border-slate-100 space-y-1">
                    <div className="flex items-center justify-between font-black text-slate-900">
                      <span>{k === 'ir' ? '🇮🇷' : '🌐'} {dom.domain}</span>
                      <span className="text-[10px] px-2 py-0.5 rounded bg-indigo-100 text-indigo-700">
                        {dom.language.toUpperCase()} • {dom.dir}
                      </span>
                    </div>
                    <div className="font-mono text-[10px] text-slate-500">
                      GTM: {dom.gtm_id} • GA4: {dom.ga4_id}
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      </div>

      {/* 10-Market Android Store Compliance & APK Distribution Matrix */}
      <div className="bg-white rounded-3xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="p-5 border-b border-slate-100 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Smartphone className="h-5 w-5 text-indigo-600" />
            <h3 className="text-sm font-black text-slate-900">
              {isEn ? '10-Store Android APK Release & Compliance Matrix' : 'جدول انطباق و توزیع ۱۰ نسخه استور اندروید (APKs)'}
            </h3>
          </div>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-xs text-start">
            <thead className="bg-slate-50 border-b border-slate-200 text-slate-500 font-black">
              <tr>
                <th className="py-3 px-4 text-start">مارکت / نسخه</th>
                <th className="py-3 px-4 text-start">فایل APK</th>
                <th className="py-3 px-4 text-start">درگاه پرداخت</th>
                <th className="py-3 px-4 text-start">ایزوله‌سازی کریپتو/افیلیت</th>
                <th className="py-3 px-4 text-start">نحوه سروینگ</th>
                <th className="py-3 px-4 text-end">لینک دانلود</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {(data?.stores || []).map((st) => (
                <tr key={st.id} className="hover:bg-slate-50">
                  <td className="py-3 px-4">
                    <div className="font-black text-slate-900">{st.name_fa}</div>
                    <div className="text-[10px] text-slate-400">{st.name_en} ({st.region})</div>
                  </td>
                  <td className="py-3 px-4 font-mono font-bold text-slate-700">{st.apk}</td>
                  <td className="py-3 px-4 font-mono text-[11px] text-slate-600">{st.iap_billing}</td>
                  <td className="py-3 px-4">
                    {st.crypto_isolated ? (
                      <span className="px-2 py-0.5 rounded bg-emerald-50 text-emerald-700 border border-emerald-200 text-[10px] font-bold">
                        ✓ ایزوله (Store Safe)
                      </span>
                    ) : (
                      <span className="px-2 py-0.5 rounded bg-indigo-50 text-indigo-700 border border-indigo-200 text-[10px] font-bold">
                        باز (Full Crypto + Affiliate)
                      </span>
                    )}
                  </td>
                  <td className="py-3 px-4 font-mono text-[11px]">
                    {st.hosted_locally ? (
                      <span className="text-emerald-700 font-bold">Local Disk ({st.size_mb} MB)</span>
                    ) : (
                      <span className="text-slate-500">GitHub Releases (302)</span>
                    )}
                  </td>
                  <td className="py-3 px-4 text-end">
                    <a
                      href={st.download_path}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 px-3 py-1.5 rounded-xl bg-slate-900 hover:bg-slate-800 text-white text-[11px] font-bold"
                    >
                      <Download className="h-3 w-3" />
                      <span>تست دانلود</span>
                    </a>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* SEO / AEO / GEO Crawl & Manifest Files Inspector */}
      <div className="bg-white rounded-3xl border border-slate-200 p-6 shadow-sm space-y-4 text-xs">
        <div className="flex items-center gap-2 font-black text-sm text-slate-900">
          <FileText className="h-5 w-5 text-indigo-600" />
          <span>وضعیت فایل‌های سئو، PWA و استانداردهای موتورهای هوش مصنوعی (LLM / AEO / GEO)</span>
        </div>
        <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-7 gap-3">
          {(data?.seo_assets || []).map((f) => (
            <a
              key={f.name}
              href={`/${f.name}`}
              target="_blank"
              rel="noreferrer"
              className={`p-3 rounded-2xl border block transition-all hover:shadow-sm ${
                f.exists ? 'bg-emerald-50/50 border-emerald-200' : 'bg-rose-50 border-rose-200'
              }`}
            >
              <div className="font-mono font-black text-slate-900 truncate">{f.name}</div>
              <div className="text-[10px] mt-1 font-mono text-slate-600">
                {f.exists ? `✓ ${f.size_kb} KB` : '✗ Missing'}
              </div>
            </a>
          ))}
        </div>
      </div>
    </div>
  );
};
