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
        private Button btnRunWorkflow;

        // Terminal Tab Controls
        private TextBox txtCmdInput;
        private TextBox txtTermOutput;

        // Logs Tab Controls
        private StackPanel logsPanel;

        public MainWindow()
        {
            Title = "IBO-TS Mega Orchestrator — Realtime Workflow Grid & AI Trainer (n8n Engine)";
            Width = 1380;
            Height = 900;
            MinWidth = 1150;
            MinHeight = 780;
            WindowStartupLocation = WindowStartupLocation.CenterScreen;
            Background = new SolidColorBrush(Color.FromRgb(12, 16, 26)); // #0C101A n8n dark

            InitWorkflowGraph();
            BuildUi();
            LoadStateFromBackendAsync();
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
                X = 330, Y = 70, AccentColor = Color.FromRgb(132, 204, 22), Icon = "🌐",
                Model = "liquid/lfm-3-1.7b:free", Status = "Ready", DurationText = "Idle",
                ParamsJson = "{\n  \"exchanges_count\": 18,\n  \"depth\": \"L2\",\n  \"scanner_lock\": \"immutable\"\n}",
                InputJson = "{\n  \"triggered_by\": \"node_trigger\"\n}",
                OutputJson = "{\n  \"status\": \"waiting_for_execution\"\n}"
            });

            wfNodes.Add(new WorkflowNode {
                Id = "node_db_sentinel", Name = "Database WAL Sentinel", NodeCategory = "SQLite & Cache",
                Description = "پایش کانکشن‌پولینگ و تثبیت تاخیر زیر ۵ میلی‌ثانیه",
                X = 330, Y = 260, AccentColor = Color.FromRgb(20, 184, 166), Icon = "🛡️",
                Model = "gemini-3.5-flash-lite", Status = "Ready", DurationText = "Idle",
                ParamsJson = "{\n  \"wal_mode\": true,\n  \"max_latency_ms\": 5.0\n}",
                InputJson = "{\n  \"triggered_by\": \"node_trigger\"\n}",
                OutputJson = "{\n  \"status\": \"waiting_for_execution\"\n}"
            });

            wfNodes.Add(new WorkflowNode {
                Id = "node_risk_circuit", Name = "IF Circuit Breaker", NodeCategory = "Drawdown < 3%",
                Description = "بررسی شرط مهار ریسک، سقف افت سرمایه و کلید مدارشکن",
                X = 620, Y = 70, AccentColor = Color.FromRgb(239, 68, 68), Icon = "🔒",
                Model = "Risk Gate", Status = "Ready", DurationText = "Idle",
                ParamsJson = "{\n  \"condition\": \"drawdown < 0.03\",\n  \"action\": \"abort_if_breached\"\n}",
                InputJson = "{\n  \"from\": \"node_market_alpha\"\n}",
                OutputJson = "{\n  \"status\": \"waiting_for_execution\"\n}"
            });

            wfNodes.Add(new WorkflowNode {
                Id = "node_debugger_surgeon", Name = "AST Bug Surgeon", NodeCategory = "Zero Downtime",
                Description = "جراحی کدهای پروداکشن، استخراج AST و رفع خطاها",
                X = 620, Y = 260, AccentColor = Color.FromRgb(16, 185, 129), Icon = "⚡",
                Model = "cohere/north-mini-code:free", Status = "Ready", DurationText = "Idle",
                ParamsJson = "{\n  \"model\": \"cohere/north-mini-code:free\",\n  \"mode\": \"ast_patch\"\n}",
                InputJson = "{\n  \"from\": \"node_db_sentinel\"\n}",
                OutputJson = "{\n  \"status\": \"waiting_for_execution\"\n}"
            });

            wfNodes.Add(new WorkflowNode {
                Id = "node_ai_strategist", Name = "Nemotron 3.5 AI Strategist", NodeCategory = "Reasoning Chain",
                Description = "استدلال عمیق، نقد دیالکتیک و خلق ایده‌های رشد ارگانیک",
                X = 910, Y = 70, AccentColor = Color.FromRgb(139, 92, 246), Icon = "💡",
                Model = "nvidia/nemotron-3.5-lightning:free", Status = "Ready", DurationText = "Idle",
                ParamsJson = "{\n  \"model\": \"nvidia/nemotron-3.5-lightning:free\",\n  \"provider\": \"OpenRouter\"\n}",
                InputJson = "{\n  \"from\": \"node_risk_circuit\"\n}",
                OutputJson = "{\n  \"status\": \"waiting_for_execution\"\n}"
            });

            wfNodes.Add(new WorkflowNode {
                Id = "node_seo_titan", Name = "Gemini 3.5 Flash Publisher", NodeCategory = "25k Words Daily",
                Description = "تولید روزنامه‌های مالی ۲۵,۰۰۰ کاراکتری بدون پرانتز",
                X = 910, Y = 260, AccentColor = Color.FromRgb(6, 182, 212), Icon = "🚀",
                Model = "gemini-3.5-flash", Status = "Ready", DurationText = "Idle",
                ParamsJson = "{\n  \"model\": \"gemini-3.5-flash\",\n  \"provider\": \"Google AI Studio\"\n}",
                InputJson = "{\n  \"from\": \"node_ai_strategist\"\n}",
                OutputJson = "{\n  \"status\": \"waiting_for_execution\"\n}"
            });

            wfNodes.Add(new WorkflowNode {
                Id = "node_telegram_journal", Name = "Telegram & SQLite Output", NodeCategory = "Persian Journal",
                Description = "ثبت نهایی در وقایع‌نگاری SQLite و رله به تلگرام ادمین",
                X = 1200, Y = 160, AccentColor = Color.FromRgb(99, 102, 241), Icon = "✉️",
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
            rootGrid.RowDefinitions.Add(new RowDefinition { Height = new GridLength(85) });
            rootGrid.RowDefinitions.Add(new RowDefinition { Height = new GridLength(1, GridUnitType.Star) });

            // Top Header
            var headerBorder = new Border {
                Background = new SolidColorBrush(Color.FromRgb(17, 24, 39)),
                BorderBrush = new SolidColorBrush(Color.FromArgb(70, 255, 255, 255)),
                BorderThickness = new Thickness(0, 0, 0, 1.5),
                Padding = new Thickness(25, 12, 25, 12)
            };
            var headerDock = new DockPanel();

            var titlePanel = new StackPanel();
            var lblBrand = new TextBlock {
                Text = "⚡ IBO-TS AUTONOMOUS REALTIME WORKFLOW GRID (N8N ENGINE)",
                FontSize = 15, FontWeight = FontWeights.Bold,
                Foreground = new SolidColorBrush(Color.FromRgb(255, 109, 90))
            };
            var lblSub = new TextBlock {
                Text = "معماری گردش کار واقعی و اجرای گام‌به‌گام نودها، استدلال هوش مصنوعی و تبادل داده میان ایجنت‌ها",
                FontSize = 11, Foreground = new SolidColorBrush(Color.FromRgb(148, 163, 184)),
                Margin = new Thickness(0, 3, 0, 0)
            };
            titlePanel.Children.Add(lblBrand);
            titlePanel.Children.Add(lblSub);
            DockPanel.SetDock(titlePanel, Dock.Left);
            headerDock.Children.Add(titlePanel);

            var rightPanel = new StackPanel { Orientation = Orientation.Horizontal, VerticalAlignment = VerticalAlignment.Center };
            txtWfStatus = new TextBlock {
                Text = "● آماده برای اجرا (۸ نود آماده)",
                FontSize = 11, FontWeight = FontWeights.Bold,
                Foreground = new SolidColorBrush(Color.FromRgb(16, 185, 129)),
                Margin = new Thickness(0, 0, 15, 0)
            };
            btnRunWorkflow = CreateStyledButton("▶ اجرای کامل گردش کار (Execute Workflow)", Color.FromRgb(255, 109, 90), (s, e) => ExecuteRealWorkflowPipeline());
            btnRunWorkflow.Padding = new Thickness(16, 8, 16, 8);

            rightPanel.Children.Add(txtWfStatus);
            rightPanel.Children.Add(btnRunWorkflow);
            DockPanel.SetDock(rightPanel, Dock.Right);
            headerDock.Children.Add(rightPanel);

            headerBorder.Child = headerDock;
            Grid.SetRow(headerBorder, 0);
            rootGrid.Children.Add(headerBorder);

            // Tab Control
            mainTabs = new TabControl {
                Background = new SolidColorBrush(Color.FromRgb(12, 16, 26)),
                BorderThickness = new Thickness(0), Margin = new Thickness(15)
            };

            mainTabs.Items.Add(BuildWorkflowStudioTab());
            mainTabs.Items.Add(BuildTerminalTab());
            mainTabs.Items.Add(BuildLogsTab());
            mainTabs.Items.Add(BuildManifestoTab());

            Grid.SetRow(mainTabs, 1);
            rootGrid.Children.Add(mainTabs);

            Content = rootGrid;
        }

        // ==========================================
        // TAB 1: n8n-STYLE WORKFLOW CANVAS & INSPECTOR
        // ==========================================
        private TabItem BuildWorkflowStudioTab()
        {
            var tab = new TabItem { Header = "⚡ استودیو گردش کار تعاملی (n8n Realtime Canvas)" };
            var grid = new Grid();
            grid.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) }); // Canvas
            grid.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(420) }); // n8n Inspector Drawer

            // Left Canvas Container
            var canvasBorder = new Border {
                Background = new SolidColorBrush(Color.FromRgb(9, 13, 22)),
                BorderBrush = new SolidColorBrush(Color.FromArgb(50, 255, 255, 255)),
                BorderThickness = new Thickness(1), CornerRadius = new CornerRadius(16),
                ClipToBounds = true, Margin = new Thickness(0, 0, 12, 0)
            };

            workflowCanvas = new Canvas { ClipToBounds = true };
            workflowCanvas.SizeChanged += (s, e) => RenderWorkflowConnections();
            canvasBorder.Child = workflowCanvas;

            // Render Nodes into Canvas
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

            // Right Inspector Drawer
            inspectorDrawer = new Border {
                Background = new SolidColorBrush(Color.FromRgb(17, 24, 39)),
                BorderBrush = new SolidColorBrush(Color.FromArgb(60, 255, 255, 255)),
                BorderThickness = new Thickness(1.5), CornerRadius = new CornerRadius(16),
                Padding = new Thickness(18)
            };
            var inspSp = new StackPanel();

            var topDock = new DockPanel { Margin = new Thickness(0, 0, 0, 15) };
            var titleSp = new StackPanel();
            inspNodeTitle = new TextBlock { Text = "Schedule Trigger", FontSize = 14, FontWeight = FontWeights.Bold, Foreground = Brushes.White };
            inspNodeType = new TextBlock { Text = "n8n-nodes-base.cronTrigger", FontSize = 10, Foreground = new SolidColorBrush(Color.FromRgb(148, 163, 184)), FontFamily = new FontFamily("JetBrains Mono, Consolas") };
            titleSp.Children.Add(inspNodeTitle);
            titleSp.Children.Add(inspNodeType);
            topDock.Children.Add(titleSp);
            inspSp.Children.Add(topDock);

            // Tabs for Drawer
            var tabSp = new StackPanel { Orientation = Orientation.Horizontal, Margin = new Thickness(0, 0, 0, 12) };
            var btnTabOut = CreateStyledButton("خروجی (OUTPUT)", Color.FromRgb(56, 189, 248), (s, e) => SwitchInspectorTab("output"));
            var btnTabIn = CreateStyledButton("ورودی (INPUT)", Color.FromRgb(30, 41, 59), (s, e) => SwitchInspectorTab("input"));
            var btnTabParams = CreateStyledButton("پارامترها", Color.FromRgb(30, 41, 59), (s, e) => SwitchInspectorTab("params"));
            tabSp.Children.Add(btnTabOut);
            tabSp.Children.Add(btnTabIn);
            tabSp.Children.Add(btnTabParams);
            inspSp.Children.Add(tabSp);

            txtInspJson = new TextBox {
                Background = new SolidColorBrush(Color.FromRgb(9, 13, 22)),
                Foreground = new SolidColorBrush(Color.FromRgb(165, 180, 252)),
                FontFamily = new FontFamily("JetBrains Mono, Consolas"),
                FontSize = 10, TextWrapping = TextWrapping.Wrap,
                IsReadOnly = true, Height = 380, Padding = new Thickness(12),
                BorderBrush = new SolidColorBrush(Color.FromArgb(60, 255, 255, 255)),
                VerticalScrollBarVisibility = ScrollBarVisibility.Auto
            };
            inspSp.Children.Add(txtInspJson);

            var btnTestStep = CreateStyledButton("⚡ تست اختصاصی این نود (Test Step)", Color.FromRgb(56, 189, 248), (s, e) => TestSingleWorkflowNode());
            btnTestStep.Margin = new Thickness(0, 14, 0, 0);
            btnTestStep.Padding = new Thickness(14, 8, 14, 8);
            inspSp.Children.Add(btnTestStep);

            inspectorDrawer.Child = inspSp;
            Grid.SetColumn(inspectorDrawer, 1);
            grid.Children.Add(inspectorDrawer);

            tab.Content = grid;

            // Default Select First Node
            SelectWorkflowNode(wfNodes[0]);
            return tab;
        }

        private Border CreateNodeCard(WorkflowNode node)
        {
            var b = new Border {
                Width = 240,
                Background = new SolidColorBrush(Color.FromRgb(21, 29, 46)),
                BorderBrush = new SolidColorBrush(Color.FromArgb(60, 255, 255, 255)),
                BorderThickness = new Thickness(1.5),
                CornerRadius = new CornerRadius(12),
                Cursor = Cursors.Hand
            };
            b.Effect = new DropShadowEffect { Color = Colors.Black, BlurRadius = 15, Opacity = 0.5 };

            var sp = new StackPanel();

            // Top colored accent strip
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
                Foreground = Brushes.White, VerticalAlignment = VerticalAlignment.Center
            };
            headRow.Children.Add(lblTitle);
            body.Children.Add(headRow);

            var lblDesc = new TextBlock {
                Text = node.Description, FontSize = 9, Foreground = new SolidColorBrush(Color.FromRgb(148, 163, 184)),
                TextWrapping = TextWrapping.Wrap, Margin = new Thickness(0, 0, 0, 8), LineHeight = 14
            };
            body.Children.Add(lblDesc);

            var footRow = new DockPanel();
            node.ChipText = new TextBlock {
                Text = "● آماده", FontSize = 9, FontFamily = new FontFamily("JetBrains Mono, Consolas"),
                Foreground = new SolidColorBrush(Color.FromRgb(148, 163, 184)), FontWeight = FontWeights.Bold
            };
            DockPanel.SetDock(node.ChipText, Dock.Left);
            footRow.Children.Add(node.ChipText);

            var lblModel = new TextBlock {
                Text = node.Model, FontSize = 8.5, Foreground = new SolidColorBrush(Color.FromRgb(100, 116, 139)),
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

                double x1 = f.X + 240; // right edge of card
                double y1 = f.Y + 45;
                double x2 = t.X;       // left edge of card
                double y2 = t.Y + 45;

                double dx = Math.Abs(x2 - x1) * 0.55;

                var fig = new PathFigure { StartPoint = new Point(x1, y1) };
                fig.Segments.Add(new BezierSegment(new Point(x1 + dx, y1), new Point(x2 - dx, y2), new Point(x2, y2), true));

                var geo = new PathGeometry();
                geo.Figures.Add(fig);

                if (edge.WirePath == null)
                {
                    edge.WirePath = new System.Windows.Shapes.Path {
                        Stroke = new SolidColorBrush(Color.FromArgb(70, 99, 102, 241)),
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
                if (n.CardBorder != null) n.CardBorder.BorderBrush = new SolidColorBrush(Color.FromArgb(60, 255, 255, 255));
            }
            if (node.CardBorder != null)
            {
                node.CardBorder.BorderBrush = new SolidColorBrush(Color.FromRgb(56, 189, 248));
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
            txtWfStatus.Foreground = new SolidColorBrush(Color.FromRgb(56, 189, 248));

            // Set all chips to running
            foreach (var n in wfNodes)
            {
                n.ChipText.Text = "⏳ Running...";
                n.ChipText.Foreground = new SolidColorBrush(Color.FromRgb(56, 189, 248));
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

                        Dispatcher.Invoke((Action)(() => {
                            foreach (var n in wfNodes)
                            {
                                if (steps.ContainsKey(n.Id))
                                {
                                    var stepData = (Dictionary<string, object>)steps[n.Id];
                                    int dur = Convert.ToInt32(stepData["duration_ms"]);
                                    n.ChipText.Text = string.Format("✓ {0}ms", dur);
                                    n.ChipText.Foreground = new SolidColorBrush(Color.FromRgb(16, 185, 129));
                                    n.CardBorder.BorderBrush = new SolidColorBrush(Color.FromRgb(16, 185, 129));

                                    n.InputJson = js.Serialize(stepData["input"]);
                                    n.OutputJson = js.Serialize(stepData["output"]);
                                }
                            }

                            txtWfStatus.Text = string.Format("✓ موفقیت ۱۰۰٪ (زمان: {0:F1}s)", totalMs / 1000.0);
                            txtWfStatus.Foreground = new SolidColorBrush(Color.FromRgb(16, 185, 129));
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
                            selectedWfNode.ChipText.Foreground = new SolidColorBrush(Color.FromRgb(16, 185, 129));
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
        // TAB 2: TERMINAL & VOICE REASONING
        // ==========================================
        private TabItem BuildTerminalTab()
        {
            var tab = new TabItem { Header = "🎙️ ترمینال دستورات و هوش صوتی" };
            var grid = new Grid { Margin = new Thickness(10) };
            grid.RowDefinitions.Add(new RowDefinition { Height = GridLength.Auto });
            grid.RowDefinitions.Add(new RowDefinition { Height = new GridLength(1, GridUnitType.Star) });

            var inputBorder = new Border {
                Background = new SolidColorBrush(Color.FromRgb(17, 24, 39)),
                BorderBrush = new SolidColorBrush(Color.FromArgb(60, 255, 255, 255)),
                BorderThickness = new Thickness(1), CornerRadius = new CornerRadius(14),
                Padding = new Thickness(12), Margin = new Thickness(0, 0, 0, 15)
            };
            var inputDock = new DockPanel();

            var btnSend = CreateStyledButton("ارسال دستور و استنتاج زنده", Color.FromRgb(255, 109, 90), (s, e) => SendTerminalCommand());
            btnSend.Padding = new Thickness(16, 8, 16, 8);
            DockPanel.SetDock(btnSend, Dock.Right);
            inputDock.Children.Add(btnSend);

            txtCmdInput = new TextBox {
                Background = new SolidColorBrush(Color.FromRgb(9, 13, 22)),
                Foreground = Brushes.White, FontSize = 12,
                BorderThickness = new Thickness(0), Padding = new Thickness(8),
                VerticalAlignment = VerticalAlignment.Center
            };
            txtCmdInput.KeyDown += (s, e) => { if (e.Key == Key.Enter) SendTerminalCommand(); };
            inputDock.Children.Add(txtCmdInput);

            inputBorder.Child = inputDock;
            Grid.SetRow(inputBorder, 0);
            grid.Children.Add(inputBorder);

            txtTermOutput = new TextBox {
                Background = new SolidColorBrush(Color.FromRgb(9, 13, 22)),
                Foreground = new SolidColorBrush(Color.FromRgb(226, 232, 240)),
                FontFamily = new FontFamily("JetBrains Mono, Vazirmatn, Consolas"),
                FontSize = 11, TextWrapping = TextWrapping.Wrap,
                IsReadOnly = true, Padding = new Thickness(15),
                BorderBrush = new SolidColorBrush(Color.FromArgb(60, 255, 255, 255)),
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
                        txtTermOutput.AppendText(string.Format("⚠️ خطا در پردازش: {0}\n\n", ex.Message));
                        txtTermOutput.ScrollToEnd();
                    }));
                }
            });
        }

        // ==========================================
        // TAB 3: 24/7 COGNITIVE STREAM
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
        // TAB 4: STRATEGIC MANIFESTO
        // ==========================================
        private TabItem BuildManifestoTab()
        {
            var tab = new TabItem { Header = "🧠 منشور رفتاری و کالیبراسیون هوش" };
            var tb = new TextBox {
                Background = new SolidColorBrush(Color.FromRgb(17, 24, 39)),
                Foreground = new SolidColorBrush(Color.FromRgb(248, 250, 252)),
                FontFamily = new FontFamily("Vazirmatn, Segoe UI"),
                FontSize = 11, TextWrapping = TextWrapping.Wrap,
                IsReadOnly = true, Padding = new Thickness(20),
                BorderThickness = new Thickness(0),
                VerticalScrollBarVisibility = ScrollBarVisibility.Auto,
                Text =
@"========================================================================================
   منشور اخلاقی، منطقی و کالیبراسیون هوش ارکستراتور پلتفرم IBO-TS (نسخه n8n Engine WPF)
========================================================================================

۱. اصل بنیادین عدم مداخله در استراتژی و نسبت ریسک به ریوارد (RR):
   - هسته سیگنال‌دهی، فیلترهای اسکنر، نسبت ریسک به ریوارد و شروط ورود/خروج کاملاً خط قرمز بوده و
     ارکستراتور تحت هیچ شرایطی حق اعمال کوچک‌ترین تغییر در فرمول‌های محاسباتی ترید را ندارد.

۲. گردش کار زنجیره‌ای واقعی (Realtime n8n Workflow Grid):
   - اجرای مرحله‌به‌مرحله با عبور واقعی داده‌های JSON میان نودها:
     تریگر ۳۰ ثانیه‌ای -> رصد ۱۸ صرافی -> نگهبان دیتابیس -> گیت ریسک -> جراح کد -> هوش Nemotron -> نشر سئو -> رله تلگرام.

۳. استخر هوش مصنوعی چند-مدلی با چرخش خودکار کلیدها (Multi-Model Pool):
   - ۹ کلید فعال Google AI Studio، OpenRouter و HuggingFace با قابلیت چرخش بلافاصله در خطای لیمیت (HTTP 429).

۴. اصل اولویت تست در محیط سایه (Localhost Shadow First):
   - کلیه بهبودهای طراحی، سرعت، بهینه‌سازی دیتابیس و سئو باید ابتدا در محیط محلی تست شده و پس از
     احراز برتری قطعی در شاخص‌های کیفی، در پروداکشن ادغام گردند."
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
                            if (data.ContainsKey("logs"))
                            {
                                var logsList = (object[])data["logs"];
                                logsPanel.Children.Clear();
                                foreach (var item in logsList)
                                {
                                    var dict = (Dictionary<string, object>)item;
                                    var logBorder = new Border {
                                        Background = new SolidColorBrush(Color.FromRgb(17, 24, 39)),
                                        BorderBrush = new SolidColorBrush(Color.FromRgb(255, 109, 90)),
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
