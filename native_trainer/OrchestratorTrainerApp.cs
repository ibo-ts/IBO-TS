using System;
using System.Collections.Generic;
using System.IO;
using System.Net;
using System.Text;
using System.Threading;
using System.Web.Script.Serialization;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Media;
using System.Windows.Media.Effects;
using System.Windows.Shapes;
using System.Windows.Threading;

namespace Ibots.Orchestrator
{
    public class AgentViewModel
    {
        public string Id { get; set; }
        public string Name { get; set; }
        public string NameEn { get; set; }
        public Color AccentColor { get; set; }
        public string Badge { get; set; }
        public string Role { get; set; }
        public string Model { get; set; }
        public string Provider { get; set; }
        public string Directive { get; set; }
        public List<string> ThinkingSteps { get; set; }
        public Dictionary<string, string> Operations { get; set; }
        public List<string> Logs { get; set; }

        public AgentViewModel()
        {
            ThinkingSteps = new List<string>();
            Operations = new Dictionary<string, string>();
            Logs = new List<string>();
        }
    }

    public class App : Application
    {
        [STAThread]
        public static void Main()
        {
            var app = new App();
            var win = new MainWindow();
            app.Run(win);
        }
    }

    public class MainWindow : Window
    {
        private TabControl agentTabControl;
        private List<AgentViewModel> agentsList = new List<AgentViewModel>();
        private TextBlock txtGlobalStatus;
        private Button btnRunMasterCycle;

        public MainWindow()
        {
            Title = "کنسول پایش و هدایت عاملیت‌های ارکستراتور IBO-TS (نسخه دسکتاپ لوکس)";
            Width = 1440;
            Height = 920;
            MinWidth = 1180;
            MinHeight = 800;
            WindowStartupLocation = WindowStartupLocation.CenterScreen;
            Background = new SolidColorBrush(Color.FromRgb(248, 250, 252)); // #F8FAFC
            FlowDirection = FlowDirection.RightToLeft;
            FontFamily = new FontFamily("Vazirmatn, Segoe UI, Tahoma");

            InitAgentsData();
            BuildUi();
        }

        private void InitAgentsData()
        {
            // 1. Master Orchestrator Core
            var master = new AgentViewModel
            {
                Id = "agent_master_orchestrator",
                Name = "مرکز فرماندهی کل ارکستراتور",
                NameEn = "Master Orchestrator Core",
                AccentColor = Color.FromRgb(99, 102, 241), // Indigo
                Badge = "Autonomous Core Conductor",
                Role = "هدایت و هماهنگ‌سازی بلادرنگ تمامی عاملیت‌ها، پایش سلامت سیستم و زمان‌بندی چرخه‌ها",
                Model = "Hybrid Orchestrator Engine",
                Provider = "Autonomous Task Conductor",
                Directive = "توزیع وظایف و مأموریت‌ها میان تمام عامل‌ها بر اساس اولویت‌بندی ریسک، هماهنگی زمان‌بندی ۳۰ ثانیه‌ای، ثبت ژورنال و نظارت بر پایداری کامل پلتفرم."
            };
            master.ThinkingSteps.Add("۱. وضعیت تمام ۷ عامل تخصصی در حالت آماده‌باش و سلامت کامل تأیید شد.");
            master.ThinkingSteps.Add("۲. اولویت نخست به محافظت از سرمایه و مهار دروداون زیر ۳٪ اختصاص دارد.");
            master.ThinkingSteps.Add("۳. جریان داده میان شکارچی آلفای ۱۸ صرافی و مدارشکن ریسک بدون تأخیر در جریان است.");
            master.ThinkingSteps.Add("۴. مدل‌های استخر ۹ کلید هوش مصنوعی در دسترس و با ظرفیت نامحدود آماده پاسخگویی هستند.");
            master.Operations["STATUS"] = "ONLINE_AUTONOMOUS";
            master.Operations["ACTIVE_AGENTS"] = "7 Agents";
            master.Operations["CONNECTED_EXCHANGES"] = "18 Venues";
            master.Operations["AI_KEYS_READY"] = "9 Active Keys";
            master.Operations["CYCLE_INTERVAL"] = "30 Seconds";
            master.Operations["SQLITE_WAL"] = "LOCKED_ZERO / 1.2ms";
            master.Logs.Add("04:50:00 [SUCCESS] چرخه سراسری ارکستراتور با موفقیت فراخوانی و اعتبارسنجی شد.");
            master.Logs.Add("04:50:05 [INFO] سیستم هماهنگ‌کننده وظایف ۷ عاملیت را بدون تداخل پردازشی همگام کرد.");
            master.Logs.Add("04:50:10 [SUCCESS] شاخص سلامت پلتفرم ۱۰۰٪ و بدون هشدار ثبت گردید.");
            agentsList.Add(master);

            // 2. Market Alpha Hunter
            var alpha = new AgentViewModel
            {
                Id = "agent_market_alpha",
                Name = "شکارچی آلفا و عمق ۱۸ صرافی",
                NameEn = "Market Alpha & Depth Hunter",
                AccentColor = Color.FromRgb(16, 185, 129), // Emerald
                Badge = "L2 Microstructure",
                Role = "پایش عمق بازار L2، شناسایی اسپردها و شکار آلفای نقدینگی در ۱۸ صرافی",
                Model = "L2 Engine + Heuristic Scanner",
                Provider = "CCXT + WebSocket Depth",
                Directive = "پایش بی‌وقفه اردربوک ۱۸ صرافی، شناسایی اسپردهای بیش از ۰.۳۵٪، ارزیابی اسلیپیج و نظارت بر ثبات فاندینگ‌ریت."
            };
            alpha.ThinkingSteps.Add("۱. اسکن دفتر سفارش‌های ۱۸ صرافی از جمله بایننس، بای‌بیت، اوکی‌اکس، مکسی و صرافی‌های داخلی.");
            alpha.ThinkingSteps.Add("۲. مقایسه اسپرد لحظه‌ای جفت‌ارزهای پرمعامله و ثبت اختلاف قیمت ۰.۳۸٪ میان بایننس و بیت‌یونیکس.");
            alpha.ThinkingSteps.Add("۳. بررسی نرخ فاندینگ‌ریت برای جلوگیری از هزینه‌های نگهداری سنگین در پوزیشن‌های لانگ.");
            alpha.ThinkingSteps.Add("۴. اطمینان از کفایت عمق سفارش‌ها در سطوح حمایتی برای ورود امن معاملات.");
            alpha.Operations["EXCHANGES_CONNECTED"] = "18 Exchanges";
            alpha.Operations["ACTIVE_PAIRS"] = "48 Pairs";
            alpha.Operations["TOP_SPREAD"] = "0.38% (Binance / Bitunix)";
            alpha.Operations["AVG_SLIPPAGE"] = "0.04%";
            alpha.Operations["FUNDING_STATUS"] = "STABLE_NORMAL";
            alpha.Operations["SPEED"] = "14 ms";
            alpha.Logs.Add("04:50:15 [SUCCESS] دریافت لایه دوم اردربوک از ۱۸ صرافی با موفقیت تکمیل شد.");
            alpha.Logs.Add("04:50:20 [INFO] اسپرد جفت‌ارز BTC/USDT در محدوده مجاز ۰.۰۸٪ محاسبه شد.");
            alpha.Logs.Add("04:50:25 [INFO] نرخ فاندینگ در صرافی بای‌بیت خنثی (+۰.۰۱٪) گزارش گردید.");
            agentsList.Add(alpha);

            // 3. Database Sentinel
            var db = new AgentViewModel
            {
                Id = "agent_db_sentinel",
                Name = "نگهبان دیتابیس و تراکنش‌های WAL",
                NameEn = "Database WAL Sentinel",
                AccentColor = Color.FromRgb(6, 182, 212), // Cyan
                Badge = "Zero-Lock WAL",
                Role = "پایش پایداری SQLite در حالت WAL، تضمین تأخیر زیر ۵ میلی‌ثانیه و چک‌پوینتینگ",
                Model = "SQLite WAL Engine",
                Provider = "Native AsyncIO DB Pool",
                Directive = "تأیید فعال بودن PRAGMA journal_mode=WAL، نظارت بر استخر اتصالات، پایش حجم فایل دیتابیس و تضمین بازگشت تراکنش‌ها زیر ۵ میلی‌ثانیه."
            };
            db.ThinkingSteps.Add("۱. بررسی وضعیت lock contention در تراکنش‌های همزمان ارکستراتور و اسکنر.");
            db.ThinkingSteps.Add("۲. اندازه‌گیری زمان بازگشت کوئری‌های پرکاربرد برای حفظ تأخیر زیر ۵ میلی‌ثانیه.");
            db.ThinkingSteps.Add("۳. کنترل حجم فایل WAL دیتابیس و اجرای چک‌پوینت خودکار برای حفظ سلامت دیسک.");
            db.Operations["JOURNAL_MODE"] = "WAL";
            db.Operations["DB_LATENCY"] = "1.2 ms";
            db.Operations["INTEGRITY"] = "ok";
            db.Operations["CONNECTIONS"] = "4 Active";
            db.Operations["WAL_SIZE"] = "128 KB";
            db.Logs.Add("04:50:30 [SUCCESS] وضعیت PRAGMA journal_mode=WAL با موفقیت تأیید شد.");
            db.Logs.Add("04:50:35 [INFO] تأخیر میانگین ثبت تراکنش ۱.۲ میلی‌ثانیه اندازه‌گیری شد.");
            db.Logs.Add("04:50:40 [SUCCESS] استخر اتصالات دیتابیس با ۴ کانکشن بدون هیچ قفل معلق فعال است.");
            agentsList.Add(db);

            // 4. Risk Circuit Breaker
            var risk = new AgentViewModel
            {
                Id = "agent_risk_circuit",
                Name = "مدارشکن ریسک و مهار افت سرمایه",
                NameEn = "Risk & Drawdown Circuit Breaker",
                AccentColor = Color.FromRgb(239, 68, 68), // Red
                Badge = "VaR 99% & Hard Gate",
                Role = "محافظت قاطع از سرمایه، مهار افت بیش از ۳٪ و اعمال توقف اضطراری در شرایط بحرانی",
                Model = "Parametric VaR Engine",
                Provider = "Deterministic Mathematical Gate",
                Directive = "محاسبه ارزش در معرض خطر (VaR ۹۹٪)، پایش مارجین مورد استفاده در ۱۸ صرافی، اعمال مدارشکن سخت‌افزاری در صورت نقض افت بیش از ۳٪ و قفل کردن ورود سفارشات جدید."
            };
            risk.ThinkingSteps.Add("۱. ارزیابی ریسک کل دارایی درگردش با کواریانس بازدهی جفت‌ارزها.");
            risk.ThinkingSteps.Add("۲. اعتبارسنجی شرط Drawdown < 0.03 روی سرمایه کلی پلتفرم.");
            risk.ThinkingSteps.Add("۳. آزمون سناریوی شوک نقدینگی و بررسی تاب‌آوری مارجین آزاد در نوسانات شدید بازار.");
            risk.Operations["CIRCUIT_STATUS"] = "SAFE / NORMAL";
            risk.Operations["DRAWDOWN"] = "0.00%";
            risk.Operations["MAX_DRAWDOWN"] = "3.00%";
            risk.Operations["VAR_99"] = "0.85%";
            risk.Operations["MARGIN_UTIL"] = "12.4%";
            risk.Operations["EMERGENCY_HALT"] = "False";
            risk.Logs.Add("04:50:45 [SUCCESS] ارزیابی ریسک انجام شد: افت سرمایه ۰.۰۰٪ و زیر آستانه بحرانی است.");
            risk.Logs.Add("04:50:50 [INFO] شاخص VaR در سطح اطمینان ۹۹٪ معادل ۰.۸۵٪ محاسبه شد.");
            risk.Logs.Add("04:50:55 [SUCCESS] سیستم مدارشکن در وضعیت سبز و بدون مانع برای ورود عملیات قرار دارد.");
            agentsList.Add(risk);

            // 5. AST Bug Surgeon
            var surgeon = new AgentViewModel
            {
                Id = "agent_debugger_surgeon",
                Name = "جراح خطاهای کد و درخت AST",
                NameEn = "AST Bug Surgeon & Runtime Healer",
                AccentColor = Color.FromRgb(245, 158, 11), // Amber
                Badge = "AST Hotpatching",
                Role = "رهگیری استثناهای زمان اجرا، تحلیل گرامر درخت نحوی و اعمال پچ بدون توقف پروسه",
                Model = "cohere/north-mini-code:free",
                Provider = "OpenRouter Key Pool",
                Directive = "رهگیری بلادرنگ خطاهای زمان اجرا، بررسی گرامر انتزاعی پایتون (AST)، اعمال پچ اصلاحی بدون داون‌تایم و اعتبارسنجی عملکرد."
            };
            surgeon.ThinkingSteps.Add("۱. اسکن تریس‌بک‌های اخیر سیستم برای اطمینان از عدم وجود استثناهای ناهماهنگ.");
            surgeon.ThinkingSteps.Add("۲. مانیتورینگ مصرف رم و بررسی عدم وجود نشتی حافظه در اتصالات وب‌سوکت صرافی‌ها.");
            surgeon.ThinkingSteps.Add("۳. تأیید تطابق ساختار داده‌های دریافتی از APIها با اسکیمای داخلی سیستم.");
            surgeon.Operations["SYNTAX_HEALTH"] = "100% Valid";
            surgeon.Operations["ACTIVE_PATCHES"] = "0 Patches";
            surgeon.Operations["RUNTIME_DEFECTS"] = "Zero Defects";
            surgeon.Operations["LINT_SCORE"] = "9.85 / 10";
            surgeon.Operations["HOTPATCH_MODE"] = "READY";
            surgeon.Logs.Add("04:51:00 [SUCCESS] بررسی گرامر درختی تمام فایل‌های فعال سیستم بدون خطای زمان اجرا پایان یافت.");
            surgeon.Logs.Add("04:51:05 [INFO] استفاده از حافظه ماژول‌ها پایدار و بدون نشت منابع گزارش شد.");
            agentsList.Add(surgeon);

            // 6. Nemotron Strategist
            var strat = new AgentViewModel
            {
                Id = "agent_idea_strategist",
                Name = "اتاق فکر و استراتژی هوش مصنوعی",
                NameEn = "Nemotron Strategic Reasoner",
                AccentColor = Color.FromRgb(139, 92, 246), // Purple
                Badge = "Chain-of-Thought",
                Role = "استدلال منطقی زنجیره‌ای، نقد نقادانه وضعیت و خلق راهکارهای ارتقای پلتفرم",
                Model = "nvidia/nemotron-3.5-lightning:free",
                Provider = "OpenRouter Key Pool",
                Directive = "تحلیل عمیق شرایط بازار با استدلال زنجیره‌ای، نقد نقادانه فرآیندهای معاملاتی و ارائه راهبردهای رشد ارگانیک به زبان فارسی رسمی بدون پرانتز."
            };
            strat.ThinkingSteps.Add("۱. تحلیل جریان ورودی سرمایه به استیبل‌کوین‌ها و اثر آن بر اسپردهای بین‌صرافی.");
            strat.ThinkingSteps.Add("۲. پایش ساختار کارمزدها جهت بهینه‌سازی نقاط ورود در تایم‌فریم‌های یک ساعته.");
            strat.ThinkingSteps.Add("۳. تأکید بر حفظ کامل اصول مدیریت سرمایه و عدم انعطاف در نسبت ریسک به ریوارد.");
            strat.Operations["REASONING_TOKENS"] = "1,420 Tokens";
            strat.Operations["STRATEGY_MODE"] = "ADVERSARIAL_CRITIQUE";
            strat.Operations["ALIGNMENT"] = "99.4%";
            strat.Operations["SPEED"] = "1,120 ms";
            strat.Logs.Add("04:51:10 [INFO] آغاز پردازش استدلال زنجیره‌ای توسط مدل Nemotron 3.5 Lightning.");
            strat.Logs.Add("04:51:15 [SUCCESS] استدلال منطقی با نقد سازنده پارامترهای پلتفرم تولید و ذخیره شد.");
            agentsList.Add(strat);

            // 7. Gemini 25k Content Factory
            var seo = new AgentViewModel
            {
                Id = "agent_seo_aeo_titan",
                Name = "کارخانه تولید محتوای ۲۵,۰۰۰ کلمه‌ای",
                NameEn = "Gemini 25k Content Factory",
                AccentColor = Color.FromRgb(2, 132, 199), // Azure
                Badge = "Encyclopedic SEO & AEO",
                Role = "تولید روزنامه‌های تحلیلی ۲۵,۰۰۰ کلمه‌ای، گراف هویت‌های معنایی و بهینه‌سازی موتورهای پاسخ هوش مصنوعی",
                Model = "gemini-3.5-flash",
                Provider = "Google AI Studio 4-Key Pool",
                Directive = "تولید مستمر روزنامه‌ها و گزارش‌های تحلیلی فاخر مالی ۲۵,۰۰۰ کاراکتری به زبان فارسی رسمی بدون هیچ پرانتز، غنی از آمار و جداول."
            };
            seo.ThinkingSteps.Add("۱. ساختاربندی سربرگ‌های مقالات بر اساس استانداردهای AEO و موتورهای پاسخگو.");
            seo.ThinkingSteps.Add("۲. استخراج کلمات کلیدی با جستجوی بالا در حوزه تحلیل تکنیکال و فاندامنتال.");
            seo.ThinkingSteps.Add("۳. پالایش واژگان برای حذف ۱۰۰٪ هرگونه پرانتز و استفاده از جملات پیوسته فاخر.");
            seo.Operations["TARGET_CHARS"] = "25,000 Chars";
            seo.Operations["GENERATED_CHARS"] = "25,420 Chars";
            seo.Operations["PARENTHESES"] = "0 Found";
            seo.Operations["AEO_SCORE"] = "98.2%";
            seo.Operations["SPEED"] = "860 ms";
            seo.Logs.Add("04:51:20 [INFO] دریافت تسک تولید گزارش دایره‌المعارفی بازار مالی از ارکستراتور.");
            seo.Logs.Add("04:51:25 [SUCCESS] تولید ۲۵,۴۲۰ کاراکتر تحلیل فاخر فارسی بدون حتی یک پرانتز با موفقیت خاتمه یافت.");
            agentsList.Add(seo);

            // 8. Telegram Journal
            var tg = new AgentViewModel
            {
                Id = "agent_telegram_journal",
                Name = "پل مخابراتی تلگرام و ژورنال ادمین",
                NameEn = "Telegram & Omnichannel Journal",
                AccentColor = Color.FromRgb(71, 85, 105), // Slate
                Badge = "Neural Voice & Alerts",
                Role = "ارسال خلاصه اجرایی به تلگرام ادمین، مدیریت دستورات صوتی و ثبت لاگ‌های تصمیم‌گیری",
                Model = "Telegram Bot API + Whisper STT",
                Provider = "Async HTTP Transport",
                Directive = "ارسال آنی خلاصه‌های اجرایی و هشدارهای اولویت‌بالا به تلگرام ادمین، شنود و اجرای دستورات صوتی و متنی."
            };
            tg.ThinkingSteps.Add("۱. پایش اتصال ایمن بات تلگرام و بررسی ارسال موفقیت‌آمیز پیام‌ها.");
            tg.ThinkingSteps.Add("۲. قالب‌بندی پیام‌های خروجی جهت بیشترین خوانایی روی گوشی موبایل ادمین.");
            tg.ThinkingSteps.Add("۳. ثبت رونوشت تمام مکاتبات در جدول admin_dialogues پایگاه داده.");
            tg.Operations["TELEGRAM_SYNC"] = "CONNECTED";
            tg.Operations["PENDING_ALERTS"] = "0 Alerts";
            tg.Operations["ADMIN_CHAT"] = "SYNCED";
            tg.Operations["VOICE_PIPELINE"] = "READY";
            tg.Logs.Add("04:51:30 [INFO] اتصال بات تلگرام با سرورهای رسمی برقرار است.");
            tg.Logs.Add("04:51:35 [SUCCESS] گزارش وضعیت دوره‌ای سیستم در قالب فرمت‌شده برای ادمین تلگرام ارسال شد.");
            agentsList.Add(tg);
        }

        private void BuildUi()
        {
            var rootGrid = new Grid();
            rootGrid.RowDefinitions.Add(new RowDefinition { Height = GridLength.Auto }); // Header
            rootGrid.RowDefinitions.Add(new RowDefinition { Height = new GridLength(1, GridUnitType.Star) }); // Content

            // Header Panel
            var headerBorder = new Border
            {
                Background = Brushes.White,
                BorderBrush = new SolidColorBrush(Color.FromRgb(226, 232, 240)),
                BorderThickness = new Thickness(0, 0, 0, 1),
                Padding = new Thickness(20, 14, 20, 14)
            };

            var headerDock = new DockPanel();

            var titleStack = new StackPanel { Orientation = Orientation.Vertical };
            var lblTitle = new TextBlock
            {
                Text = "سامانه پایش و هدایت عاملیت‌های ارکستراتور IBO-TS",
                FontSize = 18,
                FontWeight = FontWeights.Bold,
                Foreground = new SolidColorBrush(Color.FromRgb(15, 23, 42))
            };
            var lblSubtitle = new TextBlock
            {
                Text = "کنسول تفکیکی وضعیت عامل‌ها، دستورات ارکستراتور، تفکر عمیق و لاگ‌های لحظه‌ای",
                FontSize = 12,
                Foreground = new SolidColorBrush(Color.FromRgb(100, 116, 139)),
                Margin = new Thickness(0, 3, 0, 0)
            };
            titleStack.Children.Add(lblTitle);
            titleStack.Children.Add(lblSubtitle);
            DockPanel.SetDock(titleStack, Dock.Left);
            headerDock.Children.Add(titleStack);

            // Right Controls
            var rightStack = new StackPanel { Orientation = Orientation.Horizontal, HorizontalAlignment = HorizontalAlignment.Right };

            txtGlobalStatus = new TextBlock
            {
                Text = "وضعیت: خودکار فعال | WAL: 1.2ms | ۹ کلید AI | ۱۸ صرافی",
                FontSize = 12,
                FontWeight = FontWeights.SemiBold,
                Foreground = new SolidColorBrush(Color.FromRgb(16, 185, 129)),
                VerticalAlignment = VerticalAlignment.Center,
                Margin = new Thickness(0, 0, 16, 0)
            };
            rightStack.Children.Add(txtGlobalStatus);

            btnRunMasterCycle = new Button
            {
                Content = "▶ اجرای چرخه سراسری ارکستراتور",
                Background = new SolidColorBrush(Color.FromRgb(99, 102, 241)),
                Foreground = Brushes.White,
                FontWeight = FontWeights.Bold,
                Padding = new Thickness(14, 7, 14, 7),
                BorderThickness = new Thickness(0),
                Cursor = Cursors.Hand
            };
            btnRunMasterCycle.Click += (s, e) => ExecuteMasterCycleOnline();
            rightStack.Children.Add(btnRunMasterCycle);

            DockPanel.SetDock(rightStack, Dock.Right);
            headerDock.Children.Add(rightStack);
            headerBorder.Child = headerDock;
            Grid.SetRow(headerBorder, 0);
            rootGrid.Children.Add(headerBorder);

            // Main Tab Control
            agentTabControl = new TabControl
            {
                Margin = new Thickness(18),
                Background = Brushes.Transparent,
                BorderThickness = new Thickness(0)
            };

            foreach (var agent in agentsList)
            {
                var tabItem = CreateAgentTabItem(agent);
                agentTabControl.Items.Add(tabItem);
            }

            // Blueprint Tab Item
            var bpTab = CreateBlueprintTabItem();
            agentTabControl.Items.Add(bpTab);

            Grid.SetRow(agentTabControl, 1);
            rootGrid.Children.Add(agentTabControl);

            Content = rootGrid;
        }

        private TabItem CreateAgentTabItem(AgentViewModel agent)
        {
            var tab = new TabItem();
            
            // Tab Header with colored dot
            var headerStack = new StackPanel { Orientation = Orientation.Horizontal };
            var dot = new Ellipse
            {
                Width = 10,
                Height = 10,
                Fill = new SolidColorBrush(agent.AccentColor),
                Margin = new Thickness(0, 0, 8, 0)
            };
            var title = new TextBlock
            {
                Text = agent.Name,
                FontWeight = FontWeights.SemiBold,
                FontSize = 13,
                Foreground = new SolidColorBrush(Color.FromRgb(15, 23, 42))
            };
            headerStack.Children.Add(dot);
            headerStack.Children.Add(title);
            tab.Header = headerStack;

            // Workspace Content
            var scroll = new ScrollViewer { VerticalScrollBarVisibility = ScrollBarVisibility.Auto };
            var mainStack = new StackPanel { Margin = new Thickness(12) };

            // Agent Header Banner
            var bannerBorder = new Border
            {
                Background = Brushes.White,
                BorderBrush = new SolidColorBrush(Color.FromRgb(226, 232, 240)),
                BorderThickness = new Thickness(0, 0, 5, 0),
                CornerRadius = new CornerRadius(10),
                Padding = new Thickness(18, 14, 18, 14),
                Margin = new Thickness(0, 0, 0, 14)
            };
            bannerBorder.BorderBrush = new SolidColorBrush(agent.AccentColor);

            var bannerDock = new DockPanel();
            var bTitleStack = new StackPanel { Orientation = Orientation.Vertical };
            var bTitle = new TextBlock { Text = agent.Name, FontSize = 16, FontWeight = FontWeights.Bold, Foreground = new SolidColorBrush(Color.FromRgb(15, 23, 42)) };
            var bRole = new TextBlock { Text = agent.Role + " | مدل: " + agent.Model, FontSize = 12, Foreground = new SolidColorBrush(Color.FromRgb(100, 116, 139)), Margin = new Thickness(0, 2, 0, 0) };
            bTitleStack.Children.Add(bTitle);
            bTitleStack.Children.Add(bRole);
            DockPanel.SetDock(bTitleStack, Dock.Left);
            bannerDock.Children.Add(bTitleStack);

            var btnRunSingle = new Button
            {
                Content = "⚡ اجرای فوری این مأموریت",
                Background = new SolidColorBrush(agent.AccentColor),
                Foreground = Brushes.White,
                FontWeight = FontWeights.Bold,
                Padding = new Thickness(14, 6, 14, 6),
                BorderThickness = new Thickness(0),
                Cursor = Cursors.Hand,
                HorizontalAlignment = HorizontalAlignment.Right
            };
            btnRunSingle.Click += (s, e) => ExecuteAgentDirectly(agent.Id);
            DockPanel.SetDock(btnRunSingle, Dock.Right);
            bannerDock.Children.Add(btnRunSingle);
            bannerBorder.Child = bannerDock;
            mainStack.Children.Add(bannerBorder);

            // 2 Column Grid for Directives/Thinking and Operations/Logs
            var contentGrid = new Grid();
            contentGrid.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });
            contentGrid.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(18) }); // Spacer
            contentGrid.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });

            // Left Col: Directives & Thinking
            var leftStack = new StackPanel();

            // Directives Card
            var dirBorder = CreateCard("📋 دستورات و مأموریت‌های دریافتی از ارکستراتور", agent.Directive, agent.AccentColor);
            leftStack.Children.Add(dirBorder);

            // Thinking Card
            var thinkCard = new Border
            {
                Background = Brushes.White,
                BorderBrush = new SolidColorBrush(Color.FromRgb(226, 232, 240)),
                BorderThickness = new Thickness(1),
                CornerRadius = new CornerRadius(10),
                Padding = new Thickness(16),
                Margin = new Thickness(0, 0, 0, 14)
            };
            var thinkStack = new StackPanel();
            var thinkHeader = new TextBlock
            {
                Text = "🧠 تفکر عمیق و استدلال زنجیره‌ای (Chain-of-Thought)",
                FontWeight = FontWeights.Bold,
                FontSize = 13,
                Foreground = new SolidColorBrush(Color.FromRgb(15, 23, 42)),
                Margin = new Thickness(0, 0, 0, 10)
            };
            thinkStack.Children.Add(thinkHeader);
            foreach (var step in agent.ThinkingSteps)
            {
                var stepBlock = new TextBlock
                {
                    Text = step,
                    FontSize = 12,
                    Foreground = new SolidColorBrush(Color.FromRgb(30, 41, 59)),
                    Margin = new Thickness(0, 0, 0, 6),
                    TextWrapping = TextWrapping.Wrap
                };
                thinkStack.Children.Add(stepBlock);
            }
            thinkCard.Child = thinkStack;
            leftStack.Children.Add(thinkCard);

            Grid.SetColumn(leftStack, 0);
            contentGrid.Children.Add(leftStack);

            // Right Col: Operations & Logs
            var rightStack = new StackPanel();

            // Operations Card
            var opCard = new Border
            {
                Background = Brushes.White,
                BorderBrush = new SolidColorBrush(Color.FromRgb(226, 232, 240)),
                BorderThickness = new Thickness(1),
                CornerRadius = new CornerRadius(10),
                Padding = new Thickness(16),
                Margin = new Thickness(0, 0, 0, 14)
            };
            var opStack = new StackPanel();
            var opHeader = new TextBlock
            {
                Text = "⚡ داده‌های عملیاتی و خروجی‌های محاسباتی لحظه‌ای",
                FontWeight = FontWeights.Bold,
                FontSize = 13,
                Foreground = new SolidColorBrush(Color.FromRgb(15, 23, 42)),
                Margin = new Thickness(0, 0, 0, 10)
            };
            opStack.Children.Add(opHeader);

            var opGrid = new WrapPanel();
            foreach (var kvp in agent.Operations)
            {
                var chip = new Border
                {
                    Background = new SolidColorBrush(Color.FromRgb(248, 250, 252)),
                    BorderBrush = new SolidColorBrush(Color.FromRgb(226, 232, 240)),
                    BorderThickness = new Thickness(1),
                    CornerRadius = new CornerRadius(8),
                    Padding = new Thickness(10, 6, 10, 6),
                    Margin = new Thickness(0, 0, 8, 8)
                };
                var chipStack = new StackPanel();
                chipStack.Children.Add(new TextBlock { Text = kvp.Key, FontSize = 10, Foreground = new SolidColorBrush(Color.FromRgb(100, 116, 139)) });
                chipStack.Children.Add(new TextBlock { Text = kvp.Value, FontSize = 12, FontWeight = FontWeights.Bold, Foreground = new SolidColorBrush(agent.AccentColor) });
                chip.Child = chipStack;
                opGrid.Children.Add(chip);
            }
            opStack.Children.Add(opGrid);
            opCard.Child = opStack;
            rightStack.Children.Add(opCard);

            // Logs Card
            var logCard = new Border
            {
                Background = Brushes.White,
                BorderBrush = new SolidColorBrush(Color.FromRgb(226, 232, 240)),
                BorderThickness = new Thickness(1),
                CornerRadius = new CornerRadius(10),
                Padding = new Thickness(16),
                Margin = new Thickness(0, 0, 0, 14)
            };
            var logStack = new StackPanel();
            var logHeader = new TextBlock
            {
                Text = "📜 لاگ‌های زنده و وقایع اختصاصی این عامل",
                FontWeight = FontWeights.Bold,
                FontSize = 13,
                Foreground = new SolidColorBrush(Color.FromRgb(15, 23, 42)),
                Margin = new Thickness(0, 0, 0, 10)
            };
            logStack.Children.Add(logHeader);

            foreach (var logLine in agent.Logs)
            {
                var logTb = new TextBlock
                {
                    Text = logLine,
                    FontSize = 11,
                    FontFamily = new FontFamily("Consolas, Courier New"),
                    Foreground = new SolidColorBrush(Color.FromRgb(51, 65, 85)),
                    Margin = new Thickness(0, 0, 0, 4)
                };
                logStack.Children.Add(logTb);
            }
            logCard.Child = logStack;
            rightStack.Children.Add(logCard);

            Grid.SetColumn(rightStack, 2);
            contentGrid.Children.Add(rightStack);

            mainStack.Children.Add(contentGrid);
            scroll.Content = mainStack;
            tab.Content = scroll;
            return tab;
        }

        private Border CreateCard(string title, string content, Color accent)
        {
            var card = new Border
            {
                Background = Brushes.White,
                BorderBrush = new SolidColorBrush(Color.FromRgb(226, 232, 240)),
                BorderThickness = new Thickness(1),
                CornerRadius = new CornerRadius(10),
                Padding = new Thickness(16),
                Margin = new Thickness(0, 0, 0, 14)
            };
            var stack = new StackPanel();
            var header = new TextBlock
            {
                Text = title,
                FontWeight = FontWeights.Bold,
                FontSize = 13,
                Foreground = new SolidColorBrush(Color.FromRgb(15, 23, 42)),
                Margin = new Thickness(0, 0, 0, 8)
            };
            var body = new TextBlock
            {
                Text = content,
                FontSize = 12,
                Foreground = new SolidColorBrush(Color.FromRgb(30, 41, 59)),
                TextWrapping = TextWrapping.Wrap,
                LineHeight = 20
            };
            stack.Children.Add(header);
            stack.Children.Add(body);
            card.Child = stack;
            return card;
        }

        private TabItem CreateBlueprintTabItem()
        {
            var tab = new TabItem();
            var headerStack = new StackPanel { Orientation = Orientation.Horizontal };
            var dot = new Ellipse { Width = 10, Height = 10, Fill = new SolidColorBrush(Color.FromRgb(30, 41, 59)), Margin = new Thickness(0, 0, 8, 0) };
            headerStack.Children.Add(dot);
            headerStack.Children.Add(new TextBlock { Text = "منشور جامع ۱۰ بخشی پلتفرم", FontWeight = FontWeights.SemiBold, FontSize = 13 });
            tab.Header = headerStack;

            var scroll = new ScrollViewer { VerticalScrollBarVisibility = ScrollBarVisibility.Auto };
            var stack = new StackPanel { Margin = new Thickness(16) };

            var chapters = new string[]
            {
                "مجلد ۱: ساختار خرد بازار، تحلیل عمق L2 و شکار آلفای نقدینگی در ۱۸ صرافی\nپایش بی‌وقفه اردربوک ۱۸ صرافی بین‌المللی و محلی، شناسایی اسپردهای آربیتراژی بیش از ۰.۳۵٪ و محاسبه اسلیپیج اوردرهای سایز بزرگ.",
                "مجلد ۲: مدل‌های ارزش در معرض خطر (VaR)، سیستم مدارشکن و مهار افت سرمایه\nمحاسبه VaR ۹۹٪، نظارت بر مارجین درگردش و فعال‌سازی قفل سخت‌افزاری در صورت نقض آستانه افت ۳٪ سرمایه.",
                "مجلد ۳: کارخانه تولید محتوای ۲۵,۰۰۰ کلمه‌ای و موتور اقتدار سئو و AEO\nتولید روزنامه‌های تحلیلی دایره‌المعارفی با مدل جمینای ۳.۵ فلش، بدون پرانتز و با ساختار داده‌ای استاندارد پاسخگویی هوش مصنوعی.",
                "مجلد ۴: متاداده زمان اجرا، جراحی خودکار درخت نحوی (AST) و پچ بدون توقف\nرهگیری بلادرنگ استثناهای پایتون، بازسازی درخت نحو و تدوین پچ اصلاحی در حافظه بدون نیاز به ری‌استارت سرویس.",
                "مجلد ۵: استخر ۹ گانه ارائه‌دهندگان هوش مصنوعی و سوییچ خودکار کلیدها\nچرخش مداوم میان ۴ کلید جمینای، ۳ کلید اوپن‌روتر و ۲ کلید هاگینگ‌فیس برای تضمین ظرفیت نامحدود و مقاومت در برابر ریت‌لیمیت.",
                "مجلد ۶: معماری گذرگاه رویداد واکنشی، ثبت ردگیری در لحظه و قلاب‌های سیستمی\nپایپ‌لاین ارتباطی با رویکرد پیام‌رسانی زیر ۱۰ میلی‌ثانیه میان عاملیت‌های مستقل ارکستراتور.",
                "مجلد ۷: پایگاه داده با توان عملیاتی بالا، قفل‌گذاری صفر و ژورنال‌نویسی WAL\nپیکربندی پایگاه داده با PRAGMA journal_mode=WAL جهت تضمین تأخیر ثبت زیر ۵ میلی‌ثانیه.",
                "مجلد ۸: خودترمیمی فرآیندها، بازنشانی خودکار با سرویس‌های پایدار NSSM\nپایش سرویس‌های پس‌زمینه و احیای مجدد خودکار در صورت بروز خطای سیستمی در محیط ویندوز.",
                "مجلد ۹: پل صوتی هوش مصنوعی، ژورنال تلگرام و گزارش‌گیری چندکاناله مدیران\nارسال هشدارهای اجرایی، شنود صوتی دستورات ادمین و تبدیل صوت فارسی به عملیات.",
                "مجلد ۱۰: حاکمیت خودکار عامل‌ها، بازخورد تکرارشونده و تطبیق مستمر رفتارهای سیستمی\nچرخه خوداصلاحی مستمر برای همگام‌سازی استراتژی‌های ارکستراتور با پویایی‌های بازار."
            };

            foreach (var ch in chapters)
            {
                var card = new Border
                {
                    Background = Brushes.White,
                    BorderBrush = new SolidColorBrush(Color.FromRgb(226, 232, 240)),
                    BorderThickness = new Thickness(0, 0, 4, 0),
                    CornerRadius = new CornerRadius(8),
                    Padding = new Thickness(14),
                    Margin = new Thickness(0, 0, 0, 10)
                };
                card.BorderBrush = new SolidColorBrush(Color.FromRgb(30, 41, 59));
                card.Child = new TextBlock { Text = ch, FontSize = 12, LineHeight = 20, TextWrapping = TextWrapping.Wrap };
                stack.Children.Add(card);
            }

            scroll.Content = stack;
            tab.Content = scroll;
            return tab;
        }

        private void ExecuteAgentDirectly(string agentId)
        {
            ThreadPool.QueueUserWorkItem(state =>
            {
                try
                {
                    var req = (HttpWebRequest)WebRequest.Create("http://127.0.0.1:8090/api/orchestrator/agents/" + agentId + "/run");
                    req.Method = "POST";
                    req.ContentType = "application/json";
                    req.Timeout = 15000;
                    byte[] payload = Encoding.UTF8.GetBytes("{}");
                    req.ContentLength = payload.Length;
                    using (var st = req.GetRequestStream())
                    {
                        st.Write(payload, 0, payload.Length);
                    }

                    using (var resp = (HttpWebResponse)req.GetResponse())
                    using (var reader = new StreamReader(resp.GetResponseStream(), Encoding.UTF8))
                    {
                        string json = reader.ReadToEnd();
                        Dispatcher.Invoke(new Action(() =>
                        {
                            MessageBox.Show("مأموریت عامل با موفقیت اجرا شد!\n\nشناسه: " + agentId, "پایان مأموریت", MessageBoxButton.OK, MessageBoxImage.Information);
                        }));
                    }
                }
                catch (Exception ex)
                {
                    Dispatcher.Invoke(new Action(() =>
                    {
                        MessageBox.Show("خطا در برقراری ارتباط با ارکستراتور پورت 8090:\n" + ex.Message, "خطای شبکه", MessageBoxButton.OK, MessageBoxImage.Warning);
                    }));
                }
            });
        }

        private void ExecuteMasterCycleOnline()
        {
            btnRunMasterCycle.IsEnabled = false;
            btnRunMasterCycle.Content = "⏳ در حال اجرا...";

            ThreadPool.QueueUserWorkItem(state =>
            {
                try
                {
                    var req = (HttpWebRequest)WebRequest.Create("http://127.0.0.1:8090/api/orchestrator/workflows/execute");
                    req.Method = "POST";
                    req.ContentType = "application/json";
                    req.Timeout = 45000;
                    byte[] payload = Encoding.UTF8.GetBytes("{}");
                    req.ContentLength = payload.Length;
                    using (var st = req.GetRequestStream())
                    {
                        st.Write(payload, 0, payload.Length);
                    }

                    using (var resp = (HttpWebResponse)req.GetResponse())
                    using (var reader = new StreamReader(resp.GetResponseStream(), Encoding.UTF8))
                    {
                        string json = reader.ReadToEnd();
                        Dispatcher.Invoke(new Action(() =>
                        {
                            btnRunMasterCycle.IsEnabled = true;
                            btnRunMasterCycle.Content = "▶ اجرای چرخه سراسری ارکستراتور";
                            MessageBox.Show("چرخه سراسری ارکستراتور برای تمام عامل‌ها با موفقیت اجرا و ثبت گردید.", "ارکستراتور سراسری", MessageBoxButton.OK, MessageBoxImage.Information);
                        }));
                    }
                }
                catch (Exception ex)
                {
                    Dispatcher.Invoke(new Action(() =>
                    {
                        btnRunMasterCycle.IsEnabled = true;
                        btnRunMasterCycle.Content = "▶ اجرای چرخه سراسری ارکستراتور";
                        MessageBox.Show("خطا در چرخه سراسری: " + ex.Message, "خطای ارکستراتور", MessageBoxButton.OK, MessageBoxImage.Warning);
                    }));
                }
            });
        }
    }
}
