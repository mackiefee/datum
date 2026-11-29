using System;
using System.Collections.Generic;
using System.IO;
using System.Reflection;
using System.Text;
using System.Text.RegularExpressions;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using Autodesk.Revit.Attributes;
using Autodesk.Revit.DB;
using Autodesk.Revit.UI;
using Autodesk.Revit.UI.Events;

namespace DatumToolkit
{
    public class App : IExternalApplication
    {
        private static UIControlledApplication _uiControlledApp;
        private static bool _autoStartAttempted;

        public Result OnStartup(UIControlledApplication application)
        {
            _uiControlledApp = application;
            PythonRunner.InitializeResolver();
            PythonRunner.Log("App.OnStartup: initializing Datum Toolkit Add-in");
            try { ToolActionHandler.Init(); } catch (Exception ex) { PythonRunner.Log("ToolActionHandler.Init: " + ex.Message); }
            try
            {
                application.ControlledApplication.DocumentOpened += (s, e) => SyncGuardState.MarkOpened(e.Document);
                application.ControlledApplication.DocumentSaved += (s, e) => SyncGuardState.MarkSaved();
                application.ControlledApplication.DocumentSynchronizedWithCentral += (s, e) => SyncGuardState.MarkSynced();
            }
            catch (Exception ex) { PythonRunner.Log("SyncGuard events: " + ex.Message); }

            try
            {
                BuildRibbon(application);
            }
            catch (Exception ex)
            {
                PythonRunner.Log("App.OnStartup BuildRibbon error: " + ex);
            }

            try
            {
                if (PythonRunner.IsAutoStartEnabled())
                {
                    application.Idling += OnFirstIdling;
                    PythonRunner.Log("App.OnStartup: subscribed to Idling for auto-start");
                }
                else
                {
                    PythonRunner.Log("App.OnStartup: auto-start disabled via settings.json");
                }
            }
            catch (Exception ex)
            {
                PythonRunner.Log("App.OnStartup Idling subscribe error: " + ex);
            }

            return Result.Succeeded;
        }

        public Result OnShutdown(UIControlledApplication application)
        {
            try
            {
                if (_uiControlledApp != null)
                {
                    _uiControlledApp.Idling -= OnFirstIdling;
                }
            }
            catch
            {
            }
            return Result.Succeeded;
        }

        private static void OnFirstIdling(object sender, IdlingEventArgs e)
        {
            if (_autoStartAttempted)
            {
                try
                {
                    if (_uiControlledApp != null)
                        _uiControlledApp.Idling -= OnFirstIdling;
                }
                catch
                {
                }
                return;
            }

            _autoStartAttempted = true;
            try
            {
                if (_uiControlledApp != null)
                    _uiControlledApp.Idling -= OnFirstIdling;
            }
            catch (Exception ex)
            {
                PythonRunner.Log("OnFirstIdling unsubscribe error: " + ex);
            }

            UIApplication uiapp = sender as UIApplication;
            if (uiapp == null)
            {
                PythonRunner.Log("OnFirstIdling: sender was not UIApplication");
                return;
            }

            PythonRunner.Log("OnFirstIdling: triggering Universal_Toolkit.py auto-start");
            PythonRunner.Execute(uiapp, "Universal_Toolkit.py", true);
        }

        private static void BuildRibbon(UIControlledApplication app)
        {
            const string tabName = "Datum";
            const string panelName = "Datum Toolkit";
            RibbonPanel panel = null;

            try { app.CreateRibbonTab(tabName); } catch { }
            try { panel = app.CreateRibbonPanel(tabName, panelName); }
            catch
            {
                try { panel = app.CreateRibbonPanel(panelName); }
                catch (Exception ex) { PythonRunner.Log("BuildRibbon fallback panel error: " + ex); }
            }
            if (panel == null)
                return;

            string asmPath = Assembly.GetExecutingAssembly().Location;

            PushButtonData btnToolkit = new PushButtonData("Datum_UniversalToolkit", "Universal\nToolkit", asmPath, "DatumToolkit.LaunchToolkitCommand");
            btnToolkit.ToolTip = "Open or expand Datum Universal Toolkit.";
            TrySetIcons(btnToolkit, "#0071E3", "");
            panel.AddItem(btnToolkit);

            panel.AddSeparator();

            string[] pins = PythonRunner.GetPins();
            List<PushButtonData> small = new List<PushButtonData>();
            for (int i = 0; i < 6; i++)
            {
                PythonRunner.ToolInfo info = PythonRunner.FindTool(pins[i]);
                PushButtonData pb = new PushButtonData("Datum_Pin" + (i + 1), info.Label, asmPath, "DatumToolkit.PinCmd" + (i + 1));
                pb.ToolTip = info.Tip + "\n(slot " + (i + 1) + " \u2013 change in settings.json: \"ribbon_pins\")";
                TrySetIcons(pb, info.Color, info.Letter);
                small.Add(pb);
            }
            panel.AddStackedItems(small[0], small[1], small[2]);
            panel.AddStackedItems(small[3], small[4], small[5]);

            // ---- Model Health Bento panel (styled via WPF ControlTemplate on RibbonPanelControl) ----
            RibbonPanel hp = null;
            try { hp = app.CreateRibbonPanel(tabName, "Model Health"); } catch { }
            if (hp != null)
            {
                PushButtonData runAudit = new PushButtonData("Datum_RunAudit", "Run\naudit", asmPath, "DatumToolkit.RunAuditCommand");
                runAudit.ToolTip = "Run the model health audit.";
                TrySetIcons(runAudit, "#0071E3", "audit");
                hp.AddItem(runAudit);
            }

            RibbonPanel wp = null;
            try { wp = app.CreateRibbonPanel(tabName, "Workspace"); } catch { }
            if (wp != null)
            {
                PushButtonData wsBtn = new PushButtonData("Datum_SearchFallback", "Datum\nSearch", asmPath, "DatumToolkit.LaunchToolkitCommand");
                TrySetIcons(wsBtn, "#0071E3", "t");
                wp.AddItem(wsBtn);
            }

            try
            {
                if (Autodesk.Windows.ComponentManager.Ribbon != null)
                {
                    Autodesk.Windows.ComponentManager.Ribbon.LayoutUpdated += OnRibbonLayoutUpdated;
                }
            }
            catch (Exception ex)
            {
                PythonRunner.Log("Ribbon.LayoutUpdated hook error: " + ex.Message);
            }
        }

        private static bool _bentoInjecting;

        private static void OnRibbonLayoutUpdated(object sender, EventArgs e)
        {
            if (_bentoInjecting) return;
            try
            {
                var ribbon = Autodesk.Windows.ComponentManager.Ribbon;
                if (ribbon == null || ribbon.ActiveTab == null || ribbon.ActiveTab.Title != "Datum")
                    return;

                _bentoInjecting = true;
                ApplyBentoToModelHealthPanel(ribbon);
            }
            catch (Exception ex)
            {
                PythonRunner.Log("OnRibbonLayoutUpdated: " + ex.Message);
            }
            finally
            {
                _bentoInjecting = false;
            }
        }

        private static void ApplyBentoToModelHealthPanel(DependencyObject root)
        {
            if (root == null) return;
            int count = VisualTreeHelper.GetChildrenCount(root);
            for (int i = 0; i < count; i++)
            {
                DependencyObject child = VisualTreeHelper.GetChild(root, i);
                System.Windows.Controls.Control ctrl = child as System.Windows.Controls.Control;
                if (ctrl != null && ctrl.GetType().Name == "RibbonPanelControl")
                {
                    PropertyInfo pProp = ctrl.GetType().GetProperty("Panel");
                    Autodesk.Windows.RibbonPanel rp = pProp != null ? pProp.GetValue(ctrl, null) as Autodesk.Windows.RibbonPanel : null;
                    if (rp != null && rp.Source != null && rp.Source.Title == "Model Health")
                    {
                        if (!Equals(ctrl.Tag, "DatumBento"))
                        {
                            ControlTemplate tpl = new ControlTemplate(ctrl.GetType());
                            tpl.VisualTree = new FrameworkElementFactory(typeof(HealthRibbonWidget));
                            ctrl.Template = tpl;
                            ctrl.Tag = "DatumBento";
                        }
                    }
                    else if (rp != null && rp.Source != null && rp.Source.Title == "Workspace")
                    {
                        if (!Equals(ctrl.Tag, "DatumWorkspace"))
                        {
                            ControlTemplate tpl = new ControlTemplate(ctrl.GetType());
                            tpl.VisualTree = new FrameworkElementFactory(typeof(WorkspaceRibbonWidget));
                            ctrl.Template = tpl;
                            ctrl.Tag = "DatumWorkspace";
                        }
                        try
                        {
                            var rib = Autodesk.Windows.ComponentManager.Ribbon;
                            if (rib != null && rib.ActualWidth > 400)
                            {
                                double used = 0;
                                DependencyObject parent = VisualTreeHelper.GetParent(ctrl);
                                if (parent != null)
                                {
                                    int pc = VisualTreeHelper.GetChildrenCount(parent);
                                    for (int j = 0; j < pc; j++)
                                    {
                                        FrameworkElement sibling = VisualTreeHelper.GetChild(parent, j) as FrameworkElement;
                                        if (sibling != null && sibling != ctrl)
                                            used += sibling.ActualWidth;
                                    }
                                }
                                double targetW = Math.Max(420.0, rib.ActualWidth - used - 26.0);
                                if (Math.Abs(ctrl.Width - targetW) > 6.0)
                                    ctrl.Width = targetW;
                            }
                        }
                        catch { }
                    }
                }
                ApplyBentoToModelHealthPanel(child);
            }
        }
        private static void TrySetIcons(PushButtonData btn, string accentHex, string kind)
        {
            try
            {
                btn.LargeImage = CreateBadgeBitmap(32, accentHex, kind);
                btn.Image = CreateBadgeBitmap(16, accentHex, kind);
            }
            catch (Exception ex)
            {
                PythonRunner.Log("TrySetIcons non-fatal error: " + ex.Message);
            }
        }

        private static BitmapSource CreateBadgeBitmap(int size, string accentHex, string kind)
        {
            bool dark = HealthRibbonWidget.DetectDarkRibbon();
            System.Windows.Media.Color accent = (System.Windows.Media.Color)ColorConverter.ConvertFromString(accentHex);
            System.Windows.Media.Color bgTop = (System.Windows.Media.Color)ColorConverter.ConvertFromString(dark ? "#242426" : "#FFFFFF");
            System.Windows.Media.Color bgBot = (System.Windows.Media.Color)ColorConverter.ConvertFromString(dark ? "#141416" : "#F2F2F7");
            System.Windows.Media.Color hairline = (System.Windows.Media.Color)ColorConverter.ConvertFromString(dark ? "#38383A" : "#D1D1D6");
            System.Windows.Media.Color fgColor = (System.Windows.Media.Color)ColorConverter.ConvertFromString(dark ? "#FFFFFF" : "#1D1D1F");

            DrawingVisual dv = new DrawingVisual();
            using (DrawingContext dc = dv.RenderOpen())
            {
                double s = size;
                double pad = size >= 32 ? 1.5 : 0.75;
                double radius = size >= 32 ? 8.5 : 4.0;
                Rect rect = new Rect(pad, pad, s - pad * 2, s - pad * 2);

                LinearGradientBrush bgBrush = new LinearGradientBrush(
                    bgTop, bgBot,
                    new System.Windows.Point(0, 0), new System.Windows.Point(0, 1));
                Pen borderPen = new Pen(new SolidColorBrush(hairline), size >= 32 ? 1.1 : 0.8);
                dc.DrawRoundedRectangle(bgBrush, borderPen, rect, radius, radius);

                SolidColorBrush accentBrush = new SolidColorBrush(accent);
                SolidColorBrush whiteBrush = new SolidColorBrush(fgColor);
                double sw = size >= 32 ? 2.0 : 1.3;
                Pen whitePen = new Pen(whiteBrush, sw) { StartLineCap = PenLineCap.Round, EndLineCap = PenLineCap.Round, LineJoin = PenLineJoin.Round };
                Pen accentPen = new Pen(accentBrush, sw) { StartLineCap = PenLineCap.Round, EndLineCap = PenLineCap.Round, LineJoin = PenLineJoin.Round };

                string k = (kind ?? "").ToLowerInvariant();
                if (k == "" || k == "t" || k == "toolkit")
                {
                    // Apple-style Dynamic Island / Datum pill emblem
                    dc.DrawRoundedRectangle(accentBrush, null, new Rect(s * 0.22, s * 0.25, s * 0.56, s * 0.19), s * 0.095, s * 0.095);
                    dc.DrawLine(whitePen, new System.Windows.Point(s * 0.24, s * 0.57), new System.Windows.Point(s * 0.76, s * 0.57));
                    dc.DrawLine(whitePen, new System.Windows.Point(s * 0.24, s * 0.72), new System.Windows.Point(s * 0.56, s * 0.72));
                }
                else if (k == "v")
                {
                    // View -> Sheet: crisp frame + arrow
                    dc.DrawRoundedRectangle(null, accentPen, new Rect(s * 0.22, s * 0.26, s * 0.56, s * 0.48), 2, 2);
                    dc.DrawEllipse(whiteBrush, null, new System.Windows.Point(s * 0.50, s * 0.50), s * 0.09, s * 0.09);
                }
                else if (k == "c")
                {
                    // Copy Sheet: overlapping cards
                    dc.DrawRoundedRectangle(null, whitePen, new Rect(s * 0.22, s * 0.22, s * 0.40, s * 0.44), 1.5, 1.5);
                    dc.DrawRoundedRectangle(null, accentPen, new Rect(s * 0.38, s * 0.34, s * 0.40, s * 0.44), 1.5, 1.5);
                }
                else if (k == "p")
                {
                    // Paste Sheet: sheet + checkmark
                    dc.DrawRoundedRectangle(null, whitePen, new Rect(s * 0.24, s * 0.22, s * 0.52, s * 0.56), 2, 2);
                    dc.DrawLine(accentPen, new System.Windows.Point(s * 0.36, s * 0.52), new System.Windows.Point(s * 0.46, s * 0.62));
                    dc.DrawLine(accentPen, new System.Windows.Point(s * 0.46, s * 0.62), new System.Windows.Point(s * 0.64, s * 0.40));
                }
                else if (k == "m")
                {
                    // Move Marker: 4-way crosshair
                    dc.DrawLine(whitePen, new System.Windows.Point(s * 0.50, s * 0.22), new System.Windows.Point(s * 0.50, s * 0.78));
                    dc.DrawLine(whitePen, new System.Windows.Point(s * 0.22, s * 0.50), new System.Windows.Point(s * 0.78, s * 0.50));
                    dc.DrawEllipse(accentBrush, null, new System.Windows.Point(s * 0.50, s * 0.50), s * 0.11, s * 0.11);
                }
                else if (k == "r")
                {
                    // Room Sets: 2x2 Bento grid
                    double g = s * 0.22;
                    dc.DrawRoundedRectangle(accentBrush, null, new Rect(s * 0.23, s * 0.23, g, g), 1.2, 1.2);
                    dc.DrawRoundedRectangle(whiteBrush, null, new Rect(s * 0.55, s * 0.23, g, g), 1.2, 1.2);
                    dc.DrawRoundedRectangle(whiteBrush, null, new Rect(s * 0.23, s * 0.55, g, g), 1.2, 1.2);
                    dc.DrawRoundedRectangle(accentBrush, null, new Rect(s * 0.55, s * 0.55, g, g), 1.2, 1.2);
                }
                else
                {
                    // Model Audit / Health: pulse line
                    dc.DrawLine(accentPen, new System.Windows.Point(s * 0.18, s * 0.52), new System.Windows.Point(s * 0.34, s * 0.52));
                    dc.DrawLine(accentPen, new System.Windows.Point(s * 0.34, s * 0.52), new System.Windows.Point(s * 0.44, s * 0.28));
                    dc.DrawLine(accentPen, new System.Windows.Point(s * 0.44, s * 0.28), new System.Windows.Point(s * 0.56, s * 0.72));
                    dc.DrawLine(accentPen, new System.Windows.Point(s * 0.56, s * 0.72), new System.Windows.Point(s * 0.66, s * 0.52));
                    dc.DrawLine(accentPen, new System.Windows.Point(s * 0.66, s * 0.52), new System.Windows.Point(s * 0.82, s * 0.52));
                }
            }

            RenderTargetBitmap rtb = new RenderTargetBitmap(size, size, 96, 96, PixelFormats.Pbgra32);
            rtb.Render(dv);
            rtb.Freeze();
            return rtb;
        }
    }

    [Transaction(TransactionMode.Manual)]
    public class LaunchToolkitCommand : IExternalCommand
    {
        public Result Execute(ExternalCommandData commandData, ref string message, ElementSet elements)
        {
            return PythonRunner.Execute(commandData.Application, "Universal_Toolkit.py", false);
        }
    }

    [Transaction(TransactionMode.Manual)]
    public class RunAuditCommand : IExternalCommand
    {
        public Result Execute(ExternalCommandData commandData, ref string message, ElementSet elements)
        {
            return PythonRunner.RunPin(commandData.Application, "audit");
        }
    }

    [Transaction(TransactionMode.Manual)]
    public class HealthTileCommand : IExternalCommand
    {
        public Result Execute(ExternalCommandData commandData, ref string message, ElementSet elements)
        {
            return PythonRunner.RunPin(commandData.Application, "home");
        }
    }

    [Transaction(TransactionMode.Manual)] public class PinCmd1 : IExternalCommand { public Result Execute(ExternalCommandData d, ref string m, ElementSet e) { return PythonRunner.RunPin(d.Application, PythonRunner.GetPins()[0]); } }
    [Transaction(TransactionMode.Manual)] public class PinCmd2 : IExternalCommand { public Result Execute(ExternalCommandData d, ref string m, ElementSet e) { return PythonRunner.RunPin(d.Application, PythonRunner.GetPins()[1]); } }
    [Transaction(TransactionMode.Manual)] public class PinCmd3 : IExternalCommand { public Result Execute(ExternalCommandData d, ref string m, ElementSet e) { return PythonRunner.RunPin(d.Application, PythonRunner.GetPins()[2]); } }
    [Transaction(TransactionMode.Manual)] public class PinCmd4 : IExternalCommand { public Result Execute(ExternalCommandData d, ref string m, ElementSet e) { return PythonRunner.RunPin(d.Application, PythonRunner.GetPins()[3]); } }
    [Transaction(TransactionMode.Manual)] public class PinCmd5 : IExternalCommand { public Result Execute(ExternalCommandData d, ref string m, ElementSet e) { return PythonRunner.RunPin(d.Application, PythonRunner.GetPins()[4]); } }
    [Transaction(TransactionMode.Manual)] public class PinCmd6 : IExternalCommand { public Result Execute(ExternalCommandData d, ref string m, ElementSet e) { return PythonRunner.RunPin(d.Application, PythonRunner.GetPins()[5]); } }
    internal static class PythonRunner
    {
        private static bool _resolverInstalled;
        private static object _engine;
        private static object _toolkitScope;
        private static DateTime _toolkitLastWriteUtc;
        private static readonly object _sync = new object();

        public static string PluginDir
        {
            get
            {
                return Path.GetDirectoryName(Assembly.GetExecutingAssembly().Location);
            }
        }

        public static string ToolkitDataDir
        {
            get { return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData), "UniversalToolkit"); }
        }

        public static string LocalToolkitDir
        {
            get
            {
                string localAppData = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
                return Path.Combine(localAppData, "UniversalToolkit");
            }
        }

        public static void InitializeResolver()
        {
            if (_resolverInstalled)
                return;
            _resolverInstalled = true;
            AppDomain.CurrentDomain.AssemblyResolve += OnAssemblyResolve;
        }

        private static Assembly OnAssemblyResolve(object sender, ResolveEventArgs args)
        {
            try
            {
                string shortName = new AssemblyName(args.Name).Name;
                foreach (Assembly loaded in AppDomain.CurrentDomain.GetAssemblies())
                {
                    try
                    {
                        if (string.Equals(loaded.GetName().Name, shortName, StringComparison.OrdinalIgnoreCase))
                            return loaded;
                    }
                    catch
                    {
                    }
                }

                string candidate = Path.Combine(PluginDir, shortName + ".dll");
                if (File.Exists(candidate))
                {
                    return Assembly.LoadFrom(candidate);
                }
            }
            catch (Exception ex)
            {
                Log("OnAssemblyResolve error for " + args.Name + ": " + ex.Message);
            }
            return null;
        }

        public class ToolInfo
        {
            public string Key, Label, Tip, Color, Letter;
            public ToolInfo(string k, string l, string t, string c, string letter) { Key = k; Label = l; Tip = t; Color = c; Letter = letter; }
        }

        private static readonly ToolInfo[] Catalog = new ToolInfo[]
        {
            new ToolInfo("viewmaker", "View\u2192Sheet", "View from Selection \u2192 Sheet", "#30B0C7", "V"),
            new ToolInfo("copysheetann", "Copy Sheet", "Copy annotations of the active sheet", "#0A84FF", "C"),
            new ToolInfo("pastesheetann", "Paste Sheet", "Paste annotations onto the active sheet", "#34C759", "P"),
            new ToolInfo("movemarker", "Move Marker", "Move an Elevation marker (view stays in place)", "#5E5CE6", "M"),
            new ToolInfo("snapmarkers", "Align Markers", "Snap Elevation markers to a straight angle", "#FF9F0A", "A"),
            new ToolInfo("roomsets", "Room Sets", "Datum Room Sets (1:1 / adaptive sets)", "#34C759", "R"),
            new ToolInfo("ceiling", "Ceiling Align", "Ceiling Stack & Slope Align", "#FF9F0A", "S"),
            new ToolInfo("audit", "Model Audit", "Run the model health audit", "#8E8E93", "H"),
            new ToolInfo("toolkit", "Toolkit", "Open Universal Toolkit", "#0071E3", "T")
        };

        public static ToolInfo FindTool(string key)
        {
            foreach (ToolInfo t in Catalog)
                if (string.Equals(t.Key, key, StringComparison.OrdinalIgnoreCase)) return t;
            return Catalog[0];
        }

        public static string[] GetPins()
        {
            string[] pins = new string[] { "viewmaker", "copysheetann", "pastesheetann", "movemarker", "roomsets", "audit" };
            try
            {
                string settingsPath = Path.Combine(ToolkitDataDir, "settings.json");
                if (File.Exists(settingsPath))
                {
                    string json = File.ReadAllText(settingsPath, Encoding.UTF8);
                    Match m = Regex.Match(json, "\"ribbon_pins\"\\s*:\\s*\\[([^\\]]*)\\]");
                    if (m.Success)
                    {
                        MatchCollection mc = Regex.Matches(m.Groups[1].Value, "\"([^\"]+)\"");
                        for (int i = 0; i < 6 && i < mc.Count; i++)
                            pins[i] = mc[i].Groups[1].Value;
                    }
                }
            }
            catch { }
            return pins;
        }

        private static object FindExecute(object source)
        {
            foreach (MethodInfo mi in source.GetType().GetMethods())
                if (mi.Name == "Execute" && !mi.IsGenericMethodDefinition && mi.GetParameters().Length == 1)
                    return mi;
            return null;
        }

        public static Result RunSnippet(UIApplication uiapp, string code)
        {
            lock (_sync)
            {
                try
                {
                    if (_toolkitScope == null) return Result.Failed;
                    MethodInfo setVar = _toolkitScope.GetType().GetMethod("SetVariable", new Type[] { typeof(string), typeof(object) });
                    UIDocument uidoc = uiapp.ActiveUIDocument;
                    setVar.Invoke(_toolkitScope, new object[] { "__revit__", uiapp });
                    setVar.Invoke(_toolkitScope, new object[] { "uiapp", uiapp });
                    setVar.Invoke(_toolkitScope, new object[] { "uidoc", uidoc });
                    setVar.Invoke(_toolkitScope, new object[] { "doc", uidoc != null ? uidoc.Document : null });
                    MethodInfo cs = _engine.GetType().GetMethod("CreateScriptSourceFromString", new Type[] { typeof(string) });
                    object src = cs.Invoke(_engine, new object[] { code });
                    MethodInfo ex = (MethodInfo)FindExecute(src);
                    ex.Invoke(src, new object[] { _toolkitScope });
                    return Result.Succeeded;
                }
                catch (TargetInvocationException tie)
                {
                    string d = FormatPythonException(tie.InnerException ?? tie);
                    Log("ERROR snippet " + code + ": " + d);
                    TaskDialog.Show("Datum Toolkit Error", d);
                    return Result.Failed;
                }
                catch (Exception ex2)
                {
                    Log("ERROR snippet " + code + ": " + ex2);
                    return Result.Failed;
                }
            }
        }

        public static Result RunPin(UIApplication uiapp, string key)
        {
            switch ((key ?? "").ToLowerInvariant())
            {
                case "toolkit": return Execute(uiapp, "Universal_Toolkit.py", false);
                case "roomsets": return Execute(uiapp, "Room_Sets.py", false);
                case "ceiling": return Execute(uiapp, "Ceiling_Slope_Align.py", false);
            }
            if (_toolkitScope == null)
            {
                Result r = Execute(uiapp, "Universal_Toolkit.py", true);
                if (r != Result.Succeeded) return r;
            }
            return RunSnippet(uiapp, "datum_ribbon_action('" + key.Replace("'", "") + "')");
        }
        public static bool IsAutoStartEnabled()
        {
            try
            {
                string settingsPath = Path.Combine(ToolkitDataDir, "settings.json");
                if (File.Exists(settingsPath))
                {
                    string json = File.ReadAllText(settingsPath, Encoding.UTF8);
                    if (Regex.IsMatch(json, "\"autostart\"\\s*:\\s*false", RegexOptions.IgnoreCase))
                        return false;
                }
            }
            catch
            {
            }
            return true;
        }

        public static void Log(string text)
        {
            try
            {
                string dataDir = Path.Combine(LocalToolkitDir, "data");
                if (!Directory.Exists(dataDir))
                    Directory.CreateDirectory(dataDir);
                string logPath = Path.Combine(dataDir, "plugin_loader.log");
                string line = DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss.fff") + "  " + text + Environment.NewLine;
                File.AppendAllText(logPath, line, Encoding.UTF8);
            }
            catch
            {
            }
        }

        public static string ResolveScriptPath(string scriptName)
        {
            List<string> candidates = new List<string>();

            // 1. %LocalAppData%\UniversalToolkit\ and %LocalAppData%\UniversalToolkit\modules\
            candidates.Add(Path.Combine(LocalToolkitDir, scriptName));
            candidates.Add(Path.Combine(Path.Combine(LocalToolkitDir, "modules"), scriptName));

            // 2. Bundled scripts folder inside plugin directory
            candidates.Add(Path.Combine(Path.Combine(PluginDir, "scripts"), scriptName));
            candidates.Add(Path.Combine(PluginDir, scriptName));

            foreach (string path in candidates)
            {
                if (File.Exists(path))
                    return path;
            }
            return null;
        }

        private static void EnsureEngineLoaded()
        {
            if (_engine != null)
                return;

            InitializeResolver();

            string[] preloadDlls = new string[]
            {
                "Microsoft.Dynamic.dll",
                "Microsoft.Scripting.dll",
                "IronPython.dll",
                "IronPython.Modules.dll",
                "IronPython.Wpf.dll"
            };

            foreach (string dll in preloadDlls)
            {
                string shortName = Path.GetFileNameWithoutExtension(dll);
                bool alreadyLoaded = false;
                foreach (Assembly asm in AppDomain.CurrentDomain.GetAssemblies())
                {
                    try
                    {
                        if (string.Equals(asm.GetName().Name, shortName, StringComparison.OrdinalIgnoreCase))
                        {
                            alreadyLoaded = true;
                            break;
                        }
                    }
                    catch
                    {
                    }
                }

                if (!alreadyLoaded)
                {
                    string fullPath = Path.Combine(PluginDir, dll);
                    if (File.Exists(fullPath))
                    {
                        Assembly.LoadFrom(fullPath);
                    }
                }
            }

            Assembly ipyAsm = null;
            foreach (Assembly asm in AppDomain.CurrentDomain.GetAssemblies())
            {
                try
                {
                    if (string.Equals(asm.GetName().Name, "IronPython", StringComparison.OrdinalIgnoreCase))
                    {
                        ipyAsm = asm;
                        break;
                    }
                }
                catch
                {
                }
            }

            if (ipyAsm == null)
            {
                string ipyPath = Path.Combine(PluginDir, "IronPython.dll");
                if (!File.Exists(ipyPath))
                    throw new FileNotFoundException("IronPython.dll not found in " + PluginDir);
                ipyAsm = Assembly.LoadFrom(ipyPath);
            }

            Type pythonType = ipyAsm.GetType("IronPython.Hosting.Python", true);
            MethodInfo createEngine = pythonType.GetMethod("CreateEngine", Type.EmptyTypes);
            _engine = createEngine.Invoke(null, null);

            // Make Revit API (and common .NET assemblies) visible to `import Autodesk.Revit.DB`
            try
            {
                object runtime = _engine.GetType().GetProperty("Runtime").GetValue(_engine, null);
                MethodInfo loadAsm = runtime.GetType().GetMethod("LoadAssembly", new Type[] { typeof(Assembly) });
                Assembly[] toLoad = new Assembly[]
                {
                    typeof(Autodesk.Revit.DB.Document).Assembly,
                    typeof(Autodesk.Revit.UI.UIApplication).Assembly,
                    typeof(System.Object).Assembly,
                    typeof(System.Windows.Window).Assembly,
                    typeof(System.Windows.DependencyObject).Assembly,
                    typeof(System.Windows.Media.Brushes).Assembly
                };
                foreach (Assembly a in toLoad)
                {
                    try { loadAsm.Invoke(runtime, new object[] { a }); } catch { }
                }
            }
            catch (Exception ex)
            {
                Log("LoadAssembly warning: " + ex.Message);
            }

            // Configure search paths
            try
            {
                MethodInfo getSearchPaths = _engine.GetType().GetMethod("GetSearchPaths", Type.EmptyTypes);
                MethodInfo setSearchPaths = _engine.GetType().GetMethod("SetSearchPaths", new Type[] { typeof(ICollection<string>) });
                if (getSearchPaths != null && setSearchPaths != null)
                {
                    ICollection<string> existing = getSearchPaths.Invoke(_engine, null) as ICollection<string>;
                    List<string> paths = existing != null ? new List<string>(existing) : new List<string>();

                    string[] addDirs = new string[]
                    {
                        Path.Combine(LocalToolkitDir, "Lib"),
                        Path.Combine(PluginDir, "Lib"),
                        LocalToolkitDir,
                        Path.Combine(LocalToolkitDir, "modules"),
                        Path.Combine(PluginDir, "scripts"),
                        PluginDir
                    };
                    foreach (string d in addDirs)
                    {
                        if (Directory.Exists(d) && !paths.Contains(d))
                            paths.Add(d);
                    }
                    setSearchPaths.Invoke(_engine, new object[] { paths });
                }
            }
            catch (Exception ex)
            {
                Log("SetSearchPaths non-fatal warning: " + ex.Message);
            }

            Log("IronPython Engine initialized (" + ipyAsm.FullName + ")");
        }

        private static string PreparePythonSource(string path)
        {
            string raw = File.ReadAllText(path, Encoding.UTF8);
            if (raw.Length > 0 && raw[0] == '\uFEFF')
                raw = raw.Substring(1);

            string[] lines = raw.Split(new string[] { "\r\n", "\n" }, StringSplitOptions.None);
            int limit = Math.Min(3, lines.Length);
            for (int i = 0; i < limit; i++)
            {
                if (Regex.IsMatch(lines[i], "^[ \\t\\f]*#.*?coding[:=]"))
                {
                    lines[i] = "#";
                }
            }
            return string.Join("\n", lines);
        }

        public static Result Execute(UIApplication uiapp, string scriptName, bool isAutoStart)
        {
            lock (_sync)
            {
                try
                {
                    string scriptPath = ResolveScriptPath(scriptName);
                    if (string.IsNullOrEmpty(scriptPath) || !File.Exists(scriptPath))
                    {
                        string msg = "Script not found: " + scriptName + " (checked " + LocalToolkitDir + " and " + PluginDir + ")";
                        Log(msg);
                        if (!isAutoStart)
                            TaskDialog.Show("Datum Toolkit", msg);
                        return Result.Failed;
                    }

                    EnsureEngineLoaded();

                    bool isMainToolkit = string.Equals(scriptName, "Universal_Toolkit.py", StringComparison.OrdinalIgnoreCase);
                    object scope = null;
                    bool canFastWake = false;
                    DateTime diskWriteUtc = File.GetLastWriteTimeUtc(scriptPath);

                    MethodInfo createScope = _engine.GetType().GetMethod("CreateScope", Type.EmptyTypes);
                    if (isMainToolkit)
                    {
                        if (_toolkitScope == null)
                        {
                            _toolkitScope = createScope.Invoke(_engine, null);
                        }
                        else if (diskWriteUtc == _toolkitLastWriteUtc)
                        {
                            canFastWake = true;
                        }
                        scope = _toolkitScope;
                    }
                    else
                    {
                        scope = createScope.Invoke(_engine, null);
                    }

                    MethodInfo setVar = scope.GetType().GetMethod("SetVariable", new Type[] { typeof(string), typeof(object) });
                    UIDocument uidoc = uiapp != null ? uiapp.ActiveUIDocument : null;
                    Document doc = uidoc != null ? uidoc.Document : null;

                    setVar.Invoke(scope, new object[] { "__name__", "__main__" });
                    setVar.Invoke(scope, new object[] { "__file__", scriptPath });
                    setVar.Invoke(scope, new object[] { "__revit__", uiapp });
                    setVar.Invoke(scope, new object[] { "uiapp", uiapp });
                    setVar.Invoke(scope, new object[] { "uidoc", uidoc });
                    setVar.Invoke(scope, new object[] { "doc", doc });
                    setVar.Invoke(scope, new object[] { "__datum_autostart__", isAutoStart });
                    setVar.Invoke(scope, new object[] { "__datum_plugin__", true });

                    MethodInfo createSource = _engine.GetType().GetMethod(
                        "CreateScriptSourceFromString",
                        new Type[] { typeof(string), typeof(string) });
                    MethodInfo createSource1 = _engine.GetType().GetMethod(
                        "CreateScriptSourceFromString",
                        new Type[] { typeof(string) });

                    if (canFastWake)
                    {
                        try
                        {
                            object wakeSrc = createSource1.Invoke(_engine, new object[] { "w = _datum_launch_or_wake()" });
                            MethodInfo wakeExec = null;
                            foreach (MethodInfo mi in wakeSrc.GetType().GetMethods())
                            {
                                if (mi.Name == "Execute" && !mi.IsGenericMethodDefinition && mi.GetParameters().Length == 1)
                                {
                                    wakeExec = mi;
                                    break;
                                }
                            }
                            if (wakeExec != null)
                            {
                                wakeExec.Invoke(wakeSrc, new object[] { scope });
                                Log("Fast-woke existing Universal_Toolkit instance");
                                return Result.Succeeded;
                            }
                        }
                        catch (Exception wakeEx)
                        {
                            Log("Fast-wake fallback to full reload: " + wakeEx.Message);
                        }
                    }

                    string code = PreparePythonSource(scriptPath);
                    Log("Executing " + scriptName + " from " + scriptPath + " (isAutoStart=" + isAutoStart + ")");

                    object scriptSource = createSource != null
                        ? createSource.Invoke(_engine, new object[] { code, scriptPath })
                        : createSource1.Invoke(_engine, new object[] { code });

                    MethodInfo executeMethod = null;
                    if (executeMethod == null)
                    {
                        foreach (MethodInfo mi in scriptSource.GetType().GetMethods())
                        {
                            if (mi.Name == "Execute" && !mi.IsGenericMethodDefinition && mi.GetParameters().Length == 1)
                            {
                                executeMethod = mi;
                                break;
                            }
                        }
                    }

                    executeMethod.Invoke(scriptSource, new object[] { scope });
                    if (isMainToolkit)
                        _toolkitLastWriteUtc = diskWriteUtc;
                    Log("Completed " + scriptName + " successfully");
                    return Result.Succeeded;
                }
                catch (TargetInvocationException tie)
                {
                    Exception inner = tie.InnerException ?? tie;
                    string detail = FormatPythonException(inner);
                    Log("ERROR running " + scriptName + ": " + detail);
                    if (!isAutoStart)
                    {
                        TaskDialog.Show("Datum Toolkit Error", "Failed to run " + scriptName + ":\n\n" + detail);
                    }
                    return Result.Failed;
                }
                catch (Exception ex)
                {
                    string detail = FormatPythonException(ex);
                    Log("ERROR running " + scriptName + ": " + detail);
                    if (!isAutoStart)
                    {
                        TaskDialog.Show("Datum Toolkit Error", "Failed to run " + scriptName + ":\n\n" + detail);
                    }
                    return Result.Failed;
                }
            }
        }

        private static string FormatPythonException(Exception ex)
        {
            try
            {
                if (_engine != null)
                {
                    MethodInfo getService = _engine.GetType().GetMethod("GetService", new Type[] { typeof(object[]) });
                    foreach (MethodInfo mi in _engine.GetType().GetMethods())
                    {
                        if (mi.Name == "GetService" && mi.IsGenericMethodDefinition)
                        {
                            Type eoType = _engine.GetType().Assembly.GetType("Microsoft.Scripting.Hosting.ExceptionOperations");
                            if (eoType != null)
                            {
                                MethodInfo closed = mi.MakeGenericMethod(eoType);
                                object eo = closed.Invoke(_engine, new object[] { new object[0] });
                                if (eo != null)
                                {
                                    MethodInfo fmt = eoType.GetMethod("FormatException", new Type[] { typeof(Exception) });
                                    if (fmt != null)
                                    {
                                        string pyTrace = fmt.Invoke(eo, new object[] { ex }) as string;
                                        if (!string.IsNullOrEmpty(pyTrace))
                                            return pyTrace;
                                    }
                                }
                            }
                        }
                    }
                }
            }
            catch
            {
            }
            return ex.ToString();
        }
    }
}














