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
    public class WorkflowNode
    {
        public string Id { get; set; }
        public string Name { get; set; }
        public string NodeCategory { get; set; }
        public string Description { get; set; }
        public double X { get; set; }
        public double Y { get; set; }
        public Color AccentColor { get; set; }
        public string Icon { get; set; }
        public string Status { get; set; }
        public string DurationText { get; set; }
        public string Model { get; set; }
        public string InputJson { get; set; }
        public string OutputJson { get; set; }
        public string ParamsJson { get; set; }
        public Border CardBorder { get; set; }
        public TextBlock ChipText { get; set; }
    }

    public class WorkflowEdge
    {
        public string FromId { get; set; }
        public string ToId { get; set; }
        public System.Windows.Shapes.Path WirePath { get; set; }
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
        private Canvas workflowCanvas;
        private List<WorkflowNode> wfNodes = new List<WorkflowNode>();
        private List<WorkflowEdge> wfEdges = new List<WorkflowEdge>();

        // n8n Inspector Controls
        private Border inspectorDrawer;
        private TextBlock inspNodeTitle;
        private TextBlock inspNodeType;
        private TextBox txtInspJson;
        private WorkflowNode selectedWfNode;
        private string activeInspectorTab = "output";

        // Top Status Bar
        private TextBlock txtWfStatus;
        private TextBlock txtActiveBeacon;
        private Button btnRunWorkflow;
        private Button btnDeepResearch;

        // Terminal Tab Controls
        private TextBox txtCmdInput;
        private TextBox txtTermOutput;

        // Logs Tab Controls
        private StackPanel logsPanel;
        private StackPanel synthesisPanel;

        // Planner Tab
        private StackPanel plannerPanel;

        private string currentBeaconSeq = "#0001";
        private Color currentBeaconColor = Color.FromRgb(245, 158, 11);

        public MainWindow()
        {
            Title = "IBO-TS Mega Orchestrator — Realtime Workflow Grid & Deep Synthesizer (Light 4K WPF)";
            Width = 1420;
            Height = 920;
            MinWidth = 1180;
            MinHeight = 800;
            WindowStartupLocation = WindowStartupLocation.CenterScreen;
            Background = new SolidColorBrush(Color.FromRgb(248, 250, 252)); // #F8FAFC Light Background

            InitWorkflowGraph();
            BuildUi();
            LoadStateFromBackendAsync();
            LoadMasterPlannerAsync();
        }

        private void InitWorkflowGraph()
        {
            wfNodes.Add(new WorkflowNode {
                Id = "node_trigger", Name = "Schedule Trigger", NodeCategory = "Trigger (30s)",
                Description = "تریگر زمان‌بندی‌شده ۳۰ ثانیه‌ای برای شروع پردازش",
                X = 40, Y = 160, AccentColor = Color.FromRgb(255, 109, 90), Icon = "⏱️",
                Model = "Cron Trigger", Status = "Ready", DurationText = "Idle",
                ParamsJson = "{\n  \"cron\": \"*/30 * * * * *\",\n  \"mode\": \"automatic\"\n}",
                InputJson = "{\n  \"trigger\": \"scheduler_active\"\n}",
                OutputJson = "{\n  \"status\": \"waiting_for_execution\"\n}"
            });

            wfNodes.Add(new WorkflowNode {
                Id = "node_market_alpha", Name = "Market Alpha Hunter", NodeCategory = "18 Exchanges L2",
                Description = "رصد عمق بازار L2، اسلیپیج و آلفای فاندینگ‌ریت",
                X = 330, Y = 70, AccentColor = Color.FromRgb(22, 163, 74), Icon = "🌐",
                Model = "liquid/lfm-3-1.7b:free", Status = "Ready", DurationText = "Idle",
                ParamsJson = "{\n  \"exchanges_count\": 18,\n  \"depth\": \"L2\",\n  \"scanner_lock\": \"immutable\"\n}",
                InputJson = "{\n  \"triggered_by\": \"node_trigger\"\n}",
                OutputJson = "{\n  \"status\": \"waiting_for_execution\"\n}"
            });

            wfNodes.Add(new WorkflowNode {
                Id = "node_db_sentinel", Name = "Database WAL Sentinel", NodeCategory = "SQLite & Cache",
                Description = "پایش کانکشن‌پولینگ و تثبیت تاخیر زیر ۵ میلی‌ثانیه",
                X = 330, Y = 260, AccentColor = Color.FromRgb(13, 148, 136), Icon = "🛡️",
                Model = "gemini-3.5-flash-lite", Status = "Ready", DurationText = "Idle",
                ParamsJson = "{\n  \"wal_mode\": true,\n  \"max_latency_ms\": 5.0\n}",
                InputJson = "{\n  \"triggered_by\": \"node_trigger\"\n}",
                OutputJson = "{\n  \"status\": \"waiting_for_execution\"\n}"
            });

            wfNodes.Add(new WorkflowNode {
                Id = "node_risk_circuit", Name = "IF Circuit Breaker", NodeCategory = "Drawdown < 3%",
                Description = "بررسی شرط مهار ریسک، سقف افت سرمایه و کلید مدارشکن",
                X = 620, Y = 70, AccentColor = Color.FromRgb(220, 38, 38), Icon = "🔒",
                Model = "Risk Gate", Status = "Ready", DurationText = "Idle",
                ParamsJson = "{\n  \"condition\": \"drawdown < 0.03\",\n  \"action\": \"abort_if_breached\"\n}",
                InputJson = "{\n  \"from\": \"node_market_alpha\"\n}",
                OutputJson = "{\n  \"status\": \"waiting_for_execution\"\n}"
            });

            wfNodes.Add(new WorkflowNode {
                Id = "node_debugger_surgeon", Name = "AST Bug Surgeon", NodeCategory = "Zero Downtime",
                Description = "جراحی کدهای پروداکشن، استخراج AST و رفع خطاها",
                X = 620, Y = 260, AccentColor = Color.FromRgb(5, 150, 105), Icon = "⚡",
                Model = "cohere/north-mini-code:free", Status = "Ready", DurationText = "Idle",
                ParamsJson = "{\n  \"model\": \"cohere/north-mini-code:free\",\n  \"mode\": \"ast_patch\"\n}",
                InputJson = "{\n  \"from\": \"node_db_sentinel\"\n}",
                OutputJson = "{\n  \"status\": \"waiting_for_execution\"\n}"
            });

            wfNodes.Add(new WorkflowNode {
                Id = "node_ai_strategist", Name = "Nemotron 3.5 AI Strategist", NodeCategory = "Reasoning Chain",
                Description = "استدلال عمیق، نقد دیالکتیک و خلق ایده‌های رشد ارگانیک",
                X = 910, Y = 70, AccentColor = Color.FromRgb(124, 58, 237), Icon = "💡",
                Model = "nvidia/nemotron-3.5-lightning:free", Status = "Ready", DurationText = "Idle",
                ParamsJson = "{\n  \"model\": \"nvidia/nemotron-3.5-lightning:free\",\n  \"provider\": \"OpenRouter\"\n}",
                InputJson = "{\n  \"from\": \"node_risk_circuit\"\n}",
                OutputJson = "{\n  \"status\": \"waiting_for_execution\"\n}"
            });

            wfNodes.Add(new WorkflowNode {
                Id = "node_seo_titan", Name = "Gemini 3.5 Flash Publisher", NodeCategory = "25k Words Daily",
                Description = "تولید روزنامه‌های مالی ۲۵,۰۰۰ کاراکتری بدون پرانتز",
                X = 910, Y = 260, AccentColor = Color.FromRgb(2, 132, 199), Icon = "🚀",
                Model = "gemini-3.5-flash", Status = "Ready", DurationText = "Idle",
                ParamsJson = "{\n  \"model\": \"gemini-3.5-flash\",\n  \"provider\": \"Google AI Studio\"\n}",
                InputJson = "{\n  \"from\": \"node_ai_strategist\"\n}",
                OutputJson = "{\n  \"status\": \"waiting_for_execution\"\n}"
            });

            wfNodes.Add(new WorkflowNode {
                Id = "node_telegram_journal", Name = "Telegram & SQLite Output", NodeCategory = "Persian Journal",
                Description = "ثبت نهایی در وقایع‌نگاری SQLite و رله به تلگرام ادمین",
                X = 1200, Y = 160, AccentColor = Color.FromRgb(79, 70, 229), Icon = "✉️",
                Model = "Output Node", Status = "Ready", DurationText = "Idle",
                ParamsJson = "{\n  \"notify_admin\": true,\n  \"table\": \"cognitive_logs\"\n}",
                InputJson = "{\n  \"from\": \"node_seo_titan & node_debugger_surgeon\"\n}",
                OutputJson = "{\n  \"status\": \"waiting_for_execution\"\n}"
            });

            wfEdges.Add(new WorkflowEdge { FromId = "node_trigger", ToId = "node_market_alpha" });
            wfEdges.Add(new WorkflowEdge { FromId = "node_trigger", ToId = "node_db_sentinel" });
            wfEdges.Add(new WorkflowEdge { FromId = "node_market_alpha", ToId = "node_risk_circuit" });
            wfEdges.Add(new WorkflowEdge { FromId = "node_db_sentinel", ToId = "node_debugger_surgeon" });
            wfEdges.Add(new WorkflowEdge { FromId = "node_risk_circuit", ToId = "node_ai_strategist" });
            wfEdges.Add(new WorkflowEdge { FromId = "node_ai_strategist", ToId = "node_seo_titan" });
            wfEdges.Add(new WorkflowEdge { FromId = "node_seo_titan", ToId = "node_telegram_journal" });
            wfEdges.Add(new WorkflowEdge { FromId = "node_debugger_surgeon", ToId = "node_telegram_journal" });
        }

        private void BuildUi()
        {
            var rootGrid = new Grid();
            rootGrid.RowDefinitions.Add(new RowDefinition { Height = new GridLength(90) });
            rootGrid.RowDefinitions.Add(new RowDefinition { Height = new GridLength(1, GridUnitType.Star) });

            // Top Header (Luxe White with Gradient Title)
            var headerBorder = new Border {
                Background = Brushes.White,
                BorderBrush = new SolidColorBrush(Color.FromRgb(226, 232, 240)),
                BorderThickness = new Thickness(0, 0, 0, 1.5),
                Padding = new Thickness(25, 12, 25, 12)
            };
            var headerDock = new DockPanel();

            var titlePanel = new StackPanel();
            var lblBrand = new TextBlock {
                Text = "⚡ IBO-TS AUTONOMOUS REALTIME WORKFLOW GRID (N8N ENGINE)",
                FontSize = 16, FontWeight = FontWeights.Bold,
                Foreground = new SolidColorBrush(Color.FromRgb(79, 70, 229))
            };
            var lblSub = new TextBlock {
                Text = "گردش کار تعاملی n8n، استدلال و پژوهش عمیق، ردیاب چراغ‌های نئونی (#0001) و استخر ۹ کلید فعال",
                FontSize = 11, Foreground = new SolidColorBrush(Color.FromRgb(100, 116, 139)),
                Margin = new Thickness(0, 3, 0, 0)
            };
            titlePanel.Children.Add(lblBrand);
            titlePanel.Children.Add(lblSub);
            DockPanel.SetDock(titlePanel, Dock.Left);
            headerDock.Children.Add(titlePanel);

            var rightPanel = new StackPanel { Orientation = Orientation.Horizontal, VerticalAlignment = VerticalAlignment.Center };

            txtActiveBeacon = new TextBlock {
                Text = "#0001 (فعال)",
                FontSize = 11, FontWeight = FontWeights.Bold,
                Foreground = new SolidColorBrush(Color.FromRgb(245, 158, 11)),
                Background = new SolidColorBrush(Color.FromArgb(30, 245, 158, 11)),
                Padding = new Thickness(8, 4, 8, 4),
                Margin = new Thickness(0, 0, 12, 0)
            };

            txtWfStatus = new TextBlock {
                Text = "● آماده برای اجرا",
                FontSize = 11, FontWeight = FontWeights.Bold,
                Foreground = new SolidColorBrush(Color.FromRgb(22, 163, 74)),
                Margin = new Thickness(0, 0, 15, 0),
                VerticalAlignment = VerticalAlignment.Center
            };

            btnDeepResearch = CreateStyledButton("🧠 اجرای پژوهش و سنتز عمیق", Color.FromRgb(13, 148, 136), (s, e) => ExecuteDeepResearchAsync());
            btnDeepResearch.Padding = new Thickness(14, 8, 14, 8);

            btnRunWorkflow = CreateStyledButton("▶ اجرای کامل گردش کار", Color.FromRgb(255, 109, 90), (s, e) => ExecuteRealWorkflowPipeline());
            btnRunWorkflow.Padding = new Thickness(16, 8, 16, 8);

            rightPanel.Children.Add(txtActiveBeacon);
            rightPanel.Children.Add(txtWfStatus);
            rightPanel.Children.Add(btnDeepResearch);
            rightPanel.Children.Add(btnRunWorkflow);
            DockPanel.SetDock(rightPanel, Dock.Right);
            headerDock.Children.Add(rightPanel);

            headerBorder.Child = headerDock;
            Grid.SetRow(headerBorder, 0);
            rootGrid.Children.Add(headerBorder);

            // Tab Control
            mainTabs = new TabControl {
                Background = new SolidColorBrush(Color.FromRgb(248, 250, 252)),
                BorderThickness = new Thickness(0), Margin = new Thickness(15)
            };

            mainTabs.Items.Add(BuildWorkflowStudioTab());
            mainTabs.Items.Add(BuildDeepResearchTab());
            mainTabs.Items.Add(BuildTerminalTab());
            mainTabs.Items.Add(BuildLogsTab());
            mainTabs.Items.Add(BuildManifestoTab());

            Grid.SetRow(mainTabs, 1);
            rootGrid.Children.Add(mainTabs);

            Content = rootGrid;
        }

        // ==========================================
        // TAB 1: n8n LIGHT CANVAS & DRAWER
        // ==========================================
        private TabItem BuildWorkflowStudioTab()
        {
            var tab = new TabItem { Header = "⚡ استودیو گردش کار تعاملی (n8n Realtime Canvas)" };
            var grid = new Grid();
            grid.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });
            grid.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(420) });

            var canvasBorder = new Border {
                Background = Brushes.White,
                BorderBrush = new SolidColorBrush(Color.FromRgb(226, 232, 240)),
                BorderThickness = new Thickness(1.5), CornerRadius = new CornerRadius(16),
                ClipToBounds = true, Margin = new Thickness(0, 0, 12, 0)
            };

            workflowCanvas = new Canvas {
                ClipToBounds = true,
                Background = new SolidColorBrush(Color.FromRgb(248, 250, 252))
            };
            workflowCanvas.SizeChanged += (s, e) => RenderWorkflowConnections();
            canvasBorder.Child = workflowCanvas;

            foreach (var node in wfNodes)
            {
                var card = CreateNodeCard(node);
                Canvas.SetLeft(card, node.X);
                Canvas.SetTop(card, node.Y);
                workflowCanvas.Children.Add(card);
                node.CardBorder = card;
            }

            Grid.SetColumn(canvasBorder, 0);
            grid.Children.Add(canvasBorder);

            // Inspector Drawer
            inspectorDrawer = new Border {
                Background = Brushes.White,
                BorderBrush = new SolidColorBrush(Color.FromRgb(226, 232, 240)),
                BorderThickness = new Thickness(1.5), CornerRadius = new CornerRadius(16),
                Padding = new Thickness(18)
            };
            var inspSp = new StackPanel();

            var topDock = new DockPanel { Margin = new Thickness(0, 0, 0, 15) };
            var titleSp = new StackPanel();
            inspNodeTitle = new TextBlock { Text = "Schedule Trigger", FontSize = 14, FontWeight = FontWeights.Bold, Foreground = new SolidColorBrush(Color.FromRgb(15, 23, 42)) };
            inspNodeType = new TextBlock { Text = "n8n-nodes-base.cronTrigger", FontSize = 10, Foreground = new SolidColorBrush(Color.FromRgb(100, 116, 139)), FontFamily = new FontFamily("JetBrains Mono, Consolas") };
            titleSp.Children.Add(inspNodeTitle);
            titleSp.Children.Add(inspNodeType);
            topDock.Children.Add(titleSp);
            inspSp.Children.Add(topDock);

            var tabSp = new StackPanel { Orientation = Orientation.Horizontal, Margin = new Thickness(0, 0, 0, 12) };
            var btnTabOut = CreateStyledButton("خروجی (OUTPUT)", Color.FromRgb(2, 132, 199), (s, e) => SwitchInspectorTab("output"));
            var btnTabIn = CreateStyledButton("ورودی (INPUT)", Color.FromRgb(226, 232, 240), (s, e) => SwitchInspectorTab("input"));
            btnTabIn.Foreground = new SolidColorBrush(Color.FromRgb(71, 85, 105));
            var btnTabParams = CreateStyledButton("پارامترها", Color.FromRgb(226, 232, 240), (s, e) => SwitchInspectorTab("params"));
            btnTabParams.Foreground = new SolidColorBrush(Color.FromRgb(71, 85, 105));

            tabSp.Children.Add(btnTabOut);
            tabSp.Children.Add(btnTabIn);
            tabSp.Children.Add(btnTabParams);
            inspSp.Children.Add(tabSp);

            txtInspJson = new TextBox {
                Background = new SolidColorBrush(Color.FromRgb(248, 250, 252)),
                Foreground = new SolidColorBrush(Color.FromRgb(30, 41, 59)),
                FontFamily = new FontFamily("JetBrains Mono, Consolas"),
                FontSize = 10, TextWrapping = TextWrapping.Wrap,
                IsReadOnly = true, Height = 380, Padding = new Thickness(12),
                BorderBrush = new SolidColorBrush(Color.FromRgb(226, 232, 240)),
                VerticalScrollBarVisibility = ScrollBarVisibility.Auto
            };
            inspSp.Children.Add(txtInspJson);

            var btnTestStep = CreateStyledButton("⚡ تست اختصاصی این نود (Test Step)", Color.FromRgb(79, 70, 229), (s, e) => TestSingleWorkflowNode());
            btnTestStep.Margin = new Thickness(0, 14, 0, 0);
            btnTestStep.Padding = new Thickness(14, 8, 14, 8);
            inspSp.Children.Add(btnTestStep);

            inspectorDrawer.Child = inspSp;
            Grid.SetColumn(inspectorDrawer, 1);
            grid.Children.Add(inspectorDrawer);

            tab.Content = grid;
            SelectWorkflowNode(wfNodes[0]);
            return tab;
        }

        private Border CreateNodeCard(WorkflowNode node)
        {
            var b = new Border {
                Width = 240,
                Background = Brushes.White,
                BorderBrush = new SolidColorBrush(Color.FromRgb(226, 232, 240)),
                BorderThickness = new Thickness(1.5),
                CornerRadius = new CornerRadius(12),
                Cursor = Cursors.Hand
            };
            b.Effect = new DropShadowEffect { Color = Color.FromArgb(20, 0, 0, 0), BlurRadius = 15, ShadowDepth = 3 };

            var sp = new StackPanel();

            var strip = new Border { Height = 4, Background = new SolidColorBrush(node.AccentColor), CornerRadius = new CornerRadius(12, 12, 0, 0) };
            sp.Children.Add(strip);

            var body = new StackPanel { Margin = new Thickness(12) };

            var headRow = new DockPanel { Margin = new Thickness(0, 0, 0, 4) };
            var iconBox = new Border {
                Width = 26, Height = 26, Background = new SolidColorBrush(node.AccentColor),
                CornerRadius = new CornerRadius(6), Margin = new Thickness(0, 0, 8, 0)
            };
            iconBox.Child = new TextBlock { Text = node.Icon, FontSize = 12, HorizontalAlignment = HorizontalAlignment.Center, VerticalAlignment = VerticalAlignment.Center };
            DockPanel.SetDock(iconBox, Dock.Left);
            headRow.Children.Add(iconBox);

            var lblTitle = new TextBlock {
                Text = node.Name, FontSize = 11, FontWeight = FontWeights.Bold,
                Foreground = new SolidColorBrush(Color.FromRgb(15, 23, 42)), VerticalAlignment = VerticalAlignment.Center
            };
            headRow.Children.Add(lblTitle);
            body.Children.Add(headRow);

            var lblDesc = new TextBlock {
                Text = node.Description, FontSize = 9, Foreground = new SolidColorBrush(Color.FromRgb(100, 116, 139)),
                TextWrapping = TextWrapping.Wrap, Margin = new Thickness(0, 0, 0, 8), LineHeight = 14
            };
            body.Children.Add(lblDesc);

            var footRow = new DockPanel();
            node.ChipText = new TextBlock {
                Text = "● آماده", FontSize = 9, FontFamily = new FontFamily("JetBrains Mono, Consolas"),
                Foreground = new SolidColorBrush(Color.FromRgb(100, 116, 139)), FontWeight = FontWeights.Bold
            };
            DockPanel.SetDock(node.ChipText, Dock.Left);
            footRow.Children.Add(node.ChipText);

            var lblModel = new TextBlock {
                Text = node.Model, FontSize = 8.5, Foreground = new SolidColorBrush(Color.FromRgb(148, 163, 184)),
                FontFamily = new FontFamily("JetBrains Mono, Consolas"), HorizontalAlignment = HorizontalAlignment.Right
            };
            DockPanel.SetDock(lblModel, Dock.Right);
            footRow.Children.Add(lblModel);

            body.Children.Add(footRow);
            sp.Children.Add(body);
            b.Child = sp;

            var captured = node;
            b.MouseLeftButtonUp += (s, e) => SelectWorkflowNode(captured);
            return b;
        }

        private void RenderWorkflowConnections()
        {
            foreach (var edge in wfEdges)
            {
                var f = wfNodes.Find(n => n.Id == edge.FromId);
                var t = wfNodes.Find(n => n.Id == edge.ToId);
                if (f == null || t == null) continue;

                double x1 = f.X + 240;
                double y1 = f.Y + 45;
                double x2 = t.X;
                double y2 = t.Y + 45;

                double dx = Math.Abs(x2 - x1) * 0.55;

                var fig = new PathFigure { StartPoint = new Point(x1, y1) };
                fig.Segments.Add(new BezierSegment(new Point(x1 + dx, y1), new Point(x2 - dx, y2), new Point(x2, y2), true));

                var geo = new PathGeometry();
                geo.Figures.Add(fig);

                if (edge.WirePath == null)
                {
                    edge.WirePath = new System.Windows.Shapes.Path {
                        Stroke = new SolidColorBrush(Color.FromRgb(203, 213, 225)),
                        StrokeThickness = 3
                    };
                    workflowCanvas.Children.Add(edge.WirePath);
                    Canvas.SetZIndex(edge.WirePath, 0);
                }
                edge.WirePath.Data = geo;
            }
        }

        private void SelectWorkflowNode(WorkflowNode node)
        {
            selectedWfNode = node;
            foreach (var n in wfNodes)
            {
                if (n.CardBorder != null) n.CardBorder.BorderBrush = new SolidColorBrush(Color.FromRgb(226, 232, 240));
            }
            if (node.CardBorder != null)
            {
                node.CardBorder.BorderBrush = new SolidColorBrush(Color.FromRgb(79, 70, 229));
            }

            inspNodeTitle.Text = node.Name;
            inspNodeType.Text = node.NodeCategory;
            UpdateInspectorContent();
        }

        private void SwitchInspectorTab(string tab)
        {
            activeInspectorTab = tab;
            UpdateInspectorContent();
        }

        private void UpdateInspectorContent()
        {
            if (selectedWfNode == null) return;
            if (activeInspectorTab == "output") txtInspJson.Text = selectedWfNode.OutputJson ?? "{}";
            else if (activeInspectorTab == "input") txtInspJson.Text = selectedWfNode.InputJson ?? "{}";
            else if (activeInspectorTab == "params") txtInspJson.Text = selectedWfNode.ParamsJson ?? "{}";
        }

        private void ExecuteRealWorkflowPipeline()
        {
            btnRunWorkflow.IsEnabled = false;
            txtWfStatus.Text = "⏳ در حال اجرای گام‌به‌گام گردش کار...";

            foreach (var n in wfNodes)
            {
                n.ChipText.Text = "⏳ Running...";
                n.ChipText.Foreground = new SolidColorBrush(Color.FromRgb(79, 70, 229));
            }

            ThreadPool.QueueUserWorkItem(state => {
                try
                {
                    var req = (HttpWebRequest)WebRequest.Create("http://127.0.0.1:8090/api/orchestrator/workflows/execute");
                    req.Method = "POST";
                    req.ContentType = "application/json";
                    req.Timeout = 45000;
                    req.ContentLength = 0;

                    using (var resp = (HttpWebResponse)req.GetResponse())
                    using (var sr = new StreamReader(resp.GetResponseStream(), Encoding.UTF8))
                    {
                        var json = sr.ReadToEnd();
                        var js = new JavaScriptSerializer();
                        var data = js.Deserialize<Dictionary<string, object>>(json);

                        var steps = (Dictionary<string, object>)data["steps"];
                        int totalMs = Convert.ToInt32(data["total_duration_ms"]);
                        string seqId = data.ContainsKey("seq_id") ? data["seq_id"].ToString() : "#0001";

                        Dispatcher.Invoke((Action)(() => {
                            currentBeaconSeq = seqId;
                            txtActiveBeacon.Text = string.Format("{0} (اجراشده)", seqId);

                            foreach (var n in wfNodes)
                            {
                                if (steps.ContainsKey(n.Id))
                                {
                                    var stepData = (Dictionary<string, object>)steps[n.Id];
                                    int dur = Convert.ToInt32(stepData["duration_ms"]);
                                    n.ChipText.Text = string.Format("✓ {0}ms", dur);
                                    n.ChipText.Foreground = new SolidColorBrush(Color.FromRgb(22, 163, 74));
                                    n.CardBorder.BorderBrush = new SolidColorBrush(Color.FromRgb(22, 163, 74));

                                    n.InputJson = js.Serialize(stepData["input"]);
                                    n.OutputJson = js.Serialize(stepData["output"]);
                                }
                            }

                            txtWfStatus.Text = string.Format("✓ موفقیت ۱۰۰٪ ({0:F1}s)", totalMs / 1000.0);
                            txtWfStatus.Foreground = new SolidColorBrush(Color.FromRgb(22, 163, 74));
                            btnRunWorkflow.IsEnabled = true;

                            UpdateInspectorContent();
                            LoadStateFromBackendAsync();
                        }));
                    }
                }
                catch (Exception ex)
                {
                    Dispatcher.Invoke((Action)(() => {
                        txtWfStatus.Text = "⚠️ خطا: " + ex.Message;
                        btnRunWorkflow.IsEnabled = true;
                    }));
                }
            });
        }

        private void TestSingleWorkflowNode()
        {
            if (selectedWfNode == null) return;
            txtInspJson.Text = "// در حال اجرای تست اختصاصی نود...";

            ThreadPool.QueueUserWorkItem(state => {
                try
                {
                    var req = (HttpWebRequest)WebRequest.Create("http://127.0.0.1:8090/api/orchestrator/workflows/execute-node");
                    req.Method = "POST";
                    req.ContentType = "application/json";
                    req.Timeout = 25000;

                    var jsonPayload = string.Format("{{\"node_id\":\"{0}\"}}", selectedWfNode.Id);
                    var bytes = Encoding.UTF8.GetBytes(jsonPayload);
                    req.ContentLength = bytes.Length;

                    using (var os = req.GetRequestStream()) { os.Write(bytes, 0, bytes.Length); }

                    using (var resp = (HttpWebResponse)req.GetResponse())
                    using (var sr = new StreamReader(resp.GetResponseStream(), Encoding.UTF8))
                    {
                        var json = sr.ReadToEnd();
                        var js = new JavaScriptSerializer();
                        var data = js.Deserialize<Dictionary<string, object>>(json);

                        string prettyOut = js.Serialize(data["output"]);
                        Dispatcher.Invoke((Action)(() => {
                            selectedWfNode.OutputJson = prettyOut;
                            txtInspJson.Text = prettyOut;
                            selectedWfNode.ChipText.Text = string.Format("✓ {0}ms", data["duration_ms"]);
                            selectedWfNode.ChipText.Foreground = new SolidColorBrush(Color.FromRgb(22, 163, 74));
                        }));
                    }
                }
                catch (Exception ex)
                {
                    Dispatcher.Invoke((Action)(() => {
                        txtInspJson.Text = "// خطا: " + ex.Message;
                    }));
                }
            });
        }

        // ==========================================
        // TAB 2: DEEP RESEARCH & SYNTHESIS
        // ==========================================
        private TabItem BuildDeepResearchTab()
        {
            var tab = new TabItem { Header = "🧠 تفکر و پژوهش عمیق (Deep Synthesizer)" };
            var scroll = new ScrollViewer { VerticalScrollBarVisibility = ScrollBarVisibility.Auto, Margin = new Thickness(15) };
            synthesisPanel = new StackPanel();

            var headerBox = new Border {
                Background = Brushes.White, BorderBrush = new SolidColorBrush(Color.FromRgb(226, 232, 240)),
                BorderThickness = new Thickness(1.5), CornerRadius = new CornerRadius(14),
                Padding = new Thickness(16), Margin = new Thickness(0, 0, 0, 15)
            };
            var hSp = new StackPanel();
            hSp.Children.Add(new TextBlock {
                Text = "موتور استدلال و پژوهش عمیق در استانداردهای رسمی (Deep Research Engine)",
                FontSize = 13, FontWeight = FontWeights.Bold, Foreground = new SolidColorBrush(Color.FromRgb(13, 148, 136))
            });
            hSp.Children.Add(new TextBlock {
                Text = "سنتز خودکار ایونت‌ها، تسک‌ها، هوک‌ها، ورکرها و ساب‌ایجنت‌ها با شناسه چراغ نئونی اختصاصی",
                FontSize = 10, Foreground = new SolidColorBrush(Color.FromRgb(100, 116, 139)), Margin = new Thickness(0, 4, 0, 0)
            });
            headerBox.Child = hSp;
            synthesisPanel.Children.Add(headerBox);

            scroll.Content = synthesisPanel;
            tab.Content = scroll;
            return tab;
        }

        private void ExecuteDeepResearchAsync()
        {
            btnDeepResearch.IsEnabled = false;
            txtWfStatus.Text = "⏳ پژوهش و سنتز عمیق...";

            ThreadPool.QueueUserWorkItem(state => {
                try
                {
                    var req = (HttpWebRequest)WebRequest.Create("http://127.0.0.1:8090/api/orchestrator/deep-research/run");
                    req.Method = "POST";
                    req.Timeout = 25000;
                    req.ContentLength = 0;

                    using (var resp = (HttpWebResponse)req.GetResponse())
                    using (var sr = new StreamReader(resp.GetResponseStream(), Encoding.UTF8))
                    {
                        var json = sr.ReadToEnd();
                        var js = new JavaScriptSerializer();
                        var data = js.Deserialize<Dictionary<string, object>>(json);

                        string seqId = data.ContainsKey("seq_id") ? data["seq_id"].ToString() : "#0001";
                        var events = (object[])data["synthesized_events"];
                        var tasks = (object[])data["synthesized_tasks"];
                        var agents = (object[])data["synthesized_agents"];

                        Dispatcher.Invoke((Action)(() => {
                            currentBeaconSeq = seqId;
                            txtActiveBeacon.Text = string.Format("{0} (سنتز)", seqId);
                            txtWfStatus.Text = string.Format("✓ سنتز {0} نهایی شد", seqId);
                            btnDeepResearch.IsEnabled = true;

                            // Populate synthesis tab
                            var itemBox = new Border {
                                Background = Brushes.White, BorderBrush = new SolidColorBrush(Color.FromRgb(13, 148, 136)),
                                BorderThickness = new Thickness(0, 0, 4, 0), CornerRadius = new CornerRadius(0, 12, 12, 0),
                                Padding = new Thickness(14), Margin = new Thickness(0, 0, 0, 10)
                            };
                            var sp = new StackPanel();
                            sp.Children.Add(new TextBlock { Text = string.Format("سنتز خودمختار {0} ({1} ایونت • {2} تسک • {3} ایجنت)", seqId, events.Length, tasks.Length, agents.Length), FontSize = 12, FontWeight = FontWeights.Bold, Foreground = new SolidColorBrush(Color.FromRgb(15, 23, 42)) });
                            sp.Children.Add(new TextBlock { Text = "منابع استخراج: CCXT Protocol, Python AST Compiler, Gemini 3.5 API, SQLite WAL Spec", FontSize = 9.5, Foreground = new SolidColorBrush(Color.FromRgb(100, 116, 139)), Margin = new Thickness(0, 4, 0, 0) });
                            itemBox.Child = sp;
                            synthesisPanel.Children.Add(itemBox);

                            mainTabs.SelectedIndex = 1;
                        }));
                    }
                }
                catch (Exception ex)
                {
                    Dispatcher.Invoke((Action)(() => {
                        txtWfStatus.Text = "⚠️ خطا: " + ex.Message;
                        btnDeepResearch.IsEnabled = true;
                    }));
                }
            });
        }

        // ==========================================
        // TAB 3: TERMINAL & VOICE REASONING
        // ==========================================
        private TabItem BuildTerminalTab()
        {
            var tab = new TabItem { Header = "🎙️ ترمینال دستورات و هوش صوتی" };
            var grid = new Grid { Margin = new Thickness(10) };
            grid.RowDefinitions.Add(new RowDefinition { Height = GridLength.Auto });
            grid.RowDefinitions.Add(new RowDefinition { Height = new GridLength(1, GridUnitType.Star) });

            var inputBorder = new Border {
                Background = Brushes.White,
                BorderBrush = new SolidColorBrush(Color.FromRgb(226, 232, 240)),
                BorderThickness = new Thickness(1.5), CornerRadius = new CornerRadius(14),
                Padding = new Thickness(12), Margin = new Thickness(0, 0, 0, 15)
            };
            var inputDock = new DockPanel();

            var btnSend = CreateStyledButton("ارسال دستور و استنتاج زنده", Color.FromRgb(79, 70, 229), (s, e) => SendTerminalCommand());
            btnSend.Padding = new Thickness(16, 8, 16, 8);
            DockPanel.SetDock(btnSend, Dock.Right);
            inputDock.Children.Add(btnSend);

            txtCmdInput = new TextBox {
                Background = new SolidColorBrush(Color.FromRgb(248, 250, 252)),
                Foreground = new SolidColorBrush(Color.FromRgb(15, 23, 42)), FontSize = 12,
                BorderThickness = new Thickness(0), Padding = new Thickness(8),
                VerticalAlignment = VerticalAlignment.Center
            };
            txtCmdInput.KeyDown += (s, e) => { if (e.Key == Key.Enter) SendTerminalCommand(); };
            inputDock.Children.Add(txtCmdInput);

            inputBorder.Child = inputDock;
            Grid.SetRow(inputBorder, 0);
            grid.Children.Add(inputBorder);

            txtTermOutput = new TextBox {
                Background = Brushes.White,
                Foreground = new SolidColorBrush(Color.FromRgb(30, 41, 59)),
                FontFamily = new FontFamily("JetBrains Mono, Vazirmatn, Consolas"),
                FontSize = 11, TextWrapping = TextWrapping.Wrap,
                IsReadOnly = true, Padding = new Thickness(15),
                BorderBrush = new SolidColorBrush(Color.FromRgb(226, 232, 240)),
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
                    req.Timeout = 35000;

                    var jsonPayload = string.Format("{{\"command\":\"{0}\"}}", cmd);
                    var bytes = Encoding.UTF8.GetBytes(jsonPayload);
                    req.ContentLength = bytes.Length;

                    using (var os = req.GetRequestStream()) { os.Write(bytes, 0, bytes.Length); }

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
                        txtTermOutput.AppendText(string.Format("⚠️ خطا: {0}\n\n", ex.Message));
                        txtTermOutput.ScrollToEnd();
                    }));
                }
            });
        }

        // ==========================================
        // TAB 4: COGNITIVE LOGS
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
        // TAB 5: 10-VOLUME MASTER PLANNER
        // ==========================================
        private TabItem BuildManifestoTab()
        {
            var tab = new TabItem { Header = "📚 منشور و طرح جامع ۱۰ جلدی" };
            var scroll = new ScrollViewer { VerticalScrollBarVisibility = ScrollBarVisibility.Auto, Margin = new Thickness(15) };
            plannerPanel = new StackPanel();
            scroll.Content = plannerPanel;
            tab.Content = scroll;
            return tab;
        }

        private void LoadMasterPlannerAsync()
        {
            ThreadPool.QueueUserWorkItem(state => {
                try
                {
                    var req = (HttpWebRequest)WebRequest.Create("http://127.0.0.1:8090/api/orchestrator/master-planner/content");
                    req.Timeout = 8000;
                    using (var resp = (HttpWebResponse)req.GetResponse())
                    using (var sr = new StreamReader(resp.GetResponseStream(), Encoding.UTF8))
                    {
                        var json = sr.ReadToEnd();
                        var js = new JavaScriptSerializer();
                        var data = js.Deserialize<Dictionary<string, object>>(json);
                        var chapters = (object[])data["chapters"];

                        Dispatcher.Invoke((Action)(() => {
                            plannerPanel.Children.Clear();
                            foreach (var c in chapters)
                            {
                                var dict = (Dictionary<string, object>)c;
                                var b = new Border {
                                    Background = Brushes.White, BorderBrush = new SolidColorBrush(Color.FromRgb(226, 232, 240)),
                                    BorderThickness = new Thickness(1.5), CornerRadius = new CornerRadius(14),
                                    Padding = new Thickness(16), Margin = new Thickness(0, 0, 0, 12)
                                };
                                var sp = new StackPanel();
                                sp.Children.Add(new TextBlock { Text = dict["title"].ToString(), FontSize = 12, FontWeight = FontWeights.Bold, Foreground = new SolidColorBrush(Color.FromRgb(30, 27, 75)) });
                                sp.Children.Add(new TextBlock { Text = dict["content"].ToString(), FontSize = 10, Foreground = new SolidColorBrush(Color.FromRgb(71, 85, 105)), TextWrapping = TextWrapping.Wrap, LineHeight = 17, Margin = new Thickness(0, 6, 0, 0) });
                                b.Child = sp;
                                plannerPanel.Children.Add(b);
                            }
                        }));
                    }
                }
                catch { }
            });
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
                            if (data.ContainsKey("logs"))
                            {
                                var logsList = (object[])data["logs"];
                                logsPanel.Children.Clear();
                                foreach (var item in logsList)
                                {
                                    var dict = (Dictionary<string, object>)item;
                                    var logBorder = new Border {
                                        Background = Brushes.White,
                                        BorderBrush = new SolidColorBrush(Color.FromRgb(79, 70, 229)),
                                        BorderThickness = new Thickness(0, 0, 3.5, 0),
                                        CornerRadius = new CornerRadius(0, 10, 10, 0),
                                        Padding = new Thickness(12), Margin = new Thickness(0, 0, 0, 8)
                                    };
                                    var lsp = new StackPanel();
                                    lsp.Children.Add(new TextBlock { Text = dict["topic"].ToString(), FontSize = 11, FontWeight = FontWeights.Bold, Foreground = new SolidColorBrush(Color.FromRgb(15, 23, 42)) });
                                    lsp.Children.Add(new TextBlock { Text = dict["analysis"].ToString(), FontSize = 9.5, Foreground = new SolidColorBrush(Color.FromRgb(100, 116, 139)), TextWrapping = TextWrapping.Wrap, Margin = new Thickness(0, 3, 0, 3), LineHeight = 15 });
                                    lsp.Children.Add(new TextBlock { Text = dict["timestamp"].ToString(), FontSize = 8.5, Foreground = Brushes.Gray, FontFamily = new FontFamily("JetBrains Mono, Consolas") });
                                    logBorder.Child = lsp;
                                    logsPanel.Children.Add(logBorder);
                                }
                            }
                        }));
                    }
                }
                catch { }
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
