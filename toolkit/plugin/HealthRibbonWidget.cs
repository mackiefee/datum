using System;
using System.Collections.Generic;
using System.IO;
using System.Runtime.InteropServices;
using System.Text;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Media;
using System.Windows.Threading;
using Autodesk.Revit.DB;
using Autodesk.Revit.UI;

namespace DatumToolkit
{
    /// <summary>Runs ribbon widget clicks inside a valid Revit API ExternalEvent context.</summary>
    public class ToolActionHandler : IExternalEventHandler
    {
        public static ExternalEvent Event;
        private static readonly Queue<string> Pending = new Queue<string>();

        public static void Init()
        {
            if (Event == null)
                Event = ExternalEvent.Create(new ToolActionHandler());
        }

        public static void Request(string key)
        {
            lock (Pending) { Pending.Enqueue(key); }
            if (Event != null) Event.Raise();
        }

        public void Execute(UIApplication app)
        {
            string key = null;
            lock (Pending) { if (Pending.Count > 0) key = Pending.Dequeue(); }
            while (key != null)
            {
                PythonRunner.RunPin(app, key);
                lock (Pending) { key = Pending.Count > 0 ? Pending.Dequeue() : null; }
            }
        }

        public string GetName() { return "Datum Bento Ribbon Action"; }
    }

    internal static class SyncGuardState
    {
        public static DateTime LastSyncUtc = DateTime.MinValue;
        public static DateTime LastSaveUtc = DateTime.MinValue;
        public static DateTime DocOpenedUtc = DateTime.MinValue;
        public static bool IsWorkshared = false;
        public static string DocTitle = "";

        public static void MarkOpened(Document doc)
        {
            DocOpenedUtc = DateTime.UtcNow;
            if (doc != null)
            {
                IsWorkshared = doc.IsWorkshared;
                DocTitle = doc.Title ?? "";
            }
            LastSyncUtc = DateTime.MinValue;
            LastSaveUtc = DateTime.MinValue;
        }

        public static void MarkSynced()
        {
            LastSyncUtc = DateTime.UtcNow;
            LastSaveUtc = DateTime.UtcNow;
        }

        public static void MarkSaved()
        {
            LastSaveUtc = DateTime.UtcNow;
        }
    }

    /// <summary>Adaptive Light/Dark Apple-style Bento strip rendered directly inside the Revit "Model Health" RibbonPanel.</summary>
    public class HealthRibbonWidget : Border
    {
        private static readonly string[] Keys = new string[]
        {
            "filesize", "warnings", "imports", "inplace", "offsheet", "groups", "rooms", "options", "dups", "filters",
            "templates", "patterns", "links", "unpinned", "emptysheets", "notemplate", "unusedfam", "clashes", "views", "families"
        };

        private static readonly string[] ShortLabels = new string[]
        {
            "MB size", "warnings", "CAD", "in-place", "off sheet", "groups", "unplaced", "options", "duplicates", "filters",
            "templates", "patterns", "link issues", "unpinned", "empty sht", "no templ", "unused fam", "clashes", "heavy view", "max family"
        };

        private readonly TextBlock _capText = new TextBlock();
        private readonly Border _scoreBadge = new Border();
        private readonly TextBlock _scoreText = new TextBlock();
        private readonly TextBlock _docText = new TextBlock();
        private readonly TextBlock _timeText = new TextBlock();
        private readonly WrapPanel _grid = new WrapPanel();
        private readonly Dictionary<string, CardRefs> _cards = new Dictionary<string, CardRefs>();
        private readonly DispatcherTimer _timer = new DispatcherTimer();
        private DateTime _lastWrite = DateTime.MinValue;
        private bool _isDark = false;
        private int _scorePct = -1;

        private class CardRefs
        {
            public Border Root;
            public TextBlock Value;
            public TextBlock Label;
            public Border Track;
            public Border Bar;
            public string Level = "info";
            public double Frac = 0.0;
        }

        internal static SolidColorBrush B(string hex)
        {
            return new SolidColorBrush((System.Windows.Media.Color)ColorConverter.ConvertFromString(hex));
        }

        public static bool DetectDarkRibbon()
        {
            try
            {
                var ribbon = Autodesk.Windows.ComponentManager.Ribbon;
                if (ribbon != null)
                {
                    SolidColorBrush sb = ribbon.Background as SolidColorBrush;
                    if (sb == null)
                    {
                        DependencyObject p = VisualTreeHelper.GetParent(ribbon);
                        while (p != null && sb == null)
                        {
                            System.Windows.Controls.Control c = p as System.Windows.Controls.Control;
                            if (c != null) sb = c.Background as SolidColorBrush;
                            p = VisualTreeHelper.GetParent(p);
                        }
                    }
                    if (sb != null && sb.Color.A > 20)
                    {
                        double lum = 0.299 * sb.Color.R + 0.587 * sb.Color.G + 0.114 * sb.Color.B;
                        return lum < 128.0;
                    }
                }
            }
            catch { }
            return false;
        }

        public static string FilePath
        {
            get { return Path.Combine(PythonRunner.ToolkitDataDir, "health_pane.tsv"); }
        }

        public HealthRibbonWidget()
        {
            BorderThickness = new Thickness(1);
            CornerRadius = new CornerRadius(10);
            Margin = new Thickness(4, 3, 4, 3);
            Padding = new Thickness(10, 5, 8, 5);
            Height = 82;
            VerticalAlignment = VerticalAlignment.Center;

            System.Windows.Controls.Grid root = new System.Windows.Controls.Grid();
            root.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });
            root.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });

            // Left column: MODEL HEALTH + Score Pill + Doc + Run audit
            StackPanel left = new StackPanel
            {
                VerticalAlignment = VerticalAlignment.Center,
                Margin = new Thickness(0, 0, 10, 0),
                Width = 116
            };

            DockPanel topRow = new DockPanel();
            _scoreBadge.CornerRadius = new CornerRadius(6);
            _scoreBadge.Padding = new Thickness(5, 1, 5, 1);
            _scoreBadge.Margin = new Thickness(4, 0, 0, 0);
            _scoreBadge.VerticalAlignment = VerticalAlignment.Center;
            _scoreBadge.Visibility = System.Windows.Visibility.Collapsed;
            _scoreText.FontFamily = new FontFamily("Segoe UI");
            _scoreText.FontSize = 9.0;
            _scoreText.FontWeight = FontWeights.Bold;
            _scoreBadge.Child = _scoreText;
            DockPanel.SetDock(_scoreBadge, Dock.Right);
            topRow.Children.Add(_scoreBadge);

            _capText.Text = "MODEL HEALTH";
            _capText.FontFamily = new FontFamily("Segoe UI");
            _capText.FontSize = 9.0;
            _capText.FontWeight = FontWeights.SemiBold;
            _capText.VerticalAlignment = VerticalAlignment.Center;
            topRow.Children.Add(_capText);

            _docText.Text = "Not audited";
            _docText.FontFamily = new FontFamily("Segoe UI");
            _docText.FontSize = 10.5;
            _docText.FontWeight = FontWeights.SemiBold;
            _docText.TextTrimming = TextTrimming.CharacterEllipsis;
            _docText.Margin = new Thickness(0, 1, 0, 0);

            _timeText.Text = "";
            _timeText.FontFamily = new FontFamily("Segoe UI");
            _timeText.FontSize = 9.5;
            _timeText.Margin = new Thickness(0, 0, 0, 5);

            Border runBtn = new Border
            {
                CornerRadius = new CornerRadius(11),
                Background = B("#0071E3"),
                Padding = new Thickness(9, 4, 9, 4),
                HorizontalAlignment = HorizontalAlignment.Left,
                Cursor = Cursors.Hand,
                ToolTip = "Run Model Health Audit"
            };
            TextBlock runLbl = new TextBlock
            {
                Text = "\u25B6  Run audit",
                FontFamily = new FontFamily("Segoe UI"),
                FontSize = 10.5,
                FontWeight = FontWeights.SemiBold,
                Foreground = B("#FFFFFF")
            };
            runBtn.Child = runLbl;
            runBtn.MouseEnter += delegate { runBtn.Background = B("#2997FF"); };
            runBtn.MouseLeave += delegate { runBtn.Background = B("#0071E3"); };
            runBtn.MouseLeftButtonUp += delegate { ToolActionHandler.Request("audit"); };

            left.Children.Add(topRow);
            left.Children.Add(_docText);
            left.Children.Add(_timeText);
            left.Children.Add(runBtn);
            System.Windows.Controls.Grid.SetColumn(left, 0);
            root.Children.Add(left);

            // Right column: 2 rows x 10 columns = 20 Bento metric cards with 1-Click Drill-Down
            _grid.Orientation = Orientation.Horizontal;
            _grid.VerticalAlignment = VerticalAlignment.Center;
            _grid.MaxWidth = 10 * 93;

            for (int i = 0; i < Keys.Length; i++)
            {
                _grid.Children.Add(CreateCard(Keys[i], ShortLabels[i]));
            }

            System.Windows.Controls.Grid.SetColumn(_grid, 1);
            root.Children.Add(_grid);
            Child = root;

            ApplyTheme(DetectDarkRibbon());

            Loaded += delegate { ApplyTheme(DetectDarkRibbon()); Reload(true); _timer.Start(); };
            Unloaded += delegate { _timer.Stop(); };
            _timer.Interval = TimeSpan.FromSeconds(2);
            _timer.Tick += delegate
            {
                bool dark = DetectDarkRibbon();
                if (dark != _isDark) ApplyTheme(dark);
                Reload(false);
            };
        }

        private void ApplyTheme(bool dark)
        {
            _isDark = dark;
            if (dark)
            {
                Background = B("#141416");
                BorderBrush = B("#2C2C2E");
                _capText.Foreground = B("#8E8E93");
                _docText.Foreground = B("#E5E5EA");
                _timeText.Foreground = B("#6E6E73");
            }
            else
            {
                Background = B("#F5F5F7");
                BorderBrush = B("#D1D1D6");
                _capText.Foreground = B("#6E6E73");
                _docText.Foreground = B("#1D1D1F");
                _timeText.Foreground = B("#86868B");
            }

            foreach (CardRefs cr in _cards.Values)
            {
                StyleCard(cr);
            }
            UpdateScoreBadge();
        }

        private void UpdateScoreBadge()
        {
            if (_scorePct < 0)
            {
                _scoreBadge.Visibility = System.Windows.Visibility.Collapsed;
                return;
            }
            _scoreBadge.Visibility = System.Windows.Visibility.Visible;
            string grade = _scorePct >= 90 ? "A" : (_scorePct >= 75 ? "B" : (_scorePct >= 55 ? "C" : "D"));
            _scoreText.Text = _scorePct + "% \u00B7 " + grade;

            string bg, fg;
            if (_scorePct >= 80)
            {
                bg = _isDark ? "#133622" : "#DCFCE7";
                fg = _isDark ? "#34C759" : "#15803D";
            }
            else if (_scorePct >= 55)
            {
                bg = _isDark ? "#3A2D0B" : "#FEF3C7";
                fg = _isDark ? "#FFD60A" : "#B45309";
            }
            else
            {
                bg = _isDark ? "#3D1518" : "#FEE2E2";
                fg = _isDark ? "#FF6B6B" : "#B91C1C";
            }
            _scoreBadge.Background = B(bg);
            _scoreText.Foreground = B(fg);
            _scoreBadge.ToolTip = "Model Health Score: " + _scorePct + "% (" + grade + ")";
        }

        private void StyleCard(CardRefs cr)
        {
            if (_isDark)
            {
                cr.Root.Background = B("#1E1E22");
                cr.Root.BorderBrush = B("#2C2C2E");
                cr.Label.Foreground = B("#98989D");
                cr.Track.Background = B("#2C2C2E");
            }
            else
            {
                cr.Root.Background = B("#FFFFFF");
                cr.Root.BorderBrush = B("#E5E5EA");
                cr.Label.Foreground = B("#6E6E73");
                cr.Track.Background = B("#E5E5EA");
            }
            ApplyLevelColors(cr);
        }

        private void ApplyLevelColors(CardRefs cr)
        {
            string fg, bar;
            if (_isDark)
            {
                fg = "#F5F5F7"; bar = "#0A84FF";
                if (cr.Level == "warn") { fg = "#FFD60A"; bar = "#FFD60A"; }
                else if (cr.Level == "bad") { fg = "#FF6B6B"; bar = "#FF6B6B"; }
                else if (cr.Level == "info") { fg = "#8E8E93"; bar = "#48484A"; }
            }
            else
            {
                fg = "#1D1D1F"; bar = "#0071E3";
                if (cr.Level == "warn") { fg = "#B26B00"; bar = "#F59E0B"; }
                else if (cr.Level == "bad") { fg = "#D70015"; bar = "#FF3B30"; }
                else if (cr.Level == "info") { fg = "#86868B"; bar = "#C7C7CC"; }
            }
            cr.Value.Foreground = B(fg);
            cr.Bar.Background = B(bar);
            cr.Bar.Width = cr.Frac > 0 ? Math.Max(3.0, Math.Min(1.0, cr.Frac) * 72.0) : 0.0;
        }

        private Border CreateCard(string key, string shortLabel)
        {
            Border card = new Border
            {
                Width = 88,
                Height = 31,
                Margin = new Thickness(2.5, 2, 2.5, 2),
                Padding = new Thickness(7, 3, 7, 3),
                CornerRadius = new CornerRadius(7),
                BorderThickness = new Thickness(1),
                Cursor = Cursors.Hand,
                ToolTip = shortLabel + " — click for details"
            };

            CardRefs cr = new CardRefs { Root = card };

            card.MouseEnter += delegate
            {
                card.Background = B(_isDark ? "#27272C" : "#F2F2F7");
                card.BorderBrush = B(_isDark ? "#3A3A3C" : "#C7C7CC");
            };
            card.MouseLeave += delegate
            {
                card.Background = B(_isDark ? "#1E1E22" : "#FFFFFF");
                card.BorderBrush = B(_isDark ? "#2C2C2E" : "#E5E5EA");
            };
            card.MouseLeftButtonUp += delegate { ToolActionHandler.Request("health:" + key); };

            System.Windows.Controls.Grid g = new System.Windows.Controls.Grid();
            g.RowDefinitions.Add(new RowDefinition { Height = new GridLength(1, GridUnitType.Star) });
            g.RowDefinitions.Add(new RowDefinition { Height = GridLength.Auto });

            StackPanel top = new StackPanel
            {
                Orientation = Orientation.Horizontal,
                VerticalAlignment = VerticalAlignment.Center
            };

            TextBlock val = new TextBlock
            {
                Text = "\u2013",
                FontFamily = new FontFamily("Segoe UI"),
                FontSize = 12.0,
                FontWeight = FontWeights.SemiBold,
                VerticalAlignment = VerticalAlignment.Bottom,
                Margin = new Thickness(0, 0, 4, 0)
            };

            TextBlock lbl = new TextBlock
            {
                Text = shortLabel,
                FontFamily = new FontFamily("Segoe UI"),
                FontSize = 9.5,
                TextTrimming = TextTrimming.CharacterEllipsis,
                VerticalAlignment = VerticalAlignment.Bottom,
                MaxWidth = 50
            };

            top.Children.Add(val);
            top.Children.Add(lbl);
            System.Windows.Controls.Grid.SetRow(top, 0);
            g.Children.Add(top);

            System.Windows.Controls.Grid trackGrid = new System.Windows.Controls.Grid { Height = 2, Margin = new Thickness(0, 2, 0, 0) };
            Border trackBg = new Border { CornerRadius = new CornerRadius(1) };
            trackGrid.Children.Add(trackBg);
            Border fill = new Border
            {
                CornerRadius = new CornerRadius(1),
                HorizontalAlignment = HorizontalAlignment.Left,
                Width = 0
            };
            trackGrid.Children.Add(fill);
            System.Windows.Controls.Grid.SetRow(trackGrid, 1);
            g.Children.Add(trackGrid);

            card.Child = g;
            cr.Value = val;
            cr.Label = lbl;
            cr.Track = trackBg;
            cr.Bar = fill;
            _cards[key] = cr;
            return card;
        }

        private void Reload(bool force)
        {
            try
            {
                if (!File.Exists(FilePath)) return;
                DateTime wt = File.GetLastWriteTimeUtc(FilePath);
                if (!force && wt == _lastWrite) return;
                _lastWrite = wt;

                string[] lines = File.ReadAllText(FilePath, Encoding.UTF8).Split('\n');
                if (lines.Length == 0) return;

                string[] head = lines[0].Split('\t');
                if (head.Length > 0 && head[0].Length > 0) _docText.Text = head[0];
                string meta = head.Length > 1 ? head[1] : "";
                if (head.Length > 2 && head[2].Length > 0) meta += (meta.Length > 0 ? " \u00B7 " : "") + head[2];
                _timeText.Text = meta;

                int totalScored = 0;
                double earned = 0;

                for (int i = 1; i < lines.Length; i++)
                {
                    string[] f = lines[i].TrimEnd('\r').Split('\t');
                    if (f.Length < 6) continue;
                    CardRefs cr;
                    if (!_cards.TryGetValue(f[0], out cr)) continue;

                    string val = f[1];
                    string fullLabel = f[2];
                    string level = f[3];
                    string sub = f[4];
                    double frac = 0;
                    double.TryParse(f[5], System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out frac);

                    cr.Level = level;
                    cr.Frac = frac;
                    cr.Value.Text = val;
                    ApplyLevelColors(cr);
                    cr.Root.ToolTip = fullLabel + ": " + val + (sub.Length > 0 ? " (" + sub + ")" : "") + "\nClick to inspect elements in Datum";

                    if (level == "ok" || level == "warn" || level == "bad")
                    {
                        totalScored++;
                        if (level == "ok") earned += 1.0;
                        else if (level == "warn") earned += 0.55;
                    }
                }

                _scorePct = totalScored > 0 ? (int)Math.Round((earned / totalScored) * 100.0) : -1;
                UpdateScoreBadge();
            }
            catch (Exception ex)
            {
                PythonRunner.Log("HealthRibbonWidget.Reload: " + ex.Message);
            }
        }
    }

    /// <summary>Adaptive Light/Dark Apple-style Datum Search Bar + Team & Crash Guard widget.</summary>
    public class WorkspaceRibbonWidget : Border
    {
        [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Auto)]
        private class MEMORYSTATUSEX
        {
            public uint dwLength;
            public uint dwMemoryLoad;
            public ulong ullTotalPhys;
            public ulong ullAvailPhys;
            public ulong ullTotalPageFile;
            public ulong ullAvailPageFile;
            public ulong ullTotalVirtual;
            public ulong ullAvailVirtual;
            public ulong ullAvailExtendedVirtual;
            public MEMORYSTATUSEX() { dwLength = (uint)Marshal.SizeOf(typeof(MEMORYSTATUSEX)); }
        }

        [DllImport("kernel32.dll", CharSet = CharSet.Auto, SetLastError = true)]
        private static extern bool GlobalMemoryStatusEx([In, Out] MEMORYSTATUSEX lpBuffer);

        private readonly Border _searchBox = new Border();
        private readonly System.Windows.Controls.TextBox _query = new System.Windows.Controls.TextBox();
        private readonly TextBlock _placeholder = new TextBlock();
        private readonly Border _goBtn = new Border();
        private readonly Border _aiBtn = new Border();
        private readonly Border _syncPill = new Border();
        private readonly TextBlock _syncDot = new TextBlock();
        private readonly TextBlock _syncText = new TextBlock();
        private readonly Border _ramPill = new Border();
        private readonly TextBlock _ramDot = new TextBlock();
        private readonly TextBlock _ramText = new TextBlock();
        private readonly Border _profCard = new Border();
        private readonly Border _profAvatar = new Border();
        private readonly TextBlock _profInit = new TextBlock();
        private readonly TextBlock _profName = new TextBlock();
        private readonly TextBlock _profEmail = new TextBlock();
        private readonly DispatcherTimer _timer = new DispatcherTimer();
        private DateTime _profLastWrite = DateTime.MinValue;
        private bool _isDark = false;

        public WorkspaceRibbonWidget()
        {
            BorderThickness = new Thickness(1);
            CornerRadius = new CornerRadius(10);
            Margin = new Thickness(4, 3, 4, 3);
            Padding = new Thickness(10, 7, 10, 7);
            Height = 82;
            MinWidth = 380;
            VerticalAlignment = VerticalAlignment.Center;

            System.Windows.Controls.Grid outer = new System.Windows.Controls.Grid();
            outer.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });
            outer.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });

            StackPanel root = new StackPanel { VerticalAlignment = VerticalAlignment.Center, Margin = new Thickness(0, 0, 10, 0) };

            // Row 1: Datum Spotlight Search Bar
            _searchBox.CornerRadius = new CornerRadius(8);
            _searchBox.BorderThickness = new Thickness(1);
            _searchBox.Height = 32;
            _searchBox.Padding = new Thickness(8, 0, 5, 0);
            _searchBox.Margin = new Thickness(0, 0, 0, 7);

            System.Windows.Controls.Grid sGrid = new System.Windows.Controls.Grid();
            sGrid.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });
            sGrid.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });
            sGrid.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });
            sGrid.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });

            TextBlock icon = new TextBlock
            {
                Text = "\uE721",
                FontFamily = new FontFamily("Segoe MDL2 Assets"),
                FontSize = 12,
                Foreground = HealthRibbonWidget.B("#8E8E93"),
                VerticalAlignment = VerticalAlignment.Center,
                Margin = new Thickness(0, 0, 6, 0)
            };
            System.Windows.Controls.Grid.SetColumn(icon, 0);
            sGrid.Children.Add(icon);

            System.Windows.Controls.Grid inputHost = new System.Windows.Controls.Grid { VerticalAlignment = VerticalAlignment.Center };
            _placeholder.Text = "Search Datum standards / AI\u2026";
            _placeholder.FontFamily = new FontFamily("Segoe UI");
            _placeholder.FontSize = 11;
            _placeholder.Foreground = HealthRibbonWidget.B("#8E8E93");
            _placeholder.VerticalAlignment = VerticalAlignment.Center;
            _placeholder.IsHitTestVisible = false;

            _query.FontFamily = new FontFamily("Segoe UI");
            _query.FontSize = 11.5;
            _query.BorderThickness = new Thickness(0);
            _query.Background = Brushes.Transparent;
            _query.VerticalAlignment = VerticalAlignment.Center;
            _query.Padding = new Thickness(0);
            _query.TextChanged += delegate
            {
                _placeholder.Visibility = string.IsNullOrEmpty(_query.Text) ? System.Windows.Visibility.Visible : System.Windows.Visibility.Collapsed;
            };
            _query.KeyDown += delegate(object s, KeyEventArgs e)
            {
                if (e.Key == Key.Enter)
                {
                    e.Handled = true;
                    if ((Keyboard.Modifiers & ModifierKeys.Control) == ModifierKeys.Control)
                        SubmitAi();
                    else
                        SubmitSearch();
                }
            };

            inputHost.Children.Add(_placeholder);
            inputHost.Children.Add(_query);
            System.Windows.Controls.Grid.SetColumn(inputHost, 1);
            sGrid.Children.Add(inputHost);

            _goBtn.CornerRadius = new CornerRadius(6);
            _goBtn.Background = HealthRibbonWidget.B("#0071E3");
            _goBtn.Padding = new Thickness(7, 3, 7, 3);
            _goBtn.Margin = new Thickness(0, 0, 4, 0);
            _goBtn.VerticalAlignment = VerticalAlignment.Center;
            _goBtn.Cursor = Cursors.Hand;
            _goBtn.ToolTip = "Search in Datum Palette (Enter)";
            _goBtn.Child = new TextBlock
            {
                Text = "Find",
                FontFamily = new FontFamily("Segoe UI"),
                FontSize = 10,
                FontWeight = FontWeights.SemiBold,
                Foreground = Brushes.White
            };
            _goBtn.MouseEnter += delegate { _goBtn.Background = HealthRibbonWidget.B("#2997FF"); };
            _goBtn.MouseLeave += delegate { _goBtn.Background = HealthRibbonWidget.B("#0071E3"); };
            _goBtn.MouseLeftButtonUp += delegate { SubmitSearch(); };
            System.Windows.Controls.Grid.SetColumn(_goBtn, 2);
            sGrid.Children.Add(_goBtn);

            _aiBtn.CornerRadius = new CornerRadius(6);
            _aiBtn.Background = HealthRibbonWidget.B("#5E5CE6");
            _aiBtn.Padding = new Thickness(7, 3, 7, 3);
            _aiBtn.VerticalAlignment = VerticalAlignment.Center;
            _aiBtn.Cursor = Cursors.Hand;
            _aiBtn.ToolTip = "Open Datum AI Chat (Ctrl+Enter)";
            _aiBtn.Child = new TextBlock
            {
                Text = "\u2728 AI",
                FontFamily = new FontFamily("Segoe UI"),
                FontSize = 10,
                FontWeight = FontWeights.SemiBold,
                Foreground = Brushes.White
            };
            _aiBtn.MouseEnter += delegate { _aiBtn.Background = HealthRibbonWidget.B("#7D7AFF"); };
            _aiBtn.MouseLeave += delegate { _aiBtn.Background = HealthRibbonWidget.B("#5E5CE6"); };
            _aiBtn.MouseLeftButtonUp += delegate { SubmitAi(); };
            System.Windows.Controls.Grid.SetColumn(_aiBtn, 3);
            sGrid.Children.Add(_aiBtn);

            _searchBox.Child = sGrid;
            root.Children.Add(_searchBox);

            // Row 2: Team & Crash Guard (Sync timer + Free RAM)
            System.Windows.Controls.Grid guards = new System.Windows.Controls.Grid();
            guards.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });
            guards.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(6) });
            guards.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });

            BuildPill(_syncPill, _syncDot, _syncText, "Click to Sync / Save active Revit project", delegate { ToolActionHandler.Request("sync"); });
            BuildPill(_ramPill, _ramDot, _ramText, "Available system RAM (recommended > 8 GB before batch PDF print)", null);

            System.Windows.Controls.Grid.SetColumn(_syncPill, 0);
            System.Windows.Controls.Grid.SetColumn(_ramPill, 2);
            guards.Children.Add(_syncPill);
            guards.Children.Add(_ramPill);
            root.Children.Add(guards);

            System.Windows.Controls.Grid.SetColumn(root, 0);
            outer.Children.Add(root);

            // Right column: User Profile Card (Google Avatar + Name + Email)
            _profCard.CornerRadius = new CornerRadius(9);
            _profCard.BorderThickness = new Thickness(1);
            _profCard.Padding = new Thickness(10, 6, 12, 6);
            _profCard.VerticalAlignment = VerticalAlignment.Center;
            _profCard.Cursor = Cursors.Hand;
            _profCard.MinWidth = 175;
            _profCard.MaxWidth = 250;
            _profCard.ToolTip = "Datum Account — click to sign in or switch account";
            _profCard.MouseLeftButtonUp += delegate { ToolActionHandler.Request("login"); };

            DockPanel pdp = new DockPanel();
            _profAvatar.Width = 34;
            _profAvatar.Height = 34;
            _profAvatar.CornerRadius = new CornerRadius(17);
            _profAvatar.Margin = new Thickness(0, 0, 9, 0);
            _profAvatar.Background = HealthRibbonWidget.B("#0071E3");
            _profInit.Text = "DT";
            _profInit.FontFamily = new FontFamily("Segoe UI");
            _profInit.FontSize = 12;
            _profInit.FontWeight = FontWeights.Bold;
            _profInit.Foreground = Brushes.White;
            _profInit.HorizontalAlignment = HorizontalAlignment.Center;
            _profInit.VerticalAlignment = VerticalAlignment.Center;
            _profAvatar.Child = _profInit;
            DockPanel.SetDock(_profAvatar, Dock.Left);
            pdp.Children.Add(_profAvatar);

            StackPanel pTxt = new StackPanel { VerticalAlignment = VerticalAlignment.Center };
            _profName.Text = "Sign in to Datum";
            _profName.FontFamily = new FontFamily("Segoe UI");
            _profName.FontSize = 11.5;
            _profName.FontWeight = FontWeights.SemiBold;
            _profName.TextTrimming = TextTrimming.CharacterEllipsis;

            _profEmail.Text = "Google account";
            _profEmail.FontFamily = new FontFamily("Segoe UI");
            _profEmail.FontSize = 10;
            _profEmail.TextTrimming = TextTrimming.CharacterEllipsis;
            _profEmail.Margin = new Thickness(0, 1, 0, 0);

            pTxt.Children.Add(_profName);
            pTxt.Children.Add(_profEmail);
            pdp.Children.Add(pTxt);
            _profCard.Child = pdp;

            System.Windows.Controls.Grid.SetColumn(_profCard, 1);
            outer.Children.Add(_profCard);

            Child = outer;

            ApplyTheme(HealthRibbonWidget.DetectDarkRibbon());
            RefreshGuards();

            Loaded += delegate { ApplyTheme(HealthRibbonWidget.DetectDarkRibbon()); RefreshGuards(); _timer.Start(); };
            Unloaded += delegate { _timer.Stop(); };
            _timer.Interval = TimeSpan.FromSeconds(3);
            _timer.Tick += delegate
            {
                bool dark = HealthRibbonWidget.DetectDarkRibbon();
                if (dark != _isDark) ApplyTheme(dark);
                RefreshGuards();
            };
        }

        private void BuildPill(Border pill, TextBlock dot, TextBlock lbl, string tip, Action onClick)
        {
            pill.CornerRadius = new CornerRadius(7);
            pill.BorderThickness = new Thickness(1);
            pill.Height = 27;
            pill.Padding = new Thickness(7, 0, 7, 0);
            pill.ToolTip = tip;
            if (onClick != null)
            {
                pill.Cursor = Cursors.Hand;
                pill.MouseLeftButtonUp += delegate { onClick(); };
            }

            StackPanel sp = new StackPanel { Orientation = Orientation.Horizontal, VerticalAlignment = VerticalAlignment.Center };
            dot.Text = "\u25CF";
            dot.FontSize = 8.5;
            dot.VerticalAlignment = VerticalAlignment.Center;
            dot.Margin = new Thickness(0, 0, 5, 0);

            lbl.FontFamily = new FontFamily("Segoe UI");
            lbl.FontSize = 10.5;
            lbl.FontWeight = FontWeights.SemiBold;
            lbl.VerticalAlignment = VerticalAlignment.Center;
            lbl.TextTrimming = TextTrimming.CharacterEllipsis;

            sp.Children.Add(dot);
            sp.Children.Add(lbl);
            pill.Child = sp;
        }

        private void SubmitSearch()
        {
            string q = (_query.Text ?? "").Trim();
            ToolActionHandler.Request("search:" + q);
        }

        private void SubmitAi()
        {
            string q = (_query.Text ?? "").Trim();
            ToolActionHandler.Request(q.Length > 0 ? "ai:" + q : "ai");
        }

        private void ApplyTheme(bool dark)
        {
            _isDark = dark;
            if (dark)
            {
                Background = HealthRibbonWidget.B("#141416");
                BorderBrush = HealthRibbonWidget.B("#2C2C2E");
                _searchBox.Background = HealthRibbonWidget.B("#1E1E22");
                _searchBox.BorderBrush = HealthRibbonWidget.B("#3A3A3C");
                _query.Foreground = HealthRibbonWidget.B("#F5F5F7");
                _query.CaretBrush = HealthRibbonWidget.B("#F5F5F7");
                _syncPill.Background = HealthRibbonWidget.B("#1E1E22");
                _syncPill.BorderBrush = HealthRibbonWidget.B("#2C2C2E");
                _ramPill.Background = HealthRibbonWidget.B("#1E1E22");
                _ramPill.BorderBrush = HealthRibbonWidget.B("#2C2C2E");
                _profCard.Background = HealthRibbonWidget.B("#1E1E22");
                _profCard.BorderBrush = HealthRibbonWidget.B("#2C2C2E");
                _profName.Foreground = HealthRibbonWidget.B("#F5F5F7");
                _profEmail.Foreground = HealthRibbonWidget.B("#8E8E93");
            }
            else
            {
                Background = HealthRibbonWidget.B("#F5F5F7");
                BorderBrush = HealthRibbonWidget.B("#D1D1D6");
                _searchBox.Background = HealthRibbonWidget.B("#FFFFFF");
                _searchBox.BorderBrush = HealthRibbonWidget.B("#D1D1D6");
                _query.Foreground = HealthRibbonWidget.B("#1D1D1F");
                _query.CaretBrush = HealthRibbonWidget.B("#1D1D1F");
                _syncPill.Background = HealthRibbonWidget.B("#FFFFFF");
                _syncPill.BorderBrush = HealthRibbonWidget.B("#E5E5EA");
                _ramPill.Background = HealthRibbonWidget.B("#FFFFFF");
                _ramPill.BorderBrush = HealthRibbonWidget.B("#E5E5EA");
                _profCard.Background = HealthRibbonWidget.B("#FFFFFF");
                _profCard.BorderBrush = HealthRibbonWidget.B("#E5E5EA");
                _profName.Foreground = HealthRibbonWidget.B("#1D1D1F");
                _profEmail.Foreground = HealthRibbonWidget.B("#6E6E73");
            }
            RefreshProfile();
            RefreshGuards();
        }

        private void RefreshProfile()
        {
            try
            {
                string profPath = Path.Combine(PythonRunner.ToolkitDataDir, "profile_info.tsv");
                if (!File.Exists(profPath)) return;
                DateTime wt = File.GetLastWriteTimeUtc(profPath);
                if (wt == _profLastWrite) return;
                _profLastWrite = wt;

                string[] f = File.ReadAllText(profPath, Encoding.UTF8).Split('\t');
                string name = f.Length > 0 ? f[0].Trim() : "";
                string email = f.Length > 1 ? f[1].Trim() : "";
                string role = f.Length > 2 ? f[2].Trim() : "";
                string avPath = f.Length > 3 ? f[3].Trim() : "";

                _profName.Text = name.Length > 0 ? name : "Sign in to Datum";
                _profEmail.Text = email.Length > 0 ? (role.Length > 0 ? email + " \u00B7 " + role : email) : "Google account";

                if (avPath.Length > 0 && File.Exists(avPath))
                {
                    try
                    {
                        var bi = new System.Windows.Media.Imaging.BitmapImage();
                        bi.BeginInit();
                        bi.CacheOption = System.Windows.Media.Imaging.BitmapCacheOption.OnLoad;
                        bi.UriSource = new Uri(avPath);
                        bi.EndInit();
                        var ib = new ImageBrush(bi) { Stretch = Stretch.UniformToFill };
                        _profAvatar.Background = ib;
                        _profInit.Visibility = System.Windows.Visibility.Collapsed;
                        return;
                    }
                    catch { }
                }

                _profAvatar.Background = HealthRibbonWidget.B("#0071E3");
                _profInit.Visibility = System.Windows.Visibility.Visible;
                string src = name.Length > 0 ? name : "DT";
                string[] parts = src.Split(new[] { ' ', '.' }, StringSplitOptions.RemoveEmptyEntries);
                _profInit.Text = parts.Length >= 2
                    ? (parts[0].Substring(0, 1) + parts[1].Substring(0, 1)).ToUpperInvariant()
                    : src.Substring(0, Math.Min(2, src.Length)).ToUpperInvariant();
            }
            catch { }
        }

        private void RefreshGuards()
        {
            RefreshProfile();
            // 1. Sync / Save Guard
            DateTime refTime = SyncGuardState.LastSyncUtc != DateTime.MinValue
                ? SyncGuardState.LastSyncUtc
                : (SyncGuardState.LastSaveUtc != DateTime.MinValue ? SyncGuardState.LastSaveUtc : SyncGuardState.DocOpenedUtc);

            string syncLabel = "Sync ready";
            string syncColor = _isDark ? "#34C759" : "#16A34A";

            if (refTime != DateTime.MinValue)
            {
                int mins = Math.Max(0, (int)(DateTime.UtcNow - refTime).TotalMinutes);
                string verb = SyncGuardState.LastSyncUtc != DateTime.MinValue
                    ? "Synced"
                    : (SyncGuardState.LastSaveUtc != DateTime.MinValue ? "Saved" : "Open");
                syncLabel = mins < 1 ? verb + " now" : (verb + " " + mins + "m");
                if (mins >= 60) syncColor = _isDark ? "#FF6B6B" : "#DC2626";
                else if (mins >= 30) syncColor = _isDark ? "#FFD60A" : "#D97706";
            }
            _syncDot.Foreground = HealthRibbonWidget.B(syncColor);
            _syncText.Text = syncLabel;
            _syncText.Foreground = HealthRibbonWidget.B(_isDark ? "#E5E5EA" : "#1D1D1F");

            // 2. RAM Guard
            try
            {
                MEMORYSTATUSEX ms = new MEMORYSTATUSEX();
                if (GlobalMemoryStatusEx(ms))
                {
                    double freeGb = ms.ullAvailPhys / (1024.0 * 1024.0 * 1024.0);
                    string ramColor = _isDark ? "#0A84FF" : "#0071E3";
                    if (freeGb < 4.0) ramColor = _isDark ? "#FF6B6B" : "#DC2626";
                    else if (freeGb < 8.0) ramColor = _isDark ? "#FFD60A" : "#D97706";
                    _ramDot.Foreground = HealthRibbonWidget.B(ramColor);
                    _ramText.Text = freeGb.ToString("0.0", System.Globalization.CultureInfo.InvariantCulture) + " GB free";
                    _ramText.Foreground = HealthRibbonWidget.B(_isDark ? "#E5E5EA" : "#1D1D1F");
                }
            }
            catch { }
        }
    }
}

