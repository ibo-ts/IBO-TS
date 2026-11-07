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
    public class CyberNode
    {
        public string Id { get; set; }
        public string Name { get; set; }
        public string Role { get; set; }
        public double X { get; set; }
        public double Y { get; set; }
        public string Icon { get; set; }
        public Color NodeColor { get; set; }
        public double Radius { get; set; }
        public bool IsCore { get; set; }
        public string Model { get; set; }
        public string Provider { get; set; }
        public string Rationale { get; set; }
        public string Skills { get; set; }
        public string Rules { get; set; }
    }

    public class CyberPacket
    {
        public CyberNode From { get; set; }
        public CyberNode To { get; set; }
        public double Progress { get; set; }
        public double Speed { get; set; }
        public double Size { get; set; }
        public Color PacketColor { get; set; }
        public bool Reverse { get; set; }
        public Ellipse Shape { get; set; }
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
        private TabControl mainTabs;
        private Canvas cityCanvas;
        private DispatcherTimer animTimer;
        private List<CyberNode> nodes = new List<CyberNode>();
        private List<CyberPacket> packets = new List<CyberPacket>();
        private double simSpeed = 1.0;
        private long totalPackets = 148290;
        private Random rnd = new Random();

        // HUD Controls
        private Border hudCard;
        private TextBlock hudIcon;
        private TextBlock hudTitle;
        private TextBlock hudRole;
        private TextBlock hudModel;
        private TextBlock hudTraffic;
        private TextBlock hudLatency;
        private CyberNode selectedNode;

        // Header Metrics
        private TextBlock txtPacketCounter;
        private TextBlock txtAiStatus;

        // Agent Tab Controls
        private StackPanel agentListPanel;
        private TextBlock inspName;
        private TextBlock inspModel;
        private TextBlock inspRationale;
        private TextBlock inspSkills;
        private TextBlock inspRules;
        private TextBox inspOutput;
        private CyberNode currentSelectedAgent;

        // Terminal Tab Controls
        private TextBox txtCmdInput;
        private TextBox txtTermOutput;

        // Logs Tab Controls
        private StackPanel logsPanel;

        public MainWindow()
        {
            Title = "IBO-TS Mega Orchestrator — Enterprise Cyber Control & AI Trainer (Native 4K WPF)";
            Width = 1320;
            Height = 880;
            MinWidth = 1100;
            MinHeight = 750;
            WindowStartupLocation = WindowStartupLocation.CenterScreen;
            Background = new SolidColorBrush(Color.FromRgb(4, 7, 17)); // #040711 Cyber obsidian

            InitCyberNodes();
            BuildUi();
            InitCanvasPackets();
            StartAnimationLoop();
            LoadStateFromBackendAsync();
        }

        private void InitCyberNodes()
        {
            nodes.Add(new CyberNode {
                Id = "core", Name = "قلب ارکستراتور (Core)",
                Role = "هسته خودمختار فرماندهی کل پلتفرم، مانیتورینگ ۲۴ ساعته و توزیع هوشمند تسک‌ها",
                X = 0.50, Y = 0.48, Icon = "⚡", NodeColor = Color.FromRgb(99, 102, 241), Radius = 36, IsCore = true,
                Model = "Nemotron / Gemini Hybrid", Provider = "Multi-Model Pool",
                Rationale = "استدلال ترکیبی هسته با چرخش خودکار میان درگاه‌های سه‌گانه",
                Skills = "master_dispatcher,self_healing,cognitive_journal", Rules = "zero_rr_interference,immutable_scanner"
            });

            nodes.Add(new CyberNode {
                Id = "agent_seo_aeo_titan", Name = "تایتان سئو و AEO",
                Role = "تولید روزنامه‌های مالی ۲۵,۰۰۰ کلمه‌ای و تسخیر پاسخ‌های موتورهای جستجوی هوش مصنوعی",
                X = 0.22, Y = 0.20, Icon = "🚀", NodeColor = Color.FromRgb(6, 182, 212), Radius = 24,
                Model = "gemini-3.5-flash", Provider = "Google AI Studio",
                Rationale = "کانتکست عظیم متنی و ادبیات دایره‌المعارفی فارسی بدون پرانتز",
                Skills = "aeo_intent,geo_semantic_graphs,google_trends_scraper", Rules = "zero_parentheses,bold_metrics"
            });

            nodes.Add(new CyberNode {
                Id = "agent_debugger_surgeon", Name = "جراح کد و AST",
                Role = "جراحی خودکار کدهای پروداکشن، استخراج Stack Trace و پچ فوری بدون داون‌تایم",
                X = 0.50, Y = 0.16, Icon = "⚡", NodeColor = Color.FromRgb(16, 185, 129), Radius = 24,
                Model = "cohere/north-mini-code:free", Provider = "OpenRouter",
                Rationale = "تخصص ویژه در تحلیل خطاهای زمان اجرا، AST و تولید پچ کدهای برنامه‌نویسی",
                Skills = "stacktrace_ast,hotpatching,zero_downtime_recovery", Rules = "verify_syntax,atomic_rollback"
            });

            nodes.Add(new CyberNode {
                Id = "agent_idea_strategist", Name = "اتاق فکر رشد و نقد",
                Role = "ایده‌پردازی نوآورانه رشد ارگانیک، نقد دیالکتیک برنامه‌ها و تبادل صوتی با تلگرام ادمین",
                X = 0.78, Y = 0.20, Icon = "💡", NodeColor = Color.FromRgb(139, 92, 246), Radius = 24,
                Model = "nvidia/nemotron-3.5-lightning:free", Provider = "OpenRouter",
                Rationale = "زنجیره تفکر عمیق برای به چالش کشیدن برنامه‌ها و تحلیل دستورات صوتی ادمین",
                Skills = "adversarial_critique,persian_voice_briefs,organic_growth", Rules = "dialectical_defense,proactive_alert"
            });

            nodes.Add(new CyberNode {
                Id = "agent_ui_lead", Name = "معمار هولوگرافیک UI/UX",
                Role = "طراحی فوق تخصصی گلس‌مورفیسم 4K، کنتراست بصری WCAG و انیمیشن‌های روان",
                X = 0.86, Y = 0.48, Icon = "💎", NodeColor = Color.FromRgb(56, 189, 248), Radius = 24,
                Model = "nvidia/nemotron-3.5-super-vl:free", Provider = "OpenRouter",
                Rationale = "تحلیل ویژوال، استانداردهای کنتراست رنگی و ظرافت‌های شیشه‌ای گلس‌مورفیسم",
                Skills = "glassmorphism,css_tokens,wcag_contrast,touch_target_optimization", Rules = "sub_20ms_render,pure_vector"
            });

            nodes.Add(new CyberNode {
                Id = "agent_db_sentinel", Name = "نگهبان دیتابیس (WAL)",
                Role = "بهینه‌سازی کانکشن‌پولینگ SQLite/Postgres، بررسی سلامت WAL و تثبیت سرعت زیر ۵ میلی‌ثانیه",
                X = 0.78, Y = 0.78, Icon = "🛡️", NodeColor = Color.FromRgb(20, 184, 166), Radius = 24,
                Model = "gemini-3.5-flash-lite", Provider = "Google AI Studio",
                Rationale = "پاسخگویی فوق‌العاده سریع با حداقل تاخیر برای نظارت بر لاگ‌ها و کانکشن‌پولینگ",
                Skills = "wal_checkpoint,indexing_auditor,integrity_check", Rules = "max_query_time_5ms,auto_vacuum"
            });

            nodes.Add(new CyberNode {
                Id = "agent_email_deliverability", Name = "رله ایمیل و اینباکس",
                Role = "طراحی ایمیل‌های رسمی، امضای رمزنگاری RSA-2048 DKIM و تضمین رسیدن ۱۰۰٪ به اینباکس",
                X = 0.50, Y = 0.84, Icon = "✉️", NodeColor = Color.FromRgb(99, 102, 241), Radius = 24,
                Model = "gemini-3.5-flash-lite", Provider = "Google AI Studio",
                Rationale = "تولید متون رسمی، اعتبارسنجی قالب‌های HTML و امتیاز صفر اسپم",
                Skills = "dkim_rsa2048,brevo_api_relay,spam_score_zero", Rules = "zero_spam_words,dmarc_aligned"
            });

            nodes.Add(new CyberNode {
                Id = "agent_qa_gatekeeper", Name = "قلعه کنترل کیفیت (QA)",
                Role = "تست‌های اتوماتیک رگرسیون، اعتبارسنجی ۱۰۰٪ قراردادهای API و ممانعت از نقص",
                X = 0.22, Y = 0.78, Icon = "🎯", NodeColor = Color.FromRgb(245, 158, 11), Radius = 24,
                Model = "gemini-3.5-flash-lite", Provider = "Google AI Studio",
                Rationale = "بررسی انطباق قراردادهای API و اجرای سناریوهای تست خودکار بدون خطا",
                Skills = "pytest_harness,contract_testing,zero_defect", Rules = "pass_rate_100pct,no_mock_in_prod"
            });

            nodes.Add(new CyberNode {
                Id = "agent_vps_sentinel", Name = "نگهبان زیرساخت VPS",
                Role = "پایش لحظه‌ای مصرف CPU، رم، سلامت سرویس‌های ویندوز NSSM و بازیابی خودکار",
                X = 0.14, Y = 0.48, Icon = "🖥️", NodeColor = Color.FromRgb(59, 130, 246), Radius = 24,
                Model = "gemini-3.5-flash-lite", Provider = "Google AI Studio",
                Rationale = "پایش منابع سخت‌افزاری و اجرای سیاست‌های بازنشانی امن سرویس‌ها",
                Skills = "nssm_supervisor,cloudflared_ping,disk_space_guard", Rules = "cpu_max_85pct,auto_restart_service"
            });

            nodes.Add(new CyberNode {
                Id = "agent_market_alpha", Name = "هاب ۱۸ صرافی و آلفا",
                Role = "رصد زنده عمق بازار L2، اسلیپیج و آلفای فاندینگ ریت ۱۸ صرافی با قفل استراتژی اسکنر",
                X = 0.34, Y = 0.36, Icon = "🌐", NodeColor = Color.FromRgb(132, 204, 22), Radius = 22,
                Model = "liquid/lfm-3-1.7b:free", Provider = "OpenRouter",
                Rationale = "محاسبات سریع ریاضی اسپرد و فرصت‌های آربیتراژ بدون دست‌کاری در استراتژی اسکنر",
                Skills = "orderbook_l2_depth,funding_rate_matrix,cross_exchange_spread", Rules = "immutable_scanner,read_only_market"
            });

            nodes.Add(new CyberNode {
                Id = "agent_risk_governor", Name = "سپر مهار ریسک (VaR)",
                Role = "مهار سقف افت سرمایه (Drawdown)، محاسبه ارزش در معرض خطر و مدارشکن اضطراری",
                X = 0.66, Y = 0.62, Icon = "🔒", NodeColor = Color.FromRgb(239, 68, 68), Radius = 22,
                Model = "gemini-3.5-flash", Provider = "Google AI Studio",
                Rationale = "ارزیابی چندلایه سناریوهای ریسک شدید و فعال‌سازی فوری مدارشکن در افت سرمایه",
                Skills = "var_calculation,margin_buffer_audit,circuit_breaker", Rules = "max_drawdown_3pct,kill_switch_active"
            });
        }

        private void BuildUi()
        {
            var rootGrid = new Grid();
            rootGrid.RowDefinitions.Add(new RowDefinition { Height = new GridLength(85) }); // Header
            rootGrid.RowDefinitions.Add(new RowDefinition { Height = new GridLength(1, GridUnitType.Star) }); // Tabs

            // Header Section
            var headerBorder = new Border {
                Background = new SolidColorBrush(Color.FromRgb(11, 17, 32)),
                BorderBrush = new SolidColorBrush(Color.FromArgb(70, 99, 102, 241)),
                BorderThickness = new Thickness(0, 0, 0, 1.5),
                Padding = new Thickness(25, 12, 25, 12)
            };

            var headerDock = new DockPanel { LastChildFill = false };

            var titlePanel = new StackPanel { Orientation = Orientation.Vertical };
            var lblBrand = new TextBlock {
                Text = "⚡ IBO-TS MEGA ORCHESTRATOR — NATIVE 4K CYBERNETIC COMMAND",
                FontSize = 16, FontWeight = FontWeights.Bold,
                Foreground = new SolidColorBrush(Color.FromRgb(99, 102, 241))
            };
            var lblSubtitle = new TextBlock {
                Text = "مرکز فرماندهی بومی ویندوز، شبیه‌ساز شهر سایبری و شبکه ۱۰ سوپر-ایجنت تخصصی با استخر هوش مصنوعی",
                FontSize = 11,
                Foreground = new SolidColorBrush(Color.FromRgb(148, 163, 184)),
                Margin = new Thickness(0, 3, 0, 0)
            };
            titlePanel.Children.Add(lblBrand);
            titlePanel.Children.Add(lblSubtitle);
            DockPanel.SetDock(titlePanel, Dock.Left);
            headerDock.Children.Add(titlePanel);

            // Right Status Metrics
            var statusPanel = new StackPanel { Orientation = Orientation.Horizontal, VerticalAlignment = VerticalAlignment.Center };

            txtAiStatus = new TextBlock {
                Text = "● ۹ کلید فعال هوش مصنوعی (Google AI + OpenRouter + HF) | چرخش خودکار",
                FontSize = 11, FontWeight = FontWeights.Bold,
                Foreground = new SolidColorBrush(Color.FromRgb(16, 185, 129)),
                Margin = new Thickness(0, 0, 20, 0)
            };

            txtPacketCounter = new TextBlock {
                Text = "بسته‌های داده: 148,290",
                FontSize = 11, FontFamily = new FontFamily("JetBrains Mono, Consolas"),
                Foreground = new SolidColorBrush(Color.FromRgb(6, 182, 212)),
                Margin = new Thickness(0, 0, 20, 0)
            };

            var btnRefreshAll = CreateStyledButton("به‌روزرسانی کلی", Color.FromRgb(99, 102, 241), (s, e) => LoadStateFromBackendAsync());
            btnRefreshAll.Padding = new Thickness(12, 6, 12, 6);

            statusPanel.Children.Add(txtAiStatus);
            statusPanel.Children.Add(txtPacketCounter);
            statusPanel.Children.Add(btnRefreshAll);
            DockPanel.SetDock(statusPanel, Dock.Right);
            headerDock.Children.Add(statusPanel);

            headerBorder.Child = headerDock;
            Grid.SetRow(headerBorder, 0);
            rootGrid.Children.Add(headerBorder);

            // Main Tab Control
            mainTabs = new TabControl {
                Background = new SolidColorBrush(Color.FromRgb(4, 7, 17)),
                BorderThickness = new Thickness(0),
                Margin = new Thickness(15)
            };

            mainTabs.Items.Add(BuildCyberCityTab());
            mainTabs.Items.Add(BuildAgentsTab());
            mainTabs.Items.Add(BuildTerminalTab());
            mainTabs.Items.Add(BuildLogsTab());
            mainTabs.Items.Add(BuildManifestoTab());

            Grid.SetRow(mainTabs, 1);
            rootGrid.Children.Add(mainTabs);

            Content = rootGrid;
        }

        // ==========================================
        // TAB 1: CYBER CITY NEURAL CANVAS
        // ==========================================
        private TabItem BuildCyberCityTab()
        {
            var tab = new TabItem { Header = "🏙️ نقشه زنده شهر سایبری و ترافیک داده" };
            var tabGrid = new Grid();

            // Controls Bar on Top
            tabGrid.RowDefinitions.Add(new RowDefinition { Height = new GridLength(50) });
            tabGrid.RowDefinitions.Add(new RowDefinition { Height = new GridLength(1, GridUnitType.Star) });

            var toolBar = new Border {
                Background = new SolidColorBrush(Color.FromRgb(11, 17, 32)),
                BorderBrush = new SolidColorBrush(Color.FromArgb(50, 255, 255, 255)),
                BorderThickness = new Thickness(1),
                CornerRadius = new CornerRadius(14),
                Margin = new Thickness(0, 0, 0, 10),
                Padding = new Thickness(15, 6, 15, 6)
            };

            var barDock = new DockPanel();

            var lblMapTitle = new TextBlock {
                Text = "⚡ شاهراه‌های عبور و مرور بسته‌های داده، استنتاج هوش مصنوعی و عمق ۱۸ صرافی (60 FPS DirectX Native)",
                Foreground = new SolidColorBrush(Color.FromRgb(226, 232, 240)),
                FontSize = 11, FontWeight = FontWeights.Bold,
                VerticalAlignment = VerticalAlignment.Center
            };
            DockPanel.SetDock(lblMapTitle, Dock.Left);
            barDock.Children.Add(lblMapTitle);

            var spBtns = new StackPanel { Orientation = Orientation.Horizontal, VerticalAlignment = VerticalAlignment.Center };
            var btn1x = CreateStyledButton("۱x عادی", Color.FromRgb(30, 41, 59), (s, e) => simSpeed = 1.0);
            var btn2x = CreateStyledButton("۲x توربو", Color.FromRgb(99, 102, 241), (s, e) => simSpeed = 2.0);
            var btn4x = CreateStyledButton("۴x طوفان داده", Color.FromRgb(16, 185, 129), (s, e) => simSpeed = 4.0);
            var btnPulse = CreateStyledButton("شلیک موج داده", Color.FromRgb(245, 158, 11), (s, e) => BurstPulse());

            spBtns.Children.Add(btn1x);
            spBtns.Children.Add(btn2x);
            spBtns.Children.Add(btn4x);
            spBtns.Children.Add(btnPulse);
            DockPanel.SetDock(spBtns, Dock.Right);
            barDock.Children.Add(spBtns);

            toolBar.Child = barDock;
            Grid.SetRow(toolBar, 0);
            tabGrid.Children.Add(toolBar);

            // Canvas Container & HUD Card
            var canvasContainer = new Grid();
            canvasContainer.Background = new SolidColorBrush(Color.FromRgb(3, 6, 17));
            canvasContainer.ClipToBounds = true;

            cityCanvas = new Canvas { ClipToBounds = true };
            cityCanvas.SizeChanged += (s, e) => RedrawCityNetwork();
            canvasContainer.Children.Add(cityCanvas);

            // Floating Holographic HUD Card
            hudCard = new Border {
                Width = 340,
                Background = new SolidColorBrush(Color.FromArgb(235, 11, 17, 32)),
                BorderBrush = new SolidColorBrush(Color.FromRgb(6, 182, 212)),
                BorderThickness = new Thickness(1.5),
                CornerRadius = new CornerRadius(18),
                Padding = new Thickness(16),
                HorizontalAlignment = HorizontalAlignment.Right,
                VerticalAlignment = VerticalAlignment.Bottom,
                Margin = new Thickness(0, 0, 20, 20),
                Visibility = Visibility.Collapsed
            };
            hudCard.Effect = new DropShadowEffect { Color = Color.FromRgb(6, 182, 212), BlurRadius = 25, Opacity = 0.4 };

            var hudSp = new StackPanel();

            var hudTopDock = new DockPanel();
            hudIcon = new TextBlock { Text = "🏛️", FontSize = 22, VerticalAlignment = VerticalAlignment.Center };
            hudTitle = new TextBlock {
                Text = "نام ساختمان", FontSize = 13, FontWeight = FontWeights.Bold,
                Foreground = Brushes.White, VerticalAlignment = VerticalAlignment.Center, Margin = new Thickness(8, 0, 0, 0)
            };
            var hudClose = new Button {
                Content = "✕", Width = 26, Height = 26, Background = Brushes.Transparent,
                Foreground = Brushes.Gray, BorderThickness = new Thickness(0), Cursor = Cursors.Hand
            };
            hudClose.Click += (s, e) => hudCard.Visibility = Visibility.Collapsed;

            DockPanel.SetDock(hudTopDock, Dock.Top);
            var titleSp = new StackPanel { Orientation = Orientation.Horizontal };
            titleSp.Children.Add(hudIcon);
            titleSp.Children.Add(hudTitle);
            hudTopDock.Children.Add(hudClose);
            DockPanel.SetDock(hudClose, Dock.Right);
            hudTopDock.Children.Add(titleSp);
            hudSp.Children.Add(hudTopDock);

            hudRole = new TextBlock {
                Text = "شرح ماموریت ایجنت در شبکه شهر سایبری",
                FontSize = 10, Foreground = new SolidColorBrush(Color.FromRgb(148, 163, 184)),
                TextWrapping = TextWrapping.Wrap, Margin = new Thickness(0, 6, 0, 10), LineHeight = 16
            };
            hudSp.Children.Add(hudRole);

            var statBox = new Border {
                Background = new SolidColorBrush(Color.FromRgb(15, 23, 42)),
                CornerRadius = new CornerRadius(10), Padding = new Thickness(10), Margin = new Thickness(0, 0, 0, 10)
            };
            var statGrid = new Grid();
            statGrid.RowDefinitions.Add(new RowDefinition());
            statGrid.RowDefinitions.Add(new RowDefinition());
            statGrid.RowDefinitions.Add(new RowDefinition());

            hudModel = new TextBlock { Text = "مدل: gemini-3.5-flash", FontSize = 10, Foreground = new SolidColorBrush(Color.FromRgb(16, 185, 129)), FontFamily = new FontFamily("JetBrains Mono, Consolas") };
            hudTraffic = new TextBlock { Text = "ترافیک داده: 1,840 pkts/s", FontSize = 10, Foreground = new SolidColorBrush(Color.FromRgb(6, 182, 212)), Margin = new Thickness(0, 3, 0, 3) };
            hudLatency = new TextBlock { Text = "تاخیر پاسخ‌دهی: 2.1 ms", FontSize = 10, Foreground = new SolidColorBrush(Color.FromRgb(165, 180, 252)) };

            Grid.SetRow(hudModel, 0); statGrid.Children.Add(hudModel);
            Grid.SetRow(hudTraffic, 1); statGrid.Children.Add(hudTraffic);
            Grid.SetRow(hudLatency, 2); statGrid.Children.Add(hudLatency);
            statBox.Child = statGrid;
            hudSp.Children.Add(statBox);

            var btnHudDispatch = CreateStyledButton("⚡ استنتاج زنده با مدل هوش مصنوعی", Color.FromRgb(99, 102, 241), (s, e) => {
                if (selectedNode != null)
                {
                    mainTabs.SelectedIndex = 1; // Switch to Agents tab
                    SelectAgent(selectedNode);
                    TriggerLiveAiForAgent(selectedNode);
                }
            });
            hudSp.Children.Add(btnHudDispatch);

            hudCard.Child = hudSp;
            canvasContainer.Children.Add(hudCard);

            Grid.SetRow(canvasContainer, 1);
            tabGrid.Children.Add(canvasContainer);

            tab.Content = tabGrid;
            return tab;
        }

        private void InitCanvasPackets()
        {
            packets.Clear();
            var core = nodes.Find(n => n.IsCore);
            if (core == null) return;

            foreach (var node in nodes)
            {
                if (node.IsCore) continue;
                for (int i = 0; i < 4; i++)
                {
                    var p = new CyberPacket {
                        From = core,
                        To = node,
                        Progress = rnd.NextDouble(),
                        Speed = 0.003 + rnd.NextDouble() * 0.005,
                        Size = 4 + rnd.NextDouble() * 3,
                        PacketColor = node.NodeColor,
                        Reverse = (rnd.Next(2) == 0)
                    };
                    packets.Add(p);
                }
            }
        }

        private void RedrawCityNetwork()
        {
            if (cityCanvas.ActualWidth <= 0 || cityCanvas.ActualHeight <= 0) return;
            cityCanvas.Children.Clear();

            double w = cityCanvas.ActualWidth;
            double h = cityCanvas.ActualHeight;

            // Draw Background Grid
            for (double x = 0; x < w; x += 45)
            {
                var l = new Line { X1 = x, Y1 = 0, X2 = x, Y2 = h, Stroke = new SolidColorBrush(Color.FromArgb(12, 99, 102, 241)), StrokeThickness = 1 };
                cityCanvas.Children.Add(l);
            }
            for (double y = 0; y < h; y += 45)
            {
                var l = new Line { X1 = 0, Y1 = y, X2 = w, Y2 = y, Stroke = new SolidColorBrush(Color.FromArgb(12, 99, 102, 241)), StrokeThickness = 1 };
                cityCanvas.Children.Add(l);
            }

            var core = nodes.Find(n => n.IsCore);

            // Draw Arteries (Highways)
            foreach (var node in nodes)
            {
                if (node.IsCore) continue;
                var highway = new Line {
                    X1 = core.X * w, Y1 = core.Y * h,
                    X2 = node.X * w, Y2 = node.Y * h,
                    Stroke = new SolidColorBrush(Color.FromArgb(45, 99, 102, 241)),
                    StrokeThickness = 1.6
                };
                cityCanvas.Children.Add(highway);
            }

            // Draw Packets (Photons)
            foreach (var p in packets)
            {
                var f = p.Reverse ? p.To : p.From;
                var t = p.Reverse ? p.From : p.To;

                double curX = (f.X * w) + ((t.X * w) - (f.X * w)) * p.Progress;
                double curY = (f.Y * h) + ((t.Y * h) - (f.Y * h)) * p.Progress;

                var ell = new Ellipse {
                    Width = p.Size, Height = p.Size,
                    Fill = Brushes.White,
                    Effect = new DropShadowEffect { Color = p.PacketColor, BlurRadius = 10, ShadowDepth = 0 }
                };
                Canvas.SetLeft(ell, curX - (p.Size / 2));
                Canvas.SetTop(ell, curY - (p.Size / 2));
                cityCanvas.Children.Add(ell);
                p.Shape = ell;
            }

            // Draw Nodes
            foreach (var node in nodes)
            {
                double nx = node.X * w;
                double ny = node.Y * h;

                // Pulsing outer ring
                var ring = new Ellipse {
                    Width = node.Radius * 2 + 10, Height = node.Radius * 2 + 10,
                    Stroke = new SolidColorBrush(node.NodeColor), StrokeThickness = 1.2,
                    Opacity = 0.5
                };
                Canvas.SetLeft(ring, nx - (node.Radius + 5));
                Canvas.SetTop(ring, ny - (node.Radius + 5));
                cityCanvas.Children.Add(ring);

                // Node Body
                var circle = new Ellipse {
                    Width = node.Radius * 2, Height = node.Radius * 2,
                    Fill = new SolidColorBrush(Color.FromArgb(220, 15, 23, 42)),
                    Stroke = new SolidColorBrush(node.NodeColor), StrokeThickness = 2,
                    Cursor = Cursors.Hand
                };
                circle.Effect = new DropShadowEffect { Color = node.NodeColor, BlurRadius = node.IsCore ? 25 : 12, ShadowDepth = 0 };

                var captured = node;
                circle.MouseLeftButtonUp += (s, e) => {
                    selectedNode = captured;
                    ShowHudForNode(captured);
                };

                Canvas.SetLeft(circle, nx - node.Radius);
                Canvas.SetTop(circle, ny - node.Radius);
                cityCanvas.Children.Add(circle);

                // Icon Text
                var txtIcon = new TextBlock {
                    Text = node.Icon, FontSize = node.Radius * 0.8,
                    HorizontalAlignment = HorizontalAlignment.Center, VerticalAlignment = VerticalAlignment.Center,
                    IsHitTestVisible = false
                };
                Canvas.SetLeft(txtIcon, nx - (node.Radius * 0.45));
                Canvas.SetTop(txtIcon, ny - (node.Radius * 0.5));
                cityCanvas.Children.Add(txtIcon);

                // Label Text
                var txtLabel = new TextBlock {
                    Text = node.Name, FontSize = node.IsCore ? 11 : 9.5, FontWeight = FontWeights.Bold,
                    Foreground = new SolidColorBrush(Color.FromRgb(226, 232, 240)),
                    IsHitTestVisible = false
                };
                Canvas.SetLeft(txtLabel, nx - (node.Radius * 1.5));
                Canvas.SetTop(txtLabel, ny + node.Radius + 6);
                cityCanvas.Children.Add(txtLabel);
            }
        }

        private void StartAnimationLoop()
        {
            animTimer = new DispatcherTimer { Interval = TimeSpan.FromMilliseconds(16) }; // 60 FPS
            animTimer.Tick += (s, e) => {
                if (cityCanvas.ActualWidth <= 0 || cityCanvas.ActualHeight <= 0) return;
                double w = cityCanvas.ActualWidth;
                double h = cityCanvas.ActualHeight;

                foreach (var p in packets)
                {
                    p.Progress += p.Speed * simSpeed;
                    if (p.Progress >= 1.0) p.Progress = 0.0;

                    if (p.Shape != null)
                    {
                        var f = p.Reverse ? p.To : p.From;
                        var t = p.Reverse ? p.From : p.To;
                        double curX = (f.X * w) + ((t.X * w) - (f.X * w)) * p.Progress;
                        double curY = (f.Y * h) + ((t.Y * h) - (f.Y * h)) * p.Progress;
                        Canvas.SetLeft(p.Shape, curX - (p.Size / 2));
                        Canvas.SetTop(p.Shape, curY - (p.Size / 2));
                    }
                }

                totalPackets += (long)(simSpeed * 2);
                txtPacketCounter.Text = string.Format("بسته‌های داده: {0:N0}", totalPackets);
            };
            animTimer.Start();
        }

        private void BurstPulse()
        {
            foreach (var p in packets) p.Speed *= 3;
            var t = new DispatcherTimer { Interval = TimeSpan.FromSeconds(1.5) };
            t.Tick += (s, e) => {
                foreach (var p in packets) p.Speed /= 3;
                t.Stop();
            };
            t.Start();
        }

        private void ShowHudForNode(CyberNode node)
        {
            hudIcon.Text = node.Icon;
            hudTitle.Text = node.Name;
            hudRole.Text = node.Role;
            hudModel.Text = string.Format("مدل: {0} ({1})", node.Model, node.Provider);
            hudTraffic.Text = string.Format("ترافیک داده: {0} pkts/s", rnd.Next(1200, 2200));
            hudLatency.Text = string.Format("تاخیر پاسخ‌دهی: {0:F1} ms", 1.5 + rnd.NextDouble() * 1.5);
            hudCard.Visibility = Visibility.Visible;
        }

        // ==========================================
        // TAB 2: AGENTS MATRIX & AI INSPECTOR
        // ==========================================
        private TabItem BuildAgentsTab()
        {
            var tab = new TabItem { Header = "🤖 شبکه ۱۰ سوپر-ایجنت تخصصی" };
            var grid = new Grid();
            grid.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1.3, GridUnitType.Star) }); // Left List
            grid.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1.0, GridUnitType.Star) }); // Right Inspector

            // Left List ScrollViewer
            var scroll = new ScrollViewer { VerticalScrollBarVisibility = ScrollBarVisibility.Auto, Margin = new Thickness(0, 0, 10, 0) };
            agentListPanel = new StackPanel();

            foreach (var node in nodes)
            {
                if (node.IsCore) continue;
                agentListPanel.Children.Add(CreateAgentCard(node));
            }
            scroll.Content = agentListPanel;
            Grid.SetColumn(scroll, 0);
            grid.Children.Add(scroll);

            // Right Inspector Panel
            var inspBorder = new Border {
                Background = new SolidColorBrush(Color.FromRgb(15, 23, 42)),
                BorderBrush = new SolidColorBrush(Color.FromArgb(70, 99, 102, 241)),
                BorderThickness = new Thickness(1.5),
                CornerRadius = new CornerRadius(18),
                Padding = new Thickness(20)
            };
            var inspSp = new StackPanel();

            inspSp.Children.Add(new TextBlock {
                Text = "⚡ مشخصات، مدل اختصاصی هوش مصنوعی و استنتاج زنده",
                FontSize = 13, FontWeight = FontWeights.Bold, Foreground = new SolidColorBrush(Color.FromRgb(99, 102, 241)),
                Margin = new Thickness(0, 0, 0, 15)
            });

            inspName = new TextBlock { Text = "—", FontSize = 14, FontWeight = FontWeights.Bold, Foreground = Brushes.White, Margin = new Thickness(0, 0, 0, 8) };
            inspSp.Children.Add(inspName);

            inspModel = new TextBlock { Text = "مدل تخصیص‌یافته: —", FontSize = 11, Foreground = new SolidColorBrush(Color.FromRgb(16, 185, 129)), FontFamily = new FontFamily("JetBrains Mono, Consolas"), Margin = new Thickness(0, 0, 0, 8) };
            inspSp.Children.Add(inspModel);

            inspRationale = new TextBlock { Text = "دلیل تخصیص مدل: —", FontSize = 10, Foreground = new SolidColorBrush(Color.FromRgb(203, 213, 225)), TextWrapping = TextWrapping.Wrap, Margin = new Thickness(0, 0, 0, 12), LineHeight = 17 };
            inspSp.Children.Add(inspRationale);

            inspSkills = new TextBlock { Text = "مهارت‌ها: —", FontSize = 10, Foreground = new SolidColorBrush(Color.FromRgb(56, 189, 248)), TextWrapping = TextWrapping.Wrap, Margin = new Thickness(0, 0, 0, 8) };
            inspSp.Children.Add(inspSkills);

            inspRules = new TextBlock { Text = "قوانین و محافظت: —", FontSize = 10, Foreground = new SolidColorBrush(Color.FromRgb(245, 158, 11)), TextWrapping = TextWrapping.Wrap, Margin = new Thickness(0, 0, 0, 15) };
            inspSp.Children.Add(inspRules);

            var btnLiveDispatch = CreateStyledButton("⚡ استنتاج زنده با مدل هوش مصنوعی (Live AI)", Color.FromRgb(139, 92, 246), (s, e) => {
                if (currentSelectedAgent != null) TriggerLiveAiForAgent(currentSelectedAgent);
            });
            btnLiveDispatch.Padding = new Thickness(14, 8, 14, 8);
            inspSp.Children.Add(btnLiveDispatch);

            inspOutput = new TextBox {
                Background = new SolidColorBrush(Color.FromRgb(6, 11, 24)),
                Foreground = new SolidColorBrush(Color.FromRgb(226, 232, 240)),
                FontFamily = new FontFamily("JetBrains Mono, Vazirmatn, Consolas"),
                FontSize = 10, TextWrapping = TextWrapping.Wrap,
                IsReadOnly = true, Height = 220, Margin = new Thickness(0, 12, 0, 0),
                Padding = new Thickness(10), BorderBrush = new SolidColorBrush(Color.FromArgb(60, 99, 102, 241)),
                VerticalScrollBarVisibility = ScrollBarVisibility.Auto
            };
            inspSp.Children.Add(inspOutput);

            inspBorder.Child = inspSp;
            Grid.SetColumn(inspBorder, 1);
            grid.Children.Add(inspBorder);

            tab.Content = grid;
            return tab;
        }

        private Border CreateAgentCard(CyberNode agent)
        {
            var b = new Border {
                Background = new SolidColorBrush(Color.FromRgb(15, 23, 42)),
                BorderBrush = new SolidColorBrush(Color.FromArgb(50, 255, 255, 255)),
                BorderThickness = new Thickness(1),
                CornerRadius = new CornerRadius(14),
                Padding = new Thickness(14),
                Margin = new Thickness(0, 0, 0, 10),
                Cursor = Cursors.Hand
            };

            var sp = new StackPanel();

            var topDock = new DockPanel();
            var title = new TextBlock {
                Text = string.Format("{0} {1}", agent.Icon, agent.Name),
                FontSize = 12, FontWeight = FontWeights.Bold, Foreground = Brushes.White
            };
            var badge = new Border {
                Background = new SolidColorBrush(Color.FromArgb(40, 16, 185, 129)),
                BorderBrush = new SolidColorBrush(Color.FromRgb(16, 185, 129)),
                BorderThickness = new Thickness(1), CornerRadius = new CornerRadius(8),
                Padding = new Thickness(6, 2, 6, 2)
            };
            badge.Child = new TextBlock { Text = "RUNNING 24/7", FontSize = 9, FontWeight = FontWeights.Bold, Foreground = new SolidColorBrush(Color.FromRgb(16, 185, 129)) };

            DockPanel.SetDock(badge, Dock.Right);
            topDock.Children.Add(badge);
            topDock.Children.Add(title);
            sp.Children.Add(topDock);

            var modelTag = new TextBlock {
                Text = string.Format("مدل: {0} ({1})", agent.Model, agent.Provider),
                FontSize = 10, Foreground = new SolidColorBrush(Color.FromRgb(165, 180, 252)),
                Margin = new Thickness(0, 5, 0, 5)
            };
            sp.Children.Add(modelTag);

            var role = new TextBlock {
                Text = agent.Role, FontSize = 9.5, Foreground = new SolidColorBrush(Color.FromRgb(148, 163, 184)),
                TextWrapping = TextWrapping.Wrap, LineHeight = 15
            };
            sp.Children.Add(role);

            b.Child = sp;

            var captured = agent;
            b.MouseLeftButtonUp += (s, e) => SelectAgent(captured);
            return b;
        }

        private void SelectAgent(CyberNode agent)
        {
            currentSelectedAgent = agent;
            inspName.Text = string.Format("{0} {1}", agent.Icon, agent.Name);
            inspModel.Text = string.Format("مدل تخصیص‌یافته: {0} ({1})", agent.Model, agent.Provider);
            inspRationale.Text = string.Format("منطق تخصیص: {0}", agent.Rationale);
            inspSkills.Text = string.Format("مهارت‌ها: {0}", (agent.Skills ?? "").Replace(",", " • "));
            inspRules.Text = string.Format("محافظت ریسک: {0}", (agent.Rules ?? "").Replace(",", " 🔒 "));
        }

        private void TriggerLiveAiForAgent(CyberNode agent)
        {
            inspOutput.Text = string.Format("🚀 در حال فراخوانی مدل [{0}] برای {1}...\nلطفاً شکیبا باشید...", agent.Model, agent.Name);

            ThreadPool.QueueUserWorkItem(state => {
                try
                {
                    var req = (HttpWebRequest)WebRequest.Create("http://127.0.0.1:8090/api/orchestrator/run-agent-task");
                    req.Method = "POST";
                    req.ContentType = "application/json";
                    req.Timeout = 25000;

                    var jsonPayload = string.Format("{{\"agent_id\":\"{0}\",\"task_prompt\":\"وضعیت و ماموریت حوزه تخصصی خود را در یک گزارش مستند بدون پرانتز بیان کن.\"}}", agent.Id);
                    var bytes = Encoding.UTF8.GetBytes(jsonPayload);
                    req.ContentLength = bytes.Length;

                    using (var os = req.GetRequestStream())
                    {
                        os.Write(bytes, 0, bytes.Length);
                    }

                    using (var resp = (HttpWebResponse)req.GetResponse())
                    using (var sr = new StreamReader(resp.GetResponseStream(), Encoding.UTF8))
                    {
                        var resText = sr.ReadToEnd();
                        var js = new JavaScriptSerializer();
                        var data = js.Deserialize<Dictionary<string, object>>(resText);

                        string responseContent = data.ContainsKey("response") ? data["response"].ToString() : resText;
                        string modelUsed = data.ContainsKey("model_used") ? data["model_used"].ToString() : agent.Model;
                        string provUsed = data.ContainsKey("provider_used") ? data["provider_used"].ToString() : agent.Provider;

                        Dispatcher.Invoke((Action)(() => {
                            inspOutput.Text = string.Format("✅ پاسخ استنتاج از درگاه [{0}] مدل [{1}]:\n\n{2}", provUsed, modelUsed, responseContent);
                        }));
                    }
                }
                catch (Exception ex)
                {
                    Dispatcher.Invoke((Action)(() => {
                        inspOutput.Text = string.Format("⚠️ خطا در اتصال به ارکستراتور: {0}", ex.Message);
                    }));
                }
            });
        }

        // ==========================================
        // TAB 3: TERMINAL & VOICE REASONING
        // ==========================================
        private TabItem BuildTerminalTab()
        {
            var tab = new TabItem { Header = "🎙️ ترمینال اجرای دستورات و دیالوگ صوتی" };
            var grid = new Grid { Margin = new Thickness(10) };
            grid.RowDefinitions.Add(new RowDefinition { Height = GridLength.Auto });
            grid.RowDefinitions.Add(new RowDefinition { Height = new GridLength(1, GridUnitType.Star) });

            // Input Dock
            var inputBorder = new Border {
                Background = new SolidColorBrush(Color.FromRgb(15, 23, 42)),
                BorderBrush = new SolidColorBrush(Color.FromArgb(60, 99, 102, 241)),
                BorderThickness = new Thickness(1), CornerRadius = new CornerRadius(14),
                Padding = new Thickness(12), Margin = new Thickness(0, 0, 0, 15)
            };
            var inputDock = new DockPanel();

            var btnSend = CreateStyledButton("ارسال دستور و استنتاج زنده", Color.FromRgb(99, 102, 241), (s, e) => SendTerminalCommand());
            btnSend.Padding = new Thickness(16, 8, 16, 8);
            DockPanel.SetDock(btnSend, Dock.Right);
            inputDock.Children.Add(btnSend);

            txtCmdInput = new TextBox {
                Background = new SolidColorBrush(Color.FromRgb(6, 11, 24)),
                Foreground = Brushes.White, FontSize = 12,
                BorderThickness = new Thickness(0), Padding = new Thickness(8),
                VerticalAlignment = VerticalAlignment.Center
            };
            txtCmdInput.KeyDown += (s, e) => { if (e.Key == Key.Enter) SendTerminalCommand(); };
            inputDock.Children.Add(txtCmdInput);

            inputBorder.Child = inputDock;
            Grid.SetRow(inputBorder, 0);
            grid.Children.Add(inputBorder);

            // Output Terminal
            txtTermOutput = new TextBox {
                Background = new SolidColorBrush(Color.FromRgb(6, 11, 24)),
                Foreground = new SolidColorBrush(Color.FromRgb(226, 232, 240)),
                FontFamily = new FontFamily("JetBrains Mono, Vazirmatn, Consolas"),
                FontSize = 11, TextWrapping = TextWrapping.Wrap,
                IsReadOnly = true, Padding = new Thickness(15),
                BorderBrush = new SolidColorBrush(Color.FromArgb(60, 99, 102, 241)),
                VerticalScrollBarVisibility = ScrollBarVisibility.Auto
            };
            Grid.SetRow(txtTermOutput, 1);
            grid.Children.Add(txtTermOutput);

            tab.Content = grid;
            return tab;
        }

        private void SendTerminalCommand()
        {
            string cmd = (txtCmdInput.Text ?? "").Trim();
            if (string.IsNullOrEmpty(cmd)) return;
            txtCmdInput.Text = "";

            txtTermOutput.AppendText(string.Format("\n🗣 دستور دریافتی: {0}\n⏳ در حال پردازش توسط مدل استراتژیست Nemotron 3.5...\n", cmd));
            txtTermOutput.ScrollToEnd();

            ThreadPool.QueueUserWorkItem(state => {
                try
                {
                    var req = (HttpWebRequest)WebRequest.Create("http://127.0.0.1:8090/api/orchestrator/voice-command");
                    req.Method = "POST";
                    req.ContentType = "application/json";
                    req.Timeout = 25000;

                    var jsonPayload = string.Format("{{\"command\":\"{0}\"}}", cmd);
                    var bytes = Encoding.UTF8.GetBytes(jsonPayload);
                    req.ContentLength = bytes.Length;

                    using (var os = req.GetRequestStream())
                    {
                        os.Write(bytes, 0, bytes.Length);
                    }

                    using (var resp = (HttpWebResponse)req.GetResponse())
                    using (var sr = new StreamReader(resp.GetResponseStream(), Encoding.UTF8))
                    {
                        var resText = sr.ReadToEnd();
                        var js = new JavaScriptSerializer();
                        var data = js.Deserialize<Dictionary<string, object>>(resText);

                        string decision = data.ContainsKey("decision") ? data["decision"].ToString() : "PROCESSED";
                        string aiModel = data.ContainsKey("ai_model") ? data["ai_model"].ToString() : "Nemotron";
                        string humanResp = data.ContainsKey("human_response_fa") ? data["human_response_fa"].ToString() : resText;

                        Dispatcher.Invoke((Action)(() => {
                            txtTermOutput.AppendText(string.Format("--------------------------------------------------------------------------------\n⚖️ وضعیت تصمیم: {0}\n🤖 مدل هوش مصنوعی: {1}\n💬 پاسخ استنتاج:\n{2}\n--------------------------------------------------------------------------------\n\n", decision, aiModel, humanResp));
                            txtTermOutput.ScrollToEnd();
                        }));
                    }
                }
                catch (Exception ex)
                {
                    Dispatcher.Invoke((Action)(() => {
                        txtTermOutput.AppendText(string.Format("⚠️ خطا در پردازش: {0}\n\n", ex.Message));
                        txtTermOutput.ScrollToEnd();
                    }));
                }
            });
        }

        // ==========================================
        // TAB 4: 24/7 COGNITIVE STREAM
        // ==========================================
        private TabItem BuildLogsTab()
        {
            var tab = new TabItem { Header = "📜 وقایع‌نگاری و استدلال‌های ۲۴ ساعته" };
            var scroll = new ScrollViewer { VerticalScrollBarVisibility = ScrollBarVisibility.Auto, Margin = new Thickness(10) };
            logsPanel = new StackPanel();
            scroll.Content = logsPanel;
            tab.Content = scroll;
            return tab;
        }

        // ==========================================
        // TAB 5: STRATEGIC MANIFESTO
        // ==========================================
        private TabItem BuildManifestoTab()
        {
            var tab = new TabItem { Header = "🧠 منشور رفتاری و کالیبراسیون هوش" };
            var tb = new TextBox {
                Background = new SolidColorBrush(Color.FromRgb(15, 23, 42)),
                Foreground = new SolidColorBrush(Color.FromRgb(248, 250, 252)),
                FontFamily = new FontFamily("Vazirmatn, Segoe UI"),
                FontSize = 11, TextWrapping = TextWrapping.Wrap,
                IsReadOnly = true, Padding = new Thickness(20),
                BorderThickness = new Thickness(0),
                VerticalScrollBarVisibility = ScrollBarVisibility.Auto,
                Text =
@"========================================================================================
   منشور اخلاقی، منطقی و کالیبراسیون هوش ارکستراتور پلتفرم IBO-TS (نسخه Native 4K WPF)
========================================================================================

۱. اصل بنیادین عدم مداخله در استراتژی و نسبت ریسک به ریوارد (RR):
   - هسته سیگنال‌دهی، فیلترهای اسکنر، نسبت ریسک به ریوارد و شروط ورود/خروج کاملاً خط قرمز بوده و
     ارکستراتور تحت هیچ شرایطی حق اعمال کوچک‌ترین تغییر در فرمول‌های محاسباتی ترید را ندارد.

۲. استخر هوش مصنوعی چند-مدلی با چرخش خودکار کلیدها (Multi-Model Pool):
   - استفاده حداکثری از ۹ کلید فعال Google AI Studio، OpenRouter و HuggingFace.
   - سوییچ لحظه‌ای کلیدها بر مبنای خطای ۴۲۹ (Rate Limit) و فیل‌اور بلادرنگ میان درگاه‌ها.
   - تخصیص مدل بر اساس تخصص (Gemini 3.5 Flash برای سئو و Nemotron 3.5 برای استدلال عمیق).

۳. اصل اولویت تست در محیط سایه (Localhost Shadow First):
   - کلیه بهبودهای طراحی، سرعت، بهینه‌سازی دیتابیس و سئو باید ابتدا در محیط محلی تست شده و پس از
     احراز برتری قطعی در شاخص‌های کیفی، در پروداکشن ادغام گردند.

۴. استاندارد تولید محتوای دایره‌المعارفی و تسخیر سئو/AEO:
   - نگارش روزنامه‌وار و عمیق بالای ۲۵,۰۰۰ کاراکتر بدون کلمات عامیانه، پرهیز مطلق از پرانتز در فارسی و
     بولد نمودن مستند تمامی اعداد، شاخص‌ها و درصدها.

۵. تفکر استراتژیک، نقادانه و گفتگوی پیوسته با ادمین:
   - ارکستراتور در هنگام دریافت دستورات یا مواجهه با شرایط خاص بازار، به صورت پیش‌دستانه جوانب منفی را سنجیده،
     بهترین پیشنهاد را ارائه می‌دهد و از طریق تلگرام با ادمین تبادل نظر می‌نماید."
            };
            tab.Content = tb;
            return tab;
        }

        private void LoadStateFromBackendAsync()
        {
            ThreadPool.QueueUserWorkItem(state => {
                try
                {
                    var req = (HttpWebRequest)WebRequest.Create("http://127.0.0.1:8090/api/orchestrator/state");
                    req.Timeout = 6000;
                    using (var resp = (HttpWebResponse)req.GetResponse())
                    using (var sr = new StreamReader(resp.GetResponseStream(), Encoding.UTF8))
                    {
                        var json = sr.ReadToEnd();
                        var js = new JavaScriptSerializer();
                        var data = js.Deserialize<Dictionary<string, object>>(json);

                        Dispatcher.Invoke((Action)(() => {
                            if (data.ContainsKey("ai_telemetry"))
                            {
                                var telem = (Dictionary<string, object>)data["ai_telemetry"];
                                string actMod = telem.ContainsKey("active_model") ? telem["active_model"].ToString() : "gemini-3.5-flash";
                                txtAiStatus.Text = string.Format("● ۹ کلید فعال هوش مصنوعی ({0}) | چرخش خودکار", actMod);
                            }

                            if (data.ContainsKey("logs"))
                            {
                                var logsList = (object[])data["logs"];
                                logsPanel.Children.Clear();
                                foreach (var item in logsList)
                                {
                                    var dict = (Dictionary<string, object>)item;
                                    var logBorder = new Border {
                                        Background = new SolidColorBrush(Color.FromRgb(15, 23, 42)),
                                        BorderBrush = new SolidColorBrush(Color.FromRgb(6, 182, 212)),
                                        BorderThickness = new Thickness(0, 0, 3, 0),
                                        CornerRadius = new CornerRadius(0, 10, 10, 0),
                                        Padding = new Thickness(12),
                                        Margin = new Thickness(0, 0, 0, 8)
                                    };
                                    var lsp = new StackPanel();
                                    lsp.Children.Add(new TextBlock { Text = dict["topic"].ToString(), FontSize = 11, FontWeight = FontWeights.Bold, Foreground = Brushes.White });
                                    lsp.Children.Add(new TextBlock { Text = dict["analysis"].ToString(), FontSize = 9.5, Foreground = new SolidColorBrush(Color.FromRgb(148, 163, 184)), TextWrapping = TextWrapping.Wrap, Margin = new Thickness(0, 3, 0, 3), LineHeight = 15 });
                                    lsp.Children.Add(new TextBlock { Text = dict["timestamp"].ToString(), FontSize = 8.5, Foreground = Brushes.Gray, FontFamily = new FontFamily("JetBrains Mono, Consolas") });
                                    logBorder.Child = lsp;
                                    logsPanel.Children.Add(logBorder);
                                }
                            }
                        }));
                    }
                }
                catch
                {
                    // Backend offline or starting, silent fallback
                }
            });
        }

        private Button CreateStyledButton(string text, Color bg, RoutedEventHandler clickHandler)
        {
            var btn = new Button {
                Content = text,
                Background = new SolidColorBrush(bg),
                Foreground = Brushes.White,
                FontWeight = FontWeights.Bold,
                FontSize = 10,
                Margin = new Thickness(4),
                Padding = new Thickness(12, 6, 12, 6),
                BorderThickness = new Thickness(0),
                Cursor = Cursors.Hand
            };
            btn.Click += clickHandler;
            return btn;
        }
    }
}

