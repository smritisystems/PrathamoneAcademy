// /**
//  * @file        PrathamOneLauncher.cs
//  * @project     PrathamOne EduOS Coaching Institute Management System
//  * @module      installer.src
//  *
//  * @author      Jawahar R. Mallah
//  * @organization Smritisys & AITDL Networks
//  * @client      Prashant Academy Coaching Institute
//  * @copyright   Copyright (c) 2026 PrathamOne EduOS
//  * @license     Proprietary
//  *
//  * @version     1.0.0
//  * @created     2026-11-15
//  * @updated     2026-11-30
//  *
//  * @description Native Windows desktop application using Microsoft Edge WebView2.
//  *              Features a branded native splash screen, hardened CoreWebView2 settings,
//  *              system tray minimize helper, and graceful embedded PostgreSQL shutdown.
//  */

using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Net;
using System.Net.Sockets;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading;
using System.Threading.Tasks;
using System.Windows.Forms;
using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;

[assembly: AssemblyTitle("PrathamOne EduOS")]
[assembly: AssemblyDescription("Coaching Institute Management System")]
[assembly: AssemblyCompany("Smritisys & AITDL Networks")]
[assembly: AssemblyProduct("PrathamOne EduOS")]
[assembly: AssemblyCopyright("Copyright (c) 2026 PrathamOne EduOS")]
[assembly: AssemblyVersion("1.211.1.0")]
[assembly: AssemblyFileVersion("1.211.1.0")]

namespace PrathamOne
{
    static class Program
    {
        private static Mutex singleInstanceMutex = null;
        private static readonly object logFileLock = new object();
        internal const long MaxLogBytes = 5L * 1024 * 1024;
        internal const int LauncherLogBackups = 5;
        internal const int CoreServiceLogBackups = 5;
        internal const int DatastoreLogBackups = 5;
        internal const int IntegrityAuditBackups = 5;
        internal const int FrontendLogBackups = 3;

        internal static string ScrubSecrets(string rawText)
        {
            if (string.IsNullOrEmpty(rawText)) return "";
            string clean = rawText;
            // Redact DB connection passwords (postgresql+asyncpg://user:pass@host)
            clean = Regex.Replace(clean, @"(?i)(postgres(?:ql)?(?:\+\w+)?://[^:\s/]+:)([^@\s]+)(@)", "$1[REDACTED]$3");
            // Redact Bearer tokens and JWTs
            clean = Regex.Replace(clean, @"\bBearer\s+[A-Za-z0-9\-._~+/]+=*", "Bearer [REDACTED]", RegexOptions.IgnoreCase);
            clean = Regex.Replace(clean, @"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}(?:\.[A-Za-z0-9_-]+)?", "[REDACTED_JWT]");
            // Redact secret/key/password/token values in CLI args, env vars, key=value, and JSON pairs
            clean = Regex.Replace(
                clean,
                @"(?i)([""']?(?:secret[_-]?key|secret|password|passwd|api[_-]?key|access[_-]?key|private[_-]?key|token|desktop[_-]?token|pratham_desktop_token|credential|recovery[_-]?secret|signing[_-]?key)[""']?\s*[:=]\s*[""']?)([^\s""',;}\]]+)",
                "$1[REDACTED]"
            );
            return clean;
        }

        internal static string EscapeJsonString(string value)
        {
            if (value == null) return "";
            StringBuilder sb = new StringBuilder(value.Length + 16);
            foreach (char ch in value)
            {
                switch (ch)
                {
                    case '\\': sb.Append("\\\\"); break;
                    case '"': sb.Append("\\\""); break;
                    case '\r': sb.Append("\\r"); break;
                    case '\n': sb.Append("\\n"); break;
                    case '\t': sb.Append("\\t"); break;
                    default:
                        if (ch < 32)
                            sb.Append("\\u").Append(((int)ch).ToString("x4"));
                        else
                            sb.Append(ch);
                        break;
                }
            }
            return sb.ToString();
        }

        internal static bool IsDirectoryWritableProbe(string dirPath)
        {
            try
            {
                if (string.IsNullOrWhiteSpace(dirPath) || !Directory.Exists(dirPath)) return false;
                string probeFile = Path.Combine(dirPath, ".pratham_log_probe_" + Process.GetCurrentProcess().Id + ".tmp");
                File.WriteAllText(probeFile, "ok", Encoding.UTF8);
                File.Delete(probeFile);
                return true;
            }
            catch
            {
                return false;
            }
        }

        internal static string ResolveWritableLogsDir(string installDir, string dataRoot)
        {
            try
            {
                string envLogs = Environment.GetEnvironmentVariable("PRATHAM_LOGS_DIR");
                if (!string.IsNullOrWhiteSpace(envLogs))
                {
                    string trimmed = envLogs.Trim();
                    try { Directory.CreateDirectory(trimmed); } catch { }
                    if (IsDirectoryWritableProbe(trimmed))
                    {
                        return trimmed;
                    }
                }

                // 1. Always use %LOCALAPPDATA%\PrathamOneEduOS\logs\ (never create or write logs inside <app>\logs\)
                string localFallback = Path.Combine(
                    Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                    "PrathamOneEduOS",
                    "logs"
                );
                try { Directory.CreateDirectory(localFallback); } catch { }
                if (IsDirectoryWritableProbe(localFallback))
                {
                    return localFallback;
                }
            }
            catch { }

            if (!string.IsNullOrWhiteSpace(dataRoot))
            {
                return Path.Combine(dataRoot, "logs");
            }
            return Path.Combine(
                Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                "PrathamOneEduOS",
                "logs"
            );
        }

        internal static void AppendIntegrityAudit(string logsDir, string eventType, string message, string outcome = "info", string actor = "launcher")
        {
            try
            {
                string auditPath = Path.Combine(logsDir, "integrity_audit.jsonl");
                string scrubbed = ScrubSecrets(message ?? "");
                string jsonLine =
                    "{\"timestamp\":\"" + DateTime.UtcNow.ToString("o") + "\"" +
                    ",\"actor\":\"" + EscapeJsonString(actor ?? "launcher") + "\"" +
                    ",\"event\":\"" + EscapeJsonString(eventType ?? "event") + "\"" +
                    ",\"outcome\":\"" + EscapeJsonString(outcome ?? "info") + "\"" +
                    ",\"message\":\"" + EscapeJsonString(scrubbed) + "\"}";
                AppendRotatingLog(auditPath, jsonLine, IntegrityAuditBackups);
            }
            catch { }
        }

        internal static void AppendRotatingLog(string logFilePath, string line, int maxBackups)
        {
            try
            {
                string safeLine = ScrubSecrets(line ?? "");
                lock (logFileLock)
                {
                    string dir = Path.GetDirectoryName(logFilePath);
                    if (!string.IsNullOrEmpty(dir) && !Directory.Exists(dir))
                    {
                        Directory.CreateDirectory(dir);
                    }

                    if (File.Exists(logFilePath))
                    {
                        FileInfo fi = new FileInfo(logFilePath);
                        if (fi.Length >= MaxLogBytes)
                        {
                            for (int i = maxBackups; i >= 1; i--)
                            {
                                string src = (i == 1) ? logFilePath : (logFilePath + "." + (i - 1));
                                string dst = logFilePath + "." + i;
                                if (File.Exists(dst)) File.Delete(dst);
                                if (File.Exists(src)) File.Move(src, dst);
                            }
                        }
                    }

                    File.AppendAllText(logFilePath, safeLine + Environment.NewLine, Encoding.UTF8);
                }
            }
            catch { }
        }

        internal static void CleanStrayRootLogs(string installDir, string activeDataRoot, string activeLogsDir = null)
        {
            try
            {
                string normLogsDir = Path.GetFullPath(
                    !string.IsNullOrWhiteSpace(activeLogsDir) ? activeLogsDir : Path.Combine(activeDataRoot, "logs")
                ).TrimEnd(Path.DirectorySeparatorChar, Path.AltDirectorySeparatorChar);
                string[] candidateDirs = new string[]
                {
                    installDir,
                    activeDataRoot,
                    Path.Combine(activeDataRoot, "data")
                };
                string[] logNames = new string[]
                {
                    "core_service" + ".log",
                    "datastore" + ".log",
                    "integrity_audit" + ".jsonl",
                    "backend_server" + ".log",
                    "launcher" + ".log",
                    "frontend_errors" + ".log"
                };

                foreach (string dir in candidateDirs)
                {
                    if (string.IsNullOrWhiteSpace(dir) || !Directory.Exists(dir)) continue;
                    string normDir = Path.GetFullPath(dir).TrimEnd(Path.DirectorySeparatorChar, Path.AltDirectorySeparatorChar);
                    if (string.Equals(normDir, normLogsDir, StringComparison.OrdinalIgnoreCase)) continue;

                    foreach (string name in logNames)
                    {
                        string candidate = Path.Combine(normDir, name);
                        try
                        {
                            if (File.Exists(candidate) && new FileInfo(candidate).Length == 0)
                            {
                                File.Delete(candidate);
                            }
                        }
                        catch { }
                    }
                }
            }
            catch { }
        }

        [DllImport("user32.dll")]
        private static extern bool SetForegroundWindow(IntPtr hWnd);

        [DllImport("user32.dll")]
        private static extern bool ShowWindow(IntPtr hWnd, int nCmdShow);

        [DllImport("user32.dll", SetLastError = true)]
        private static extern IntPtr FindWindow(string lpClassName, string lpWindowName);

        private const int SW_RESTORE = 9;
        private const int SW_MAXIMIZE = 3;

        internal static string ResolveWritableDataRoot(string installDir)
        {
            try
            {
                string envOverride = Environment.GetEnvironmentVariable("PRATHAM_DATA_ROOT");
                if (!string.IsNullOrWhiteSpace(envOverride))
                {
                    return envOverride.Trim();
                }

                string pf = Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles) ?? "";
                string pfx86 = Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86) ?? "";
                bool inProgramFiles =
                    (!string.IsNullOrEmpty(pf) && installDir.StartsWith(pf, StringComparison.OrdinalIgnoreCase)) ||
                    (!string.IsNullOrEmpty(pfx86) && installDir.StartsWith(pfx86, StringComparison.OrdinalIgnoreCase));

                if (!inProgramFiles && File.Exists(Path.Combine(installDir, @"data\PG_VERSION")))
                {
                    return installDir;
                }
            }
            catch { }

            return Path.Combine(
                Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                "PrathamOneEduOS"
            );
        }

        [STAThread]
        static void Main(string[] args)
        {
            string appDir = AppDomain.CurrentDomain.BaseDirectory;
            string dataRoot = ResolveWritableDataRoot(appDir);
            string logDir = ResolveWritableLogsDir(appDir, dataRoot);
            try { Directory.CreateDirectory(logDir); } catch { }
            CleanStrayRootLogs(appDir, dataRoot, logDir);
            string logPath = Path.Combine(logDir, "launcher.log");

            Application.SetUnhandledExceptionMode(UnhandledExceptionMode.CatchException);
            Application.ThreadException += (s, e) =>
            {
                AppendRotatingLog(logPath, DateTime.Now + " [THREAD EXC]: " + e.Exception.ToString(), LauncherLogBackups);
            };
            AppDomain.CurrentDomain.UnhandledException += (s, e) =>
            {
                AppendRotatingLog(logPath, DateTime.Now + " [DOMAIN EXC]: " + (e.ExceptionObject != null ? e.ExceptionObject.ToString() : "null"), LauncherLogBackups);
            };

            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);

            bool createdNew;
            singleInstanceMutex = new Mutex(true, "PrathamOneEduOS_SingleInstance_Mutex_2026", out createdNew);

            if (!createdNew)
            {
                AppendRotatingLog(logPath, DateTime.Now + " [MUTEX]: Existing instance detected. Bringing to front.", LauncherLogBackups);
                try
                {
                    IntPtr hWnd = FindWindow(null, "PrathamOne EduOS");
                    if (hWnd != IntPtr.Zero)
                    {
                        ShowWindow(hWnd, SW_MAXIMIZE);
                        SetForegroundWindow(hWnd);
                    }
                }
                catch { }
                return;
            }

            try
            {
                AppendRotatingLog(logPath, DateTime.Now + " [STARTUP]: Launching MainWindow.", LauncherLogBackups);
                Application.Run(new MainWindow());
                AppendRotatingLog(logPath, DateTime.Now + " [SHUTDOWN]: MainWindow closed.", LauncherLogBackups);
            }
            catch (Exception ex)
            {
                AppendRotatingLog(logPath, DateTime.Now + " [MAIN FATAL]: " + ex.ToString(), LauncherLogBackups);
            }
        }
    }

    public class MainWindow : Form
    {
        // Core Controls
        private static readonly Color SplashCanvasColor = Color.FromArgb(29, 43, 57); // #1D2B39 matching SplashScreenwiseDesktop.mp4
        private WebView2 webView;
        private Panel splashPanel;
        private Panel centerContainer;
        private WebView2 splashVideoView;
        private PictureBox splashLogoBox;
        private Label lblSplashTitle;
        private Label lblSplashSubtitle;
        private ProgressBar splashProgressBar;
        private Label lblSplashStatus;
        private Label lblSplashFooter;
        private bool hasSplashVideo = false;

        // System Tray Integration
        private NotifyIcon trayIcon;
        private ContextMenu trayMenu;

        // Process & Port Management
        private CoreWebView2Environment sharedWebViewEnv = null;
        private Process backendProcess = null;
        private string appScheme = "https";
        private int appPort = 2026;
        private string appDir;
        private string dataRoot;
        private string logsDir;
        private string desktopToken;
        private int healthCheckAttempts = 0;
        private int initialNavRetries = 0;
        private bool isServiceReady = false;
        private bool isWebViewInitialized = false;
        private bool webViewMissing = false;
        private bool hasLoadedOnce = false;
        private bool isExiting = false;

        // Native System Integrity & Recovery Panel
        private Panel recoveryPanel = null;
        private Label lblRecoveryBadge = null;
        private Label lblRecoveryMessage = null;
        private TextBox txtRecoveryDetails = null;
        private Button btnRepairMigrate = null;
        private Button btnRepairIndexesMasters = null;
        private Button btnRestoreEduBackup = null;
        private Button btnOpenDiagnosticsLog = null;
        private Button btnRetryLaunch = null;
        private bool isRecoveryBusy = false;

        // First-Run Existing Data Discovery & 1-Click Approval Restore Card
        private sealed class DiscoveredBackupItem
        {
            public string FilePath = "";
            public string Filename = "";
            public string InstituteName = "";
            public string AppVersion = "";
            public string SchemaRevision = "";
            public string CreatedAt = "";
            public string FileSizeHuman = "";
            public string CompatibilityMessage = "";
            public bool Compatible = true;
            public string DisplayLabel = "";

            public override string ToString()
            {
                return DisplayLabel;
            }
        }

        private Panel restorePromptPanel = null;
        private ComboBox cmbDiscoveredBackups = null;
        private Label lblRestorePreviewDetails = null;
        private Label lblRestoreStatusMessage = null;
        private TextBox txtRestoreLicenseKey = null;
        private Button btnApproveRestore = null;
        private Button btnStartFresh = null;
        private List<DiscoveredBackupItem> discoveredBackupsList = new List<DiscoveredBackupItem>();
        private bool firstRunRestoreCheckDone = false;
        private bool firstRunRestoreCheckPending = false;
        private bool restorePromptVisible = false;
        private bool isRestoreInProgress = false;

        public MainWindow()
        {
            appDir = AppDomain.CurrentDomain.BaseDirectory;
            dataRoot = Program.ResolveWritableDataRoot(appDir);
            logsDir = Program.ResolveWritableLogsDir(appDir, dataRoot);
            try { Directory.CreateDirectory(logsDir); } catch { }
            desktopToken = GenerateDesktopToken();
            LogInfo("[MAINWINDOW] Constructor started (logsDir=" + logsDir + ").");

            ServicePointManager.ServerCertificateValidationCallback = (sender, cert, chain, sslPolicyErrors) => true;
            try
            {
                ServicePointManager.SecurityProtocol = (SecurityProtocolType)12288 | (SecurityProtocolType)3072 | SecurityProtocolType.Tls;
            }
            catch { }

            InitializeForm();
            InitializeSplashUI();
            InitializeWebViewControl();
            InitializeTrayIcon();

            this.Load += MainWindow_Load;
            this.Resize += MainWindow_Resize;
            this.FormClosing += MainWindow_FormClosing;
            LogInfo("[MAINWINDOW] Form initialized and ready.");
        }

        private void LogInfo(string msg)
        {
            string activeDir = !string.IsNullOrEmpty(logsDir) ? logsDir : Path.Combine(dataRoot, "logs");
            string logFile = Path.Combine(activeDir, "launcher.log");
            Program.AppendRotatingLog(logFile, DateTime.Now.ToString("HH:mm:ss.fff") + " " + msg, Program.LauncherLogBackups);
        }

        private void LogCoreService(string msg)
        {
            string activeDir = !string.IsNullOrEmpty(logsDir) ? logsDir : Path.Combine(dataRoot, "logs");
            string logFile = Path.Combine(activeDir, "core_service.log");
            Program.AppendRotatingLog(logFile, DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss.fff") + " [LAUNCHER] " + msg, Program.CoreServiceLogBackups);
        }

        private void LogDatastore(string msg)
        {
            string activeDir = !string.IsNullOrEmpty(logsDir) ? logsDir : Path.Combine(dataRoot, "logs");
            string logFile = Path.Combine(activeDir, "datastore.log");
            Program.AppendRotatingLog(logFile, DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss.fff") + " [LAUNCHER] " + msg, Program.DatastoreLogBackups);
        }

        private void LogFrontendError(string sanitizedJson)
        {
            string activeDir = !string.IsNullOrEmpty(logsDir) ? logsDir : Path.Combine(dataRoot, "logs");
            string logFile = Path.Combine(activeDir, "frontend_errors.log");
            string cleanLine = DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss.fff") + " [FRONTEND] " + sanitizedJson;
            Program.AppendRotatingLog(logFile, cleanLine, Program.FrontendLogBackups);
        }

        private static string ScrubFrontendErrorJson(string rawJson)
        {
            if (string.IsNullOrWhiteSpace(rawJson)) return "";
            string singleLine = rawJson.Replace("\r", " ").Replace("\n", " ").Trim();
            singleLine = Program.ScrubSecrets(singleLine);
            singleLine = Regex.Replace(singleLine, @"\b\d{4}[\s-]?\d{4}[\s-]?\d{4}\b", "[REDACTED_UID]");
            if (singleLine.Length > 4096)
            {
                singleLine = singleLine.Substring(0, 4096) + "...[TRUNCATED]";
            }
            return singleLine;
        }

        private void OnCoreWebViewMessageReceived(object sender, CoreWebView2WebMessageReceivedEventArgs args)
        {
            try
            {
                if (!IsLocalLoopbackUri(args.Source)) return;
                string rawJson = args.WebMessageAsJson;
                if (string.IsNullOrWhiteSpace(rawJson) || !rawJson.Contains("PRATHAMONE_FRONTEND_ERROR"))
                {
                    return;
                }
                string scrubbed = ScrubFrontendErrorJson(rawJson);
                if (!string.IsNullOrEmpty(scrubbed))
                {
                    LogFrontendError(scrubbed);
                }
            }
            catch { }
        }

        private static string GenerateDesktopToken()
        {
            byte[] bytes = new byte[32];
            using (RNGCryptoServiceProvider rng = new RNGCryptoServiceProvider())
            {
                rng.GetBytes(bytes);
            }
            StringBuilder sb = new StringBuilder(64);
            for (int i = 0; i < bytes.Length; i++)
            {
                sb.Append(bytes[i].ToString("x2"));
            }
            return sb.ToString();
        }

        private void InitializeForm()
        {
            this.Text = "PrathamOne EduOS";
            this.WindowState = FormWindowState.Maximized;
            this.StartPosition = FormStartPosition.CenterScreen;
            this.MinimumSize = new Size(1024, 680);
            this.BackColor = SplashCanvasColor; // Matches SplashScreenwiseDesktop.mp4 (#1D2B39)

            // Load application icon
            try
            {
                string iconPath = Path.Combine(appDir, @"assets\app_icon.ico");
                if (File.Exists(iconPath))
                {
                    this.Icon = new Icon(iconPath);
                }
                else
                {
                    this.Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath);
                }
            }
            catch
            {
                this.Icon = SystemIcons.Application;
            }
        }

        private void InitializeSplashUI()
        {
            string splashMp4Path = Path.Combine(appDir, @"assets\SplashScreenwiseDesktop.mp4");
            hasSplashVideo = File.Exists(splashMp4Path);

            splashPanel = new Panel();
            splashPanel.Dock = DockStyle.Fill;
            splashPanel.BackColor = SplashCanvasColor;

            centerContainer = new Panel();
            centerContainer.Size = new Size(680, 456);
            centerContainer.BackColor = SplashCanvasColor;

            // 16:9 Splash Canvas (matches 1280x720 SplashScreenwiseDesktop.mp4)
            splashLogoBox = new PictureBox();
            splashLogoBox.Size = new Size(640, 360);
            splashLogoBox.Location = new Point((centerContainer.Width - splashLogoBox.Width) / 2, 10);
            splashLogoBox.SizeMode = PictureBoxSizeMode.Zoom;
            splashLogoBox.BackColor = SplashCanvasColor;

            if (hasSplashVideo)
            {
                splashVideoView = new WebView2();
                splashVideoView.Size = new Size(640, 360);
                splashVideoView.Location = new Point((centerContainer.Width - splashVideoView.Width) / 2, 10);
                splashVideoView.DefaultBackgroundColor = SplashCanvasColor;
                splashVideoView.Visible = false;
            }
            else
            {
                try
                {
                    string[] logoCandidates = new string[]
                    {
                        Path.Combine(appDir, @"assets\widelogo.png"),
                        Path.Combine(appDir, @"assets\prathamone_emblem.png"),
                        Path.Combine(appDir, @"assets\app_icon.ico")
                    };

                    foreach (string candidate in logoCandidates)
                    {
                        if (File.Exists(candidate))
                        {
                            if (candidate.EndsWith(".ico", StringComparison.OrdinalIgnoreCase))
                            {
                                splashLogoBox.Size = new Size(100, 100);
                                splashLogoBox.Location = new Point((centerContainer.Width - splashLogoBox.Width) / 2, 110);
                                using (Icon ico = new Icon(candidate, new Size(96, 96)))
                                {
                                    splashLogoBox.Image = ico.ToBitmap();
                                }
                            }
                            else
                            {
                                splashLogoBox.Image = Image.FromFile(candidate);
                            }
                            break;
                        }
                    }
                }
                catch { }
            }

            // Fallback Title / Subtitle Labels (hidden when MP4 hero logo is active)
            lblSplashTitle = new Label();
            lblSplashTitle.Text = "PrathamONE EduOS";
            lblSplashTitle.Font = new Font("Segoe UI", 18F, FontStyle.Bold);
            lblSplashTitle.ForeColor = Color.White;
            lblSplashTitle.BackColor = SplashCanvasColor;
            lblSplashTitle.TextAlign = ContentAlignment.MiddleCenter;
            lblSplashTitle.Size = new Size(680, 34);
            lblSplashTitle.Location = new Point(0, 290);
            lblSplashTitle.Visible = !hasSplashVideo;

            lblSplashSubtitle = new Label();
            lblSplashSubtitle.Text = "Simply Powerful  •  Coaching Institute Edition";
            lblSplashSubtitle.Font = new Font("Segoe UI", 10F, FontStyle.Regular);
            lblSplashSubtitle.ForeColor = Color.FromArgb(203, 213, 225);
            lblSplashSubtitle.BackColor = SplashCanvasColor;
            lblSplashSubtitle.TextAlign = ContentAlignment.MiddleCenter;
            lblSplashSubtitle.Size = new Size(680, 24);
            lblSplashSubtitle.Location = new Point(0, 326);
            lblSplashSubtitle.Visible = !hasSplashVideo;

            // Marquee Progress Bar
            splashProgressBar = new ProgressBar();
            splashProgressBar.Style = ProgressBarStyle.Marquee;
            splashProgressBar.MarqueeAnimationSpeed = 25;
            splashProgressBar.Size = new Size(360, 6);
            splashProgressBar.Location = new Point((centerContainer.Width - splashProgressBar.Width) / 2, 384);

            // Status Label
            lblSplashStatus = new Label();
            lblSplashStatus.Text = "Starting PrathamOne Data Vault and local services...";
            lblSplashStatus.Font = new Font("Segoe UI", 9.5F, FontStyle.Regular);
            lblSplashStatus.ForeColor = Color.FromArgb(186, 200, 216);
            lblSplashStatus.BackColor = SplashCanvasColor;
            lblSplashStatus.TextAlign = ContentAlignment.MiddleCenter;
            lblSplashStatus.Size = new Size(680, 22);
            lblSplashStatus.Location = new Point(0, 398);

            // Footer Label
            lblSplashFooter = new Label();
            lblSplashFooter.Text = "Smritisys && AITDL Networks  •  Version 1.211.0";
            lblSplashFooter.Font = new Font("Segoe UI", 8.5F, FontStyle.Regular);
            lblSplashFooter.ForeColor = Color.FromArgb(130, 150, 172);
            lblSplashFooter.BackColor = SplashCanvasColor;
            lblSplashFooter.TextAlign = ContentAlignment.MiddleCenter;
            lblSplashFooter.Size = new Size(680, 20);
            lblSplashFooter.Location = new Point(0, 426);

            centerContainer.Controls.Add(splashLogoBox);
            if (splashVideoView != null)
            {
                centerContainer.Controls.Add(splashVideoView);
            }
            centerContainer.Controls.Add(lblSplashTitle);
            centerContainer.Controls.Add(lblSplashSubtitle);
            centerContainer.Controls.Add(splashProgressBar);
            centerContainer.Controls.Add(lblSplashStatus);
            centerContainer.Controls.Add(lblSplashFooter);

            splashPanel.Controls.Add(centerContainer);
            this.Controls.Add(splashPanel);
            PositionCenterContainer();
        }

        private void PositionCenterContainer()
        {
            if (centerContainer != null && splashPanel != null)
            {
                centerContainer.Location = new Point(
                    Math.Max(0, (splashPanel.ClientSize.Width - centerContainer.Width) / 2),
                    Math.Max(0, (splashPanel.ClientSize.Height - centerContainer.Height) / 2)
                );
            }
        }

        private void InitializeWebViewControl()
        {
            webView = new WebView2();
            webView.Dock = DockStyle.Fill;
            webView.DefaultBackgroundColor = SplashCanvasColor;
            webView.Visible = false;
            this.Controls.Add(webView);
        }

        private void InitializeTrayIcon()
        {
            trayMenu = new ContextMenu();
            trayMenu.MenuItems.Add(new MenuItem("Open PrathamOne EduOS", OnTrayOpen));
            trayMenu.MenuItems.Add(new MenuItem("System Integrity & Recovery...", OnTrayOpenIntegrity));
            trayMenu.MenuItems.Add(new MenuItem("Copy LAN Network URL", OnTrayCopyLanUrl));
            trayMenu.MenuItems.Add("-");
            trayMenu.MenuItems.Add(new MenuItem("Exit", OnTrayExit));

            trayIcon = new NotifyIcon();
            trayIcon.Text = "PrathamOne EduOS (Starting...)";
            trayIcon.ContextMenu = trayMenu;
            trayIcon.Icon = this.Icon;
            trayIcon.Visible = true;
            trayIcon.DoubleClick += (s, e) => RestoreAndActivateWindow();
        }

        private async void MainWindow_Load(object sender, EventArgs e)
        {
            LogInfo("[LOAD] MainWindow_Load started.");
            // 1. Initialize WebView2 in parallel
            await InitializeWebViewAsync();

            if (HasRecoveryArg())
            {
                LogInfo("[LOAD] Launched with --recovery flag; opening System Integrity & Recovery.");
                Thread diagThread = new Thread(() =>
                {
                    int exitCode;
                    string outJson;
                    RunBackendUtility("--integrity-check", out exitCode, out outJson);
                    string rec = ExtractJsonField(outJson, "recommendation");
                    string rsn = ExtractJsonField(outJson, "reason");
                    if (string.IsNullOrEmpty(rec)) rec = "DIAGNOSTIC_SCAN";
                    if (string.IsNullOrEmpty(rsn)) rsn = "System Integrity & Recovery opened in diagnostic mode.";
                    ShowRecoveryPanel(rec, rsn, outJson);
                });
                diagThread.IsBackground = true;
                diagThread.Start();
                return;
            }

            // 2. Start background backend supervisor
            Thread startupThread = new Thread(StartServices);
            startupThread.IsBackground = true;
            startupThread.Start();
            LogInfo("[LOAD] Startup thread launched.");
        }

        private void MainWindow_Resize(object sender, EventArgs e)
        {
            PositionCenterContainer();
        }

        private async Task InitializeWebViewAsync()
        {
            LogInfo("[WEBVIEW] InitializeWebViewAsync starting.");
            try
            {
                // Isolate user data folder into LocalApplicationData
                string userDataFolder = Path.Combine(
                    Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                    "PrathamOneEduOS",
                    "WebView2Profile"
                );

                // Retry briefly if an exiting msedgewebview2 process is still releasing WebView2Profile (0x800700AA)
                for (int wvAttempt = 1; wvAttempt <= 4; wvAttempt++)
                {
                    bool retryProfileBusy = false;
                    try
                    {
                        CoreWebView2Environment env = await CoreWebView2Environment.CreateAsync(null, userDataFolder);
                        sharedWebViewEnv = env;
                        await InitializeSplashVideoAsync(env);
                        LogInfo("[WEBVIEW] Environment created. Ensuring CoreWebView2Async (attempt " + wvAttempt + ")...");
                        await webView.EnsureCoreWebView2Async(env);
                        break;
                    }
                    catch (COMException comEx)
                    {
                        if ((uint)comEx.ErrorCode == 0x800700AA && wvAttempt < 4)
                        {
                            retryProfileBusy = true;
                        }
                        else
                        {
                            throw;
                        }
                    }
                    if (retryProfileBusy)
                    {
                        LogInfo("[WEBVIEW RETRY] Profile busy (0x800700AA), waiting 800ms...");
                        await Task.Delay(800);
                    }
                }
                LogInfo("[WEBVIEW] CoreWebView2 initialized successfully.");

                ConfigureCoreWebView2(webView.CoreWebView2);

                // Handle external links and document popups cleanly
                webView.CoreWebView2.NewWindowRequested += OnNewWindowRequested;

                // Handle navigation events
                webView.NavigationCompleted += OnNavigationCompleted;

                isWebViewInitialized = true;
                LogInfo("[WEBVIEW] Ready. isServiceReady=" + isServiceReady);

                // If backend already signaled ready before WebView2 completed initialization, navigate unless first-run restore prompt is active
                if (isServiceReady && firstRunRestoreCheckDone && !firstRunRestoreCheckPending && !restorePromptVisible)
                {
                    NavigateToApplication();
                }
            }
            catch (Exception ex)
            {
                LogInfo("[WEBVIEW EXCEPTION] " + ex.ToString());
                lblSplashStatus.Text = "WebView2 runtime not detected. Workspace will open in default browser...";
                // If WebView2 runtime is missing or corrupt, offer installation and fall back cleanly to browser launch once backend is ready
                if (ex is DllNotFoundException || ex.Message.IndexOf("WebView2", StringComparison.OrdinalIgnoreCase) >= 0)
                {
                    webViewMissing = true;
                    PromptWebView2Installation();
                }
            }
        }

        private async Task InitializeSplashVideoAsync(CoreWebView2Environment env)
        {
            if (!hasSplashVideo || splashVideoView == null || env == null) return;
            try
            {
                await splashVideoView.EnsureCoreWebView2Async(env);
                if (splashVideoView == null || splashVideoView.CoreWebView2 == null) return;

                CoreWebView2Settings splashSettings = splashVideoView.CoreWebView2.Settings;
                splashSettings.AreDevToolsEnabled = false;
                splashSettings.AreDefaultContextMenusEnabled = false;
                splashSettings.IsBuiltInErrorPageEnabled = false;
                splashSettings.IsStatusBarEnabled = false;
                splashSettings.IsZoomControlEnabled = false;

                string assetsDir = Path.Combine(appDir, "assets");
                splashVideoView.CoreWebView2.SetVirtualHostNameToFolderMapping(
                    "splash.prathamone.local",
                    assetsDir,
                    CoreWebView2HostResourceAccessKind.Allow
                );

                splashVideoView.NavigationCompleted += (s, args) =>
                {
                    if (args.IsSuccess && splashVideoView != null && splashPanel != null && splashPanel.Visible)
                    {
                        splashVideoView.Visible = true;
                        splashVideoView.BringToFront();
                    }
                };

                string splashHtmlPath = Path.Combine(assetsDir, "splash.html");
                if (File.Exists(splashHtmlPath))
                {
                    splashVideoView.CoreWebView2.Navigate("https://splash.prathamone.local/splash.html");
                }
                else
                {
                    splashVideoView.CoreWebView2.NavigateToString(
                        "<html><body style='margin:0;padding:0;width:100vw;height:100vh;overflow:hidden;background:#1D2B39;display:flex;align-items:center;justify-content:center;'>" +
                        "<video src='https://splash.prathamone.local/SplashScreenwiseDesktop.mp4' autoplay loop muted playsinline style='width:100%;height:100%;object-fit:contain;background:#1D2B39;display:block;'></video>" +
                        "</body></html>"
                    );
                }
                LogInfo("[SPLASH] SplashScreenwiseDesktop.mp4 video player initialized (#1D2B39).");
            }
            catch (Exception ex)
            {
                LogInfo("[SPLASH VIDEO FALLBACK] " + ex.Message);
            }
        }

        private void DisposeSplashVideo()
        {
            if (splashVideoView != null)
            {
                try
                {
                    splashVideoView.Visible = false;
                    if (centerContainer != null)
                    {
                        centerContainer.Controls.Remove(splashVideoView);
                    }
                    splashVideoView.Dispose();
                }
                catch { }
                splashVideoView = null;
            }
        }

        private void PromptWebView2Installation()
        {
            DialogResult res = MessageBox.Show(
                "Microsoft Edge WebView2 Runtime is required to run PrathamOne EduOS Desktop.\n\n" +
                "Would you like to install the official Microsoft Edge WebView2 Runtime now?",
                "PrathamOne EduOS — WebView2 Runtime Required",
                MessageBoxButtons.YesNo,
                MessageBoxIcon.Question
            );

            if (res == DialogResult.Yes)
            {
                try
                {
                    Process.Start(new ProcessStartInfo("https://go.microsoft.com/fwlink/p/?LinkId=2124703") { UseShellExecute = true });
                }
                catch { }
            }
        }

        private void ConfigureCoreWebView2(CoreWebView2 core)
        {
            // Harden CoreWebView2 Settings for Production
            CoreWebView2Settings settings = core.Settings;
            settings.AreDevToolsEnabled = false;
            settings.AreDefaultContextMenusEnabled = false;
            settings.IsBuiltInErrorPageEnabled = false;
            settings.IsStatusBarEnabled = false;
            settings.IsZoomControlEnabled = true;
            settings.IsWebMessageEnabled = true;

            core.WebMessageReceived += OnCoreWebViewMessageReceived;
            core.ProcessFailed += (s, args) =>
            {
                LogInfo("[WEBVIEW PROCESS FAILED] Kind=" + args.ProcessFailedKind + " Reason=" + args.Reason);
            };

            // Accept local PKI certificates on loopback and local domains
            core.ServerCertificateErrorDetected += (s, args) =>
            {
                string uri = args.RequestUri ?? "";
                if (IsLocalLoopbackUri(uri))
                {
                    args.Action = CoreWebView2ServerCertificateErrorAction.AlwaysAllow;
                }
            };

            // Inject cryptographic IPC token header for loopback/local requests
            core.AddWebResourceRequestedFilter("*://127.0.0.1*", CoreWebView2WebResourceContext.All);
            core.AddWebResourceRequestedFilter("*://localhost*", CoreWebView2WebResourceContext.All);
            core.AddWebResourceRequestedFilter("*://prathamone*", CoreWebView2WebResourceContext.All);
            core.AddWebResourceRequestedFilter("*://classesname*", CoreWebView2WebResourceContext.All);
            core.WebResourceRequested += (s, args) =>
            {
                if (!string.IsNullOrEmpty(desktopToken))
                {
                    args.Request.Headers.SetHeader("X-Pratham-Client-Token", desktopToken);
                }
            };

            SeedDesktopTokenCookies(core);
        }

        private void SeedDesktopTokenCookies(CoreWebView2 core)
        {
            if (string.IsNullOrEmpty(desktopToken) || core == null) return;
            try
            {
                string[] hosts = new string[] { "127.0.0.1", "localhost", "prathamone", "classesname" };
                foreach (string h in hosts)
                {
                    CoreWebView2Cookie cookie = core.CookieManager.CreateCookie("pratham_client_token", desktopToken, h, "/");
                    cookie.IsHttpOnly = true;
                    cookie.IsSecure = (appScheme == "https");
                    cookie.SameSite = CoreWebView2CookieSameSiteKind.Lax;
                    core.CookieManager.AddOrUpdateCookie(cookie);
                }
            }
            catch { }
        }

        private static bool IsLocalLoopbackUri(string uri)
        {
            if (string.IsNullOrEmpty(uri)) return false;
            if (uri.StartsWith("about:", StringComparison.OrdinalIgnoreCase) ||
                uri.StartsWith("blob:", StringComparison.OrdinalIgnoreCase))
            {
                return true;
            }
            try
            {
                Uri parsed = new Uri(uri);
                string host = (parsed.Host ?? "").ToLowerInvariant();
                return host == "127.0.0.1" || host == "::1" || host == "localhost" ||
                       host == "prathamone" || host == "prathamone.local" ||
                       host == "classesname" || host == "classesname.local";
            }
            catch
            {
                return uri.IndexOf("127.0.0.1", StringComparison.OrdinalIgnoreCase) >= 0 ||
                       uri.IndexOf("localhost", StringComparison.OrdinalIgnoreCase) >= 0;
            }
        }

        private async void OnNewWindowRequested(object sender, CoreWebView2NewWindowRequestedEventArgs e)
        {
            // Keep internal PDFs/receipts/exports inside an authenticated WebView2 popup instead of external browser (prevents 403 loopback error)
            if (IsLocalLoopbackUri(e.Uri) && sharedWebViewEnv != null)
            {
                CoreWebView2Deferral deferral = e.GetDeferral();
                try
                {
                    Form popupForm = new Form();
                    popupForm.Text = "PrathamOne EduOS — Document Viewer";
                    popupForm.Icon = this.Icon;
                    popupForm.WindowState = FormWindowState.Maximized;
                    popupForm.StartPosition = FormStartPosition.CenterScreen;
                    popupForm.BackColor = Color.FromArgb(15, 23, 42);

                    WebView2 popupWebView = new WebView2();
                    popupWebView.Dock = DockStyle.Fill;
                    popupForm.Controls.Add(popupWebView);
                    popupForm.Show(this);

                    await popupWebView.EnsureCoreWebView2Async(sharedWebViewEnv);
                    ConfigureCoreWebView2(popupWebView.CoreWebView2);
                    popupWebView.CoreWebView2.NewWindowRequested += OnNewWindowRequested;
                    popupWebView.CoreWebView2.WindowCloseRequested += (ws, we) =>
                    {
                        try { popupForm.Close(); } catch { }
                    };

                    e.NewWindow = popupWebView.CoreWebView2;
                    e.Handled = true;
                }
                catch (Exception ex)
                {
                    LogInfo("[POPUP EXCEPTION] " + ex.Message);
                }
                finally
                {
                    deferral.Complete();
                }
                return;
            }

            // Truly external URLs open in default system browser
            e.Handled = true;
            if (!string.IsNullOrEmpty(e.Uri))
            {
                try
                {
                    ProcessStartInfo psi = new ProcessStartInfo(e.Uri);
                    psi.UseShellExecute = true;
                    Process.Start(psi);
                }
                catch { }
            }
        }

        private void OnNavigationCompleted(object sender, CoreWebView2NavigationCompletedEventArgs e)
        {
            LogInfo("[NAV COMPLETE] Success=" + e.IsSuccess + " ErrorStatus=" + e.WebErrorStatus);
            if (e.IsSuccess)
            {
                hasLoadedOnce = true;
                initialNavRetries = 0;
                // Once React SPA loads, hide the splash screen and reveal the native WebView2
                splashPanel.Visible = false;
                DisposeSplashVideo();
                webView.Visible = true;
                webView.BringToFront();
                this.Text = "PrathamOne EduOS";
                LogInfo("[NAV COMPLETE] Splash panel hidden, WebView2 active.");
            }
            else if (!hasLoadedOnce && initialNavRetries < 2 &&
                     e.WebErrorStatus != CoreWebView2WebErrorStatus.ConnectionAborted &&
                     e.WebErrorStatus != CoreWebView2WebErrorStatus.OperationCanceled)
            {
                initialNavRetries++;
                lblSplashStatus.Text = "Navigation notice (" + e.WebErrorStatus + "). Loading workspace...";
                appScheme = (appScheme == "http") ? "https" : "http";
                LogInfo("[NAV RETRY " + initialNavRetries + "] Switching scheme to " + appScheme + " and retrying navigation...");
                Task.Delay(1000).ContinueWith(_ =>
                {
                    try { this.Invoke(new Action(NavigateToApplication)); } catch { }
                });
            }
        }

        private void StartServices()
        {
            LogInfo("[SERVICES] StartServices thread running.");
            try
            {
                // Terminate any orphaned backend supervisor from an earlier ungraceful exit so token stays in sync
                try
                {
                    foreach (Process orphan in Process.GetProcessesByName("prathamone_backend"))
                    {
                        try { orphan.Kill(); orphan.WaitForExit(2000); } catch { }
                    }
                }
                catch { }
                // Prefer compiled standalone Nuitka backend executable (zero Python installation required)
                string standaloneBackendExe = Path.Combine(appDir, @"backend\prathamone_backend.exe");
                string pythonwExe = Path.Combine(appDir, @"python\pythonw.exe");
                string launcherPy = Path.Combine(appDir, @"scripts\windows_launcher.py");

                // Fast native lock & version drift pre-check (<50ms; invokes backend --integrity-check only if conflict suspected)
                if (File.Exists(standaloneBackendExe) && HasPotentialBootConflict())
                {
                    LogInfo("[INTEGRITY] Potential lock or upgrade version drift detected; running pre-flight --integrity-check...");
                    this.Invoke(new Action(() =>
                    {
                        lblSplashStatus.Text = "Running System Integrity && Recovery pre-flight check...";
                    }));
                    int preExit;
                    string preJson;
                    RunBackendUtility("--integrity-check", out preExit, out preJson);
                    if (preExit == 2 || preExit == 3)
                    {
                        string preRec = ExtractJsonField(preJson, "recommendation");
                        string preReason = ExtractJsonField(preJson, "reason");
                        if (string.IsNullOrEmpty(preRec)) preRec = (preExit == 3) ? "RECOVERY_REQUIRED" : "MANUAL_INTERVENTION";
                        if (string.IsNullOrEmpty(preReason)) preReason = "Pre-flight integrity verification requires guided recovery before launching.";
                        LogInfo("[INTEGRITY] Pre-flight halted boot (" + preRec + "): " + preReason);
                        Program.AppendIntegrityAudit(logsDir, "preflight_halted", preRec + ": " + preReason, "blocked");
                        ShowRecoveryPanel(preRec, preReason, preJson);
                        return;
                    }
                }

                if (File.Exists(standaloneBackendExe))
                {
                    LogInfo("[SERVICES] Spawning standalone native backend: " + standaloneBackendExe);
                    LogCoreService("Spawning standalone backend process (logsDir=" + logsDir + ")");
                    ProcessStartInfo psi = new ProcessStartInfo();
                    psi.FileName = standaloneBackendExe;
                    psi.Arguments = "--no-browser --host 127.0.0.1";
                    psi.WorkingDirectory = Path.Combine(appDir, "backend");
                    psi.CreateNoWindow = true;
                    psi.UseShellExecute = false;
                    psi.WindowStyle = ProcessWindowStyle.Hidden;
                    psi.EnvironmentVariables["PRATHAM_APP_ROOT"] = appDir;
                    psi.EnvironmentVariables["PRATHAM_DATA_ROOT"] = dataRoot;
                    psi.EnvironmentVariables["PRATHAM_LOGS_DIR"] = logsDir;
                    psi.EnvironmentVariables["PRATHAM_ENV_FILE"] = Path.Combine(dataRoot, ".env");
                    psi.EnvironmentVariables["HOUSEKEEPING_BACKUPS_DIR"] = Path.Combine(dataRoot, "backups");
                    psi.EnvironmentVariables["HOUSEKEEPING_LEGACY_BACKUPS_DIR"] = Path.Combine(dataRoot, "data", "backups");
                    string dsBinDir = Path.Combine(appDir, @"runtime\datastore\bin");
                    if (!Directory.Exists(dsBinDir))
                    {
                        dsBinDir = Path.Combine(appDir, @"pgsql\bin");
                    }
                    if (Directory.Exists(dsBinDir))
                    {
                        psi.EnvironmentVariables["HOUSEKEEPING_PG_BIN_DIR"] = dsBinDir;
                        string curPath = psi.EnvironmentVariables.ContainsKey("PATH") ? psi.EnvironmentVariables["PATH"] : (Environment.GetEnvironmentVariable("PATH") ?? "");
                        if (curPath.IndexOf(dsBinDir, StringComparison.OrdinalIgnoreCase) < 0)
                        {
                            psi.EnvironmentVariables["PATH"] = string.IsNullOrEmpty(curPath) ? dsBinDir : (dsBinDir + ";" + curPath);
                        }
                    }
                    if (!string.IsNullOrEmpty(desktopToken))
                    {
                        psi.EnvironmentVariables["PRATHAM_DESKTOP_TOKEN"] = desktopToken;
                    }

                    backendProcess = Process.Start(psi);
                    LogInfo("[SERVICES] Standalone backend spawned. PID=" + (backendProcess != null ? backendProcess.Id.ToString() : "null"));
                }
                else
                {
                    if (!File.Exists(pythonwExe))
                    {
                        pythonwExe = "pythonw.exe";
                    }

                    if (File.Exists(launcherPy))
                    {
                        LogInfo("[SERVICES] Spawning python launcher: " + pythonwExe + " " + launcherPy);
                        ProcessStartInfo psi = new ProcessStartInfo();
                        psi.FileName = pythonwExe;
                        psi.Arguments = "\"" + launcherPy + "\" --no-browser";
                        psi.WorkingDirectory = appDir;
                        psi.CreateNoWindow = true;
                        psi.UseShellExecute = false;
                        psi.WindowStyle = ProcessWindowStyle.Hidden;
                        psi.EnvironmentVariables["PRATHAM_APP_ROOT"] = appDir;
                        psi.EnvironmentVariables["PRATHAM_DATA_ROOT"] = dataRoot;
                        psi.EnvironmentVariables["PRATHAM_LOGS_DIR"] = logsDir;
                        if (!string.IsNullOrEmpty(desktopToken))
                        {
                            psi.EnvironmentVariables["PRATHAM_DESKTOP_TOKEN"] = desktopToken;
                        }

                        backendProcess = Process.Start(psi);
                        LogInfo("[SERVICES] Backend supervisor spawned. PID=" + (backendProcess != null ? backendProcess.Id.ToString() : "null"));
                        LogCoreService("Python launcher spawned PID=" + (backendProcess != null ? backendProcess.Id.ToString() : "null"));
                    }
                    else
                    {
                        LogInfo("[SERVICES WARN] Neither standalone backend nor launcherPy found.");
                    }
                }

                // Poll healthcheck directly on this background thread (zero UI thread freezing)
                bool hasSslCert = File.Exists(Path.Combine(appDir, @"assets\prathamone_ssl_cert.pem")) ||
                                  File.Exists(Path.Combine(appDir, @"installer\assets\prathamone_ssl_cert.pem"));
                string primaryScheme = hasSslCert ? "https" : "http";
                string fallbackScheme = hasSslCert ? "http" : "https";
                LogInfo("[SERVICES] Polling backend healthcheck (preferred scheme=" + primaryScheme + ")...");

                Stopwatch sw = Stopwatch.StartNew();
                int attempts = 0;
                while (!isExiting && sw.Elapsed.TotalSeconds < 120)
                {
                    if (backendProcess != null && backendProcess.HasExited)
                    {
                        LogInfo("[SERVICES ERROR] Backend exited prematurely with code " + backendProcess.ExitCode);
                        LogCoreService("Backend exited prematurely with exit code " + backendProcess.ExitCode);
                        int crashExit;
                        string crashJson;
                        RunBackendUtility("--integrity-check", out crashExit, out crashJson);
                        string rec = ExtractJsonField(crashJson, "recommendation");
                        string rsn = ExtractJsonField(crashJson, "reason");
                        if (string.IsNullOrEmpty(rec)) rec = "BACKEND_START_FAILED";
                        if (string.IsNullOrEmpty(rsn)) rsn = "Backend service exited unexpectedly (code " + backendProcess.ExitCode + ").";
                        Program.AppendIntegrityAudit(logsDir, "backend_premature_exit", rec + ": " + rsn, "failed");
                        ShowRecoveryPanel(rec, rsn, crashJson);
                        return;
                    }
                    attempts++;
                    Thread.Sleep(500);

                    for (int p = 2026; p <= 2051; p++)
                    {
                        if (!IsTcpPortOpen("127.0.0.1", p, 120)) continue;

                        if (IsHealthy(primaryScheme + "://127.0.0.1:" + p + "/health"))
                        {
                            appScheme = primaryScheme;
                            appPort = p;
                            LogInfo("[SERVICES] Healthcheck PASSED: " + appScheme + "://127.0.0.1:" + appPort + "/health");
                            this.Invoke(new Action(OnServiceReady));
                            return;
                        }
                        if (IsHealthy(fallbackScheme + "://127.0.0.1:" + p + "/health"))
                        {
                            appScheme = fallbackScheme;
                            appPort = p;
                            LogInfo("[SERVICES] Healthcheck PASSED: " + appScheme + "://127.0.0.1:" + appPort + "/health");
                            this.Invoke(new Action(OnServiceReady));
                            return;
                        }
                    }

                    if (attempts % 4 == 0)
                    {
                        int sec = (int)sw.Elapsed.TotalSeconds;
                        this.Invoke(new Action(() =>
                        {
                            lblSplashStatus.Text = "Verifying PrathamOne Data Vault and services... (" + sec + "s)";
                        }));
                    }
                }

                if (!isExiting)
                {
                    LogInfo("[SERVICES WARN] Max healthcheck timeout reached. Running diagnostics for System Integrity & Recovery.");
                    int timeoutExit;
                    string timeoutJson;
                    RunBackendUtility("--integrity-check", out timeoutExit, out timeoutJson);
                    string rec = ExtractJsonField(timeoutJson, "recommendation");
                    string rsn = ExtractJsonField(timeoutJson, "reason");
                    if (string.IsNullOrEmpty(rec)) rec = "STARTUP_TIMEOUT";
                    if (string.IsNullOrEmpty(rsn)) rsn = "PrathamOne Data Vault and web services did not respond within 120 seconds.";
                    Program.AppendIntegrityAudit(logsDir, "startup_timeout", rec + ": " + rsn, "failed");
                    ShowRecoveryPanel(rec, rsn, timeoutJson);
                }
            }
            catch (Exception ex)
            {
                LogInfo("[SERVICES EXCEPTION] " + ex.ToString());
                this.Invoke(new Action(() =>
                {
                    lblSplashStatus.Text = "Startup exception: " + ex.Message;
                }));
            }
        }

        private bool IsTcpPortOpen(string host, int port, int timeoutMs)
        {
            try
            {
                using (TcpClient client = new TcpClient())
                {
                    IAsyncResult res = client.BeginConnect(host, port, null, null);
                    bool success = res.AsyncWaitHandle.WaitOne(timeoutMs);
                    if (!success) return false;
                    client.EndConnect(res);
                    return true;
                }
            }
            catch
            {
                return false;
            }
        }

        private bool IsHealthy(string url)
        {
            healthCheckAttempts++;
            try
            {
                HttpWebRequest request = (HttpWebRequest)WebRequest.Create(url);
                request.Timeout = 1500;
                request.Method = "GET";
                request.UserAgent = "PrathamOneNativeDesktop/1.0";
                if (!string.IsNullOrEmpty(desktopToken))
                {
                    request.Headers.Add("X-Pratham-Client-Token", desktopToken);
                }
                using (HttpWebResponse response = (HttpWebResponse)request.GetResponse())
                {
                    return response.StatusCode == HttpStatusCode.OK;
                }
            }
            catch (Exception ex)
            {
                if (healthCheckAttempts % 3 == 0)
                {
                    LogInfo("[IS_HEALTHY FAIL] " + url + " -> " + ex.Message);
                }
                return false;
            }
        }

        private void OnServiceReady()
        {
            if (isServiceReady) return;

            isServiceReady = true;
            trayIcon.Text = "PrathamOne EduOS (Port " + appPort + ")";
            lblSplashStatus.Text = "Services online. Checking existing backups...";
            LogInfo("[READY] Service is ready on " + appScheme + "://127.0.0.1:" + appPort + " (isWebViewInitialized=" + isWebViewInitialized + ")");

            BeginFirstRunBackupCheckAndProceed();
        }

        private void ContinueToWorkspace()
        {
            if (this.InvokeRequired)
            {
                this.Invoke(new Action(ContinueToWorkspace));
                return;
            }
            if (restorePromptVisible) return;

            if (isWebViewInitialized)
            {
                NavigateToApplication();
            }
            else if (webViewMissing)
            {
                LaunchFallbackBrowser();
            }
        }

        private void LaunchFallbackBrowser()
        {
            string targetUrl = appScheme + "://127.0.0.1:" + appPort + "/";
            try
            {
                Process.Start(new ProcessStartInfo(targetUrl) { UseShellExecute = true });
                lblSplashStatus.Text = "Running in browser mode at " + targetUrl + " (tray active).";
                LogInfo("[BROWSER FALLBACK] Opened default browser to: " + targetUrl);
            }
            catch (Exception ex)
            {
                LogInfo("[BROWSER FALLBACK ERROR] " + ex.Message);
                lblSplashStatus.Text = "Open " + targetUrl + " in Chrome or Edge to access workspace.";
            }
        }

        private void NavigateToApplication()
        {
            if (this.InvokeRequired)
            {
                this.Invoke(new Action(NavigateToApplication));
                return;
            }

            try
            {
                string targetUrl = appScheme + "://127.0.0.1:" + appPort + "/";
                SeedDesktopTokenCookies(webView.CoreWebView2);
                LogInfo("[NAVIGATE] Navigating WebView2 to: " + targetUrl);
                webView.CoreWebView2.Navigate(targetUrl);
            }
            catch (Exception ex)
            {
                LogInfo("[NAVIGATE EXCEPTION] " + ex.ToString());
                lblSplashStatus.Text = "Navigation notice: " + ex.Message;
            }
        }

        private void RestoreAndActivateWindow()
        {
            if (this.WindowState == FormWindowState.Minimized)
            {
                this.WindowState = FormWindowState.Maximized;
            }
            this.Show();
            this.BringToFront();
            this.Activate();
        }

        private void OnTrayOpen(object sender, EventArgs e)
        {
            RestoreAndActivateWindow();
        }

        private void OnTrayOpenIntegrity(object sender, EventArgs e)
        {
            RestoreAndActivateWindow();
            if (isServiceReady && webView != null && webView.Visible && webView.CoreWebView2 != null)
            {
                try
                {
                    webView.CoreWebView2.Navigate(appScheme + "://127.0.0.1:" + appPort + "/housekeeping/integrity");
                    return;
                }
                catch { }
            }
            Thread diagThread = new Thread(() =>
            {
                int exitCode;
                string outJson;
                RunBackendUtility("--integrity-check", out exitCode, out outJson);
                string rec = ExtractJsonField(outJson, "recommendation");
                string rsn = ExtractJsonField(outJson, "reason");
                ShowRecoveryPanel(
                    string.IsNullOrEmpty(rec) ? "INTEGRITY_INSPECTION" : rec,
                    string.IsNullOrEmpty(rsn) ? "On-demand System Integrity & Recovery diagnostic completed." : rsn,
                    outJson
                );
            });
            diagThread.IsBackground = true;
            diagThread.Start();
        }

        private static bool HasRecoveryArg()
        {
            string[] args = Environment.GetCommandLineArgs();
            for (int i = 0; i < args.Length; i++)
            {
                if (string.Equals(args[i], "--recovery", StringComparison.OrdinalIgnoreCase))
                {
                    return true;
                }
            }
            return false;
        }

        private bool HasPotentialBootConflict()
        {
            try
            {
                string pidPath = Path.Combine(dataRoot, @"data\postmaster.pid");
                if (File.Exists(pidPath))
                {
                    string[] lines = File.ReadAllLines(pidPath);
                    int pidVal = 0;
                    if (lines.Length == 0 || !int.TryParse(lines[0].Trim().TrimStart('-'), out pidVal))
                    {
                        return true;
                    }
                    bool alive = false;
                    try
                    {
                        Process proc = Process.GetProcessById(pidVal);
                        if (!proc.HasExited && proc.ProcessName.IndexOf("postgres", StringComparison.OrdinalIgnoreCase) >= 0)
                        {
                            alive = true;
                        }
                    }
                    catch { alive = false; }
                    if (!alive) return true;
                }

                string versionPath = Path.Combine(appDir, "VERSION");
                string markerPath = Path.Combine(dataRoot, ".bootstrap_complete");
                if (File.Exists(versionPath) && File.Exists(markerPath))
                {
                    string targetVer = File.ReadAllText(versionPath).Trim();
                    string markerJson = File.ReadAllText(markerPath);
                    string installedVer = ExtractJsonField(markerJson, "version");
                    if (!string.IsNullOrEmpty(targetVer) && !string.IsNullOrEmpty(installedVer) &&
                        !string.Equals(targetVer, installedVer, StringComparison.OrdinalIgnoreCase))
                    {
                        return true;
                    }
                }
            }
            catch { }
            return false;
        }

        private static string ExtractJsonField(string jsonText, string key)
        {
            if (string.IsNullOrEmpty(jsonText) || string.IsNullOrEmpty(key)) return "";
            try
            {
                string pattern = "\"" + Regex.Escape(key) + "\"\\s*:\\s*\"((?:[^\"\\\\]|\\\\.)*)\"";
                Match m = Regex.Match(jsonText, pattern);
                if (m.Success)
                {
                    return Regex.Unescape(m.Groups[1].Value);
                }
            }
            catch { }
            return "";
        }

        private void RunBackendUtility(string arguments, out int exitCode, out string outputJson)
        {
            exitCode = -1;
            outputJson = "";
            string standaloneBackendExe = Path.Combine(appDir, @"backend\prathamone_backend.exe");
            if (!File.Exists(standaloneBackendExe))
            {
                outputJson = "Backend executable not found at: " + standaloneBackendExe;
                return;
            }
            try
            {
                ProcessStartInfo psi = new ProcessStartInfo();
                psi.FileName = standaloneBackendExe;
                psi.Arguments = arguments + " --actor launcher --data-root \"" + dataRoot + "\"";
                psi.WorkingDirectory = Path.Combine(appDir, "backend");
                psi.CreateNoWindow = true;
                psi.UseShellExecute = false;
                psi.RedirectStandardOutput = true;
                psi.RedirectStandardError = true;
                psi.EnvironmentVariables["PRATHAM_APP_ROOT"] = appDir;
                psi.EnvironmentVariables["PRATHAM_DATA_ROOT"] = dataRoot;
                psi.EnvironmentVariables["PRATHAM_LOGS_DIR"] = !string.IsNullOrEmpty(logsDir) ? logsDir : Path.Combine(dataRoot, "logs");
                psi.EnvironmentVariables["PRATHAM_ENV_FILE"] = Path.Combine(dataRoot, ".env");
                psi.EnvironmentVariables["HOUSEKEEPING_BACKUPS_DIR"] = Path.Combine(dataRoot, "backups");
                string dsBinDir = Path.Combine(appDir, @"runtime\datastore\bin");
                if (!Directory.Exists(dsBinDir)) dsBinDir = Path.Combine(appDir, @"pgsql\bin");
                if (Directory.Exists(dsBinDir))
                {
                    psi.EnvironmentVariables["HOUSEKEEPING_PG_BIN_DIR"] = dsBinDir;
                }
                using (Process p = Process.Start(psi))
                {
                    string stdout = p.StandardOutput.ReadToEnd();
                    string stderr = p.StandardError.ReadToEnd();
                    p.WaitForExit(90000);
                    exitCode = p.HasExited ? p.ExitCode : -1;
                    outputJson = !string.IsNullOrWhiteSpace(stdout) ? stdout : stderr;
                }
            }
            catch (Exception ex)
            {
                outputJson = "Diagnostic execution error: " + ex.Message;
            }
        }

        private void EnsureRecoveryPanel()
        {
            if (recoveryPanel != null) return;

            recoveryPanel = new Panel();
            recoveryPanel.Size = new Size(760, 480);
            recoveryPanel.BackColor = Color.FromArgb(24, 38, 52);
            recoveryPanel.BorderStyle = BorderStyle.FixedSingle;
            recoveryPanel.Visible = false;
            recoveryPanel.Location = new Point(
                Math.Max(20, (this.ClientSize.Width - recoveryPanel.Width) / 2),
                Math.Max(20, (this.ClientSize.Height - recoveryPanel.Height) / 2)
            );
            recoveryPanel.Anchor = AnchorStyles.None;

            Label lblTitle = new Label();
            lblTitle.Text = "PrathamOne EduOS  \u00b7  System Integrity && Recovery";
            lblTitle.Font = new Font("Segoe UI", 14F, FontStyle.Bold);
            lblTitle.ForeColor = Color.White;
            lblTitle.Location = new Point(28, 24);
            lblTitle.Size = new Size(700, 30);
            recoveryPanel.Controls.Add(lblTitle);

            lblRecoveryBadge = new Label();
            lblRecoveryBadge.Text = "RECOVERY_REQUIRED";
            lblRecoveryBadge.Font = new Font("Consolas", 9.5F, FontStyle.Bold);
            lblRecoveryBadge.ForeColor = Color.FromArgb(253, 230, 138);
            lblRecoveryBadge.Location = new Point(28, 58);
            lblRecoveryBadge.Size = new Size(700, 22);
            recoveryPanel.Controls.Add(lblRecoveryBadge);

            lblRecoveryMessage = new Label();
            lblRecoveryMessage.Text = "";
            lblRecoveryMessage.Font = new Font("Segoe UI", 10F, FontStyle.Regular);
            lblRecoveryMessage.ForeColor = Color.FromArgb(226, 232, 240);
            lblRecoveryMessage.Location = new Point(28, 86);
            lblRecoveryMessage.Size = new Size(700, 48);
            recoveryPanel.Controls.Add(lblRecoveryMessage);

            txtRecoveryDetails = new TextBox();
            txtRecoveryDetails.Multiline = true;
            txtRecoveryDetails.ReadOnly = true;
            txtRecoveryDetails.ScrollBars = ScrollBars.Vertical;
            txtRecoveryDetails.BackColor = Color.FromArgb(15, 23, 34);
            txtRecoveryDetails.ForeColor = Color.FromArgb(148, 163, 184);
            txtRecoveryDetails.Font = new Font("Consolas", 8.5F);
            txtRecoveryDetails.Location = new Point(28, 144);
            txtRecoveryDetails.Size = new Size(700, 195);
            recoveryPanel.Controls.Add(txtRecoveryDetails);

            btnRepairMigrate = CreateRecoveryButton("Upgrade && Migrate", 28, 358, 165, Color.FromArgb(37, 99, 235));
            btnRepairMigrate.Click += (s, e) => ExecuteLauncherRepairSequence(new string[] { "migrate" }, "Upgrade & Migrate");
            recoveryPanel.Controls.Add(btnRepairMigrate);

            btnRepairIndexesMasters = CreateRecoveryButton("Rebuild Indexes && Masters", 203, 358, 200, Color.FromArgb(14, 116, 144));
            btnRepairIndexesMasters.Click += (s, e) => ExecuteLauncherRepairSequence(new string[] { "cleanup_locks", "rebuild_masters", "rebuild_indexes" }, "Rebuild Indexes & Repair Masters");
            recoveryPanel.Controls.Add(btnRepairIndexesMasters);

            btnRestoreEduBackup = CreateRecoveryButton("Restore .edu v3 Backup", 413, 358, 165, Color.FromArgb(71, 85, 105));
            btnRestoreEduBackup.Click += OnRestoreEduBackupClicked;
            recoveryPanel.Controls.Add(btnRestoreEduBackup);

            btnOpenDiagnosticsLog = CreateRecoveryButton("Open Diagnostics Log", 588, 358, 140, Color.FromArgb(51, 65, 85));
            btnOpenDiagnosticsLog.Click += OnOpenDiagnosticsLogClicked;
            recoveryPanel.Controls.Add(btnOpenDiagnosticsLog);

            btnRetryLaunch = CreateRecoveryButton("Retry Application Launch", 28, 412, 700, Color.FromArgb(5, 150, 105));
            btnRetryLaunch.Click += OnRetryLaunchClicked;
            recoveryPanel.Controls.Add(btnRetryLaunch);

            this.Controls.Add(recoveryPanel);
        }

        private static Button CreateRecoveryButton(string text, int x, int y, int w, Color bgColor)
        {
            Button btn = new Button();
            btn.Text = text;
            btn.Location = new Point(x, y);
            btn.Size = new Size(w, 38);
            btn.FlatStyle = FlatStyle.Flat;
            btn.FlatAppearance.BorderSize = 0;
            btn.BackColor = bgColor;
            btn.ForeColor = Color.White;
            btn.Font = new Font("Segoe UI", 9F, FontStyle.Bold);
            btn.Cursor = Cursors.Hand;
            return btn;
        }

        private void ShowRecoveryPanel(string badge, string message, string technicalJson)
        {
            if (this.InvokeRequired)
            {
                this.Invoke(new Action(() => ShowRecoveryPanel(badge, message, technicalJson)));
                return;
            }
            EnsureRecoveryPanel();
            lblRecoveryBadge.Text = "STATUS: " + (string.IsNullOrEmpty(badge) ? "RECOVERY_REQUIRED" : badge);
            lblRecoveryMessage.Text = message ?? "System integrity diagnostics flagged a condition requiring verification.";
            txtRecoveryDetails.Text = string.IsNullOrEmpty(technicalJson) ? "No additional diagnostic payload available." : technicalJson;
            if (splashPanel != null) splashPanel.Visible = false;
            if (webView != null) webView.Visible = false;
            recoveryPanel.Visible = true;
            recoveryPanel.BringToFront();
            if (trayIcon != null)
            {
                trayIcon.Text = "PrathamOne EduOS (System Integrity & Recovery)";
            }
        }

        private void SetRecoveryButtonsEnabled(bool enabled)
        {
            if (this.InvokeRequired)
            {
                this.Invoke(new Action(() => SetRecoveryButtonsEnabled(enabled)));
                return;
            }
            if (btnRepairMigrate != null) btnRepairMigrate.Enabled = enabled;
            if (btnRepairIndexesMasters != null) btnRepairIndexesMasters.Enabled = enabled;
            if (btnRestoreEduBackup != null) btnRestoreEduBackup.Enabled = enabled;
            if (btnRetryLaunch != null) btnRetryLaunch.Enabled = enabled;
        }

        private void ExecuteLauncherRepairSequence(string[] modes, string actionTitle)
        {
            if (isRecoveryBusy) return;
            isRecoveryBusy = true;
            SetRecoveryButtonsEnabled(false);
            lblRecoveryBadge.Text = "RUNNING: " + actionTitle.ToUpperInvariant();
            lblRecoveryMessage.Text = "Capturing pre-repair encrypted .edu v3 snapshot and applying safe recovery steps...";

            Thread worker = new Thread(() =>
            {
                StringBuilder logBuf = new StringBuilder();
                bool allOk = true;
                for (int i = 0; i < modes.Length; i++)
                {
                    int ec;
                    string outTxt;
                    RunBackendUtility("--repair " + modes[i], out ec, out outTxt);
                    logBuf.AppendLine("=== Repair Step: " + modes[i] + " (exit=" + ec + ") ===");
                    logBuf.AppendLine(outTxt);
                    if (ec != 0 && modes[i] != "cleanup_locks")
                    {
                        allOk = false;
                        break;
                    }
                }
                int diagCode;
                string diagJson;
                RunBackendUtility("--integrity-check", out diagCode, out diagJson);
                logBuf.AppendLine("=== Post-Repair Integrity Check (exit=" + diagCode + ") ===");
                logBuf.AppendLine(diagJson);

                this.Invoke(new Action(() =>
                {
                    isRecoveryBusy = false;
                    SetRecoveryButtonsEnabled(true);
                    txtRecoveryDetails.Text = logBuf.ToString();
                    if (allOk && (diagCode == 0))
                    {
                        lblRecoveryBadge.Text = "REPAIRED  \u00b7  READY TO LAUNCH";
                        lblRecoveryMessage.Text = actionTitle + " completed cleanly. Click 'Retry Application Launch' to open PrathamOne EduOS.";
                    }
                    else
                    {
                        lblRecoveryBadge.Text = "ATTENTION REQUIRED";
                        lblRecoveryMessage.Text = actionTitle + " finished with warnings or remaining conflicts. Review details below or restore an encrypted .edu v3 backup.";
                    }
                }));
            });
            worker.IsBackground = true;
            worker.Start();
        }

        private void OnRestoreEduBackupClicked(object sender, EventArgs e)
        {
            try
            {
                if (isServiceReady && webView != null && webView.CoreWebView2 != null)
                {
                    recoveryPanel.Visible = false;
                    webView.Visible = true;
                    webView.CoreWebView2.Navigate(appScheme + "://127.0.0.1:" + appPort + "/backup-restore");
                    return;
                }
                string backupsDir = Path.Combine(dataRoot, "backups");
                Directory.CreateDirectory(backupsDir);
                Process.Start("explorer.exe", "\"" + backupsDir + "\"");
                MessageBox.Show(
                    "Your verified encrypted .edu v3 snapshots are located in:\r\n" + backupsDir +
                    "\r\n\r\nClick 'Retry Application Launch' to open the web Recovery Wizard (/backup-restore), or run 'Clear Locks & Repair' if the local Data Vault failed to start.",
                    "PrathamOne EduOS — Restore .edu v3 Backup",
                    MessageBoxButtons.OK,
                    MessageBoxIcon.Information
                );
            }
            catch (Exception ex)
            {
                LogInfo("[RECOVERY] Restore .edu click error: " + ex.Message);
            }
        }

        private static bool ExtractJsonBool(string jsonText, string key)
        {
            if (string.IsNullOrEmpty(jsonText) || string.IsNullOrEmpty(key)) return false;
            try
            {
                string pattern = "\"" + Regex.Escape(key) + "\"\\s*:\\s*(true|false)";
                Match m = Regex.Match(jsonText, pattern, RegexOptions.IgnoreCase);
                if (m.Success)
                {
                    return string.Equals(m.Groups[1].Value, "true", StringComparison.OrdinalIgnoreCase);
                }
            }
            catch { }
            return false;
        }

        private static List<DiscoveredBackupItem> ParseDiscoveredBackups(string jsonText)
        {
            List<DiscoveredBackupItem> items = new List<DiscoveredBackupItem>();
            if (string.IsNullOrEmpty(jsonText)) return items;

            Match arrMatch = Regex.Match(jsonText, "\"backups\"\\s*:\\s*\\[");
            if (!arrMatch.Success) return items;

            int idx = arrMatch.Index + arrMatch.Length;
            int len = jsonText.Length;
            bool inString = false;
            bool escaped = false;
            int braceDepth = 0;
            int objStart = -1;

            for (; idx < len; idx++)
            {
                char ch = jsonText[idx];
                if (inString)
                {
                    if (escaped)
                    {
                        escaped = false;
                    }
                    else if (ch == '\\')
                    {
                        escaped = true;
                    }
                    else if (ch == '"')
                    {
                        inString = false;
                    }
                    continue;
                }

                if (ch == '"')
                {
                    inString = true;
                }
                else if (ch == '{')
                {
                    if (braceDepth == 0) objStart = idx;
                    braceDepth++;
                }
                else if (ch == '}')
                {
                    if (braceDepth > 0)
                    {
                        braceDepth--;
                        if (braceDepth == 0 && objStart >= 0)
                        {
                            string objJson = jsonText.Substring(objStart, idx - objStart + 1);
                            DiscoveredBackupItem item = new DiscoveredBackupItem();
                            item.FilePath = ExtractJsonField(objJson, "file_path");
                            item.Filename = ExtractJsonField(objJson, "filename");
                            item.InstituteName = ExtractJsonField(objJson, "institute_name");
                            item.AppVersion = ExtractJsonField(objJson, "app_version");
                            item.SchemaRevision = ExtractJsonField(objJson, "schema_revision");
                            item.CreatedAt = ExtractJsonField(objJson, "created_at");
                            item.FileSizeHuman = ExtractJsonField(objJson, "file_size_human");
                            item.CompatibilityMessage = ExtractJsonField(objJson, "compatibility_message");
                            item.Compatible = ExtractJsonBool(objJson, "compatible");
                            string instDisplay = !string.IsNullOrEmpty(item.InstituteName) ? item.InstituteName : "PrathamOne Institute";
                            string sizePart = !string.IsNullOrEmpty(item.FileSizeHuman) ? item.FileSizeHuman : "";
                            item.DisplayLabel = string.Format(
                                "{0}  \u2014  {1}  (v{2}{3})",
                                instDisplay,
                                !string.IsNullOrEmpty(item.Filename) ? item.Filename : item.FilePath,
                                !string.IsNullOrEmpty(item.AppVersion) ? item.AppVersion : "?",
                                !string.IsNullOrEmpty(sizePart) ? ", " + sizePart : ""
                            );
                            if (!string.IsNullOrEmpty(item.FilePath))
                            {
                                items.Add(item);
                            }
                            objStart = -1;
                        }
                    }
                }
                else if (ch == ']' && braceDepth == 0)
                {
                    break;
                }
            }
            return items;
        }

        private void BeginFirstRunBackupCheckAndProceed()
        {
            if (firstRunRestoreCheckDone || firstRunRestoreCheckPending)
            {
                ContinueToWorkspace();
                return;
            }

            string dismissedFlag = Path.Combine(dataRoot, ".first_run_restore_dismissed");
            if (File.Exists(dismissedFlag) || HasRecoveryArg())
            {
                firstRunRestoreCheckDone = true;
                ContinueToWorkspace();
                return;
            }

            string standaloneBackendExe = Path.Combine(appDir, @"backend\prathamone_backend.exe");
            if (!File.Exists(standaloneBackendExe))
            {
                firstRunRestoreCheckDone = true;
                ContinueToWorkspace();
                return;
            }

            firstRunRestoreCheckPending = true;
            Thread discoverThread = new Thread(() =>
            {
                List<DiscoveredBackupItem> found = new List<DiscoveredBackupItem>();
                bool isFreshSeed = false;
                try
                {
                    int exitCode;
                    string outJson;
                    RunBackendUtility("--discover-backups --check-fresh-db", out exitCode, out outJson);
                    isFreshSeed = ExtractJsonBool(outJson, "is_fresh_seed");
                    if (isFreshSeed)
                    {
                        found = ParseDiscoveredBackups(outJson);
                    }
                    LogInfo("[FIRST-RUN DISCOVERY] isFreshSeed=" + isFreshSeed + ", backupsFound=" + found.Count + ", exit=" + exitCode);
                }
                catch (Exception ex)
                {
                    LogInfo("[FIRST-RUN DISCOVERY ERROR] " + ex.Message);
                }
                finally
                {
                    firstRunRestoreCheckPending = false;
                    firstRunRestoreCheckDone = true;
                }

                if (isFreshSeed && found.Count > 0)
                {
                    ShowRestorePromptPanel(found);
                }
                else
                {
                    ContinueToWorkspace();
                }
            });
            discoverThread.IsBackground = true;
            discoverThread.Start();
        }

        private void EnsureRestorePromptPanel()
        {
            if (restorePromptPanel != null) return;

            restorePromptPanel = new Panel();
            restorePromptPanel.Size = new Size(760, 490);
            restorePromptPanel.BackColor = Color.FromArgb(20, 32, 46);
            restorePromptPanel.BorderStyle = BorderStyle.FixedSingle;
            restorePromptPanel.Visible = false;
            restorePromptPanel.Location = new Point(
                Math.Max(20, (this.ClientSize.Width - restorePromptPanel.Width) / 2),
                Math.Max(20, (this.ClientSize.Height - restorePromptPanel.Height) / 2)
            );
            restorePromptPanel.Anchor = AnchorStyles.None;

            Label lblHeader = new Label();
            lblHeader.Text = "PrathamOne EduOS  \u00b7  Existing Data Found";
            lblHeader.Font = new Font("Segoe UI", 14.5F, FontStyle.Bold);
            lblHeader.ForeColor = Color.White;
            lblHeader.Location = new Point(28, 24);
            lblHeader.Size = new Size(700, 32);
            restorePromptPanel.Controls.Add(lblHeader);

            Label lblBadge = new Label();
            lblBadge.Text = "ENCRYPTED .EDU V3 SNAPSHOTS DETECTED ON THIS PC";
            lblBadge.Font = new Font("Consolas", 9.5F, FontStyle.Bold);
            lblBadge.ForeColor = Color.FromArgb(110, 231, 183);
            lblBadge.Location = new Point(28, 58);
            lblBadge.Size = new Size(700, 22);
            restorePromptPanel.Controls.Add(lblBadge);

            Label lblIntro = new Label();
            lblIntro.Text = "Your PrathamOne database is newly initialized. We found verified PrathamOne backups on your drives. Review the snapshot details below and choose whether to restore existing data now or start fresh:";
            lblIntro.Font = new Font("Segoe UI", 9.75F, FontStyle.Regular);
            lblIntro.ForeColor = Color.FromArgb(226, 232, 240);
            lblIntro.Location = new Point(28, 84);
            lblIntro.Size = new Size(700, 42);
            restorePromptPanel.Controls.Add(lblIntro);

            Label lblSelect = new Label();
            lblSelect.Text = "Detected Backup Snapshot (sorted newest-first):";
            lblSelect.Font = new Font("Segoe UI", 9F, FontStyle.Bold);
            lblSelect.ForeColor = Color.FromArgb(148, 163, 184);
            lblSelect.Location = new Point(28, 134);
            lblSelect.Size = new Size(700, 20);
            restorePromptPanel.Controls.Add(lblSelect);

            cmbDiscoveredBackups = new ComboBox();
            cmbDiscoveredBackups.DropDownStyle = ComboBoxStyle.DropDownList;
            cmbDiscoveredBackups.Font = new Font("Segoe UI", 9.5F, FontStyle.Regular);
            cmbDiscoveredBackups.BackColor = Color.FromArgb(15, 23, 34);
            cmbDiscoveredBackups.ForeColor = Color.White;
            cmbDiscoveredBackups.Location = new Point(28, 158);
            cmbDiscoveredBackups.Size = new Size(700, 28);
            cmbDiscoveredBackups.SelectedIndexChanged += (s, e) => UpdateRestorePreviewDetails();
            restorePromptPanel.Controls.Add(cmbDiscoveredBackups);

            lblRestorePreviewDetails = new Label();
            lblRestorePreviewDetails.Font = new Font("Consolas", 9F, FontStyle.Regular);
            lblRestorePreviewDetails.BackColor = Color.FromArgb(15, 23, 34);
            lblRestorePreviewDetails.ForeColor = Color.FromArgb(203, 213, 225);
            lblRestorePreviewDetails.BorderStyle = BorderStyle.FixedSingle;
            lblRestorePreviewDetails.Padding = new Padding(10);
            lblRestorePreviewDetails.Location = new Point(28, 196);
            lblRestorePreviewDetails.Size = new Size(700, 126);
            restorePromptPanel.Controls.Add(lblRestorePreviewDetails);

            Label lblLic = new Label();
            lblLic.Text = "License Key / Recovery Secret (optional \u2014 leave blank if same machine/license):";
            lblLic.Font = new Font("Segoe UI", 8.75F, FontStyle.Regular);
            lblLic.ForeColor = Color.FromArgb(148, 163, 184);
            lblLic.Location = new Point(28, 332);
            lblLic.Size = new Size(700, 20);
            restorePromptPanel.Controls.Add(lblLic);

            txtRestoreLicenseKey = new TextBox();
            txtRestoreLicenseKey.Font = new Font("Consolas", 9.5F, FontStyle.Regular);
            txtRestoreLicenseKey.BackColor = Color.FromArgb(15, 23, 34);
            txtRestoreLicenseKey.ForeColor = Color.White;
            txtRestoreLicenseKey.Location = new Point(28, 354);
            txtRestoreLicenseKey.Size = new Size(700, 26);
            restorePromptPanel.Controls.Add(txtRestoreLicenseKey);

            lblRestoreStatusMessage = new Label();
            lblRestoreStatusMessage.Text = "";
            lblRestoreStatusMessage.Font = new Font("Segoe UI", 9F, FontStyle.Regular);
            lblRestoreStatusMessage.ForeColor = Color.FromArgb(253, 230, 138);
            lblRestoreStatusMessage.Location = new Point(28, 386);
            lblRestoreStatusMessage.Size = new Size(700, 24);
            restorePromptPanel.Controls.Add(lblRestoreStatusMessage);

            btnApproveRestore = CreateRecoveryButton("Approve && Restore Backup", 28, 418, 340, Color.FromArgb(5, 150, 105));
            btnApproveRestore.Click += OnApproveRestoreClicked;
            restorePromptPanel.Controls.Add(btnApproveRestore);

            btnStartFresh = CreateRecoveryButton("Start Fresh Instead", 388, 418, 340, Color.FromArgb(71, 85, 105));
            btnStartFresh.Click += OnStartFreshClicked;
            restorePromptPanel.Controls.Add(btnStartFresh);

            this.Controls.Add(restorePromptPanel);
        }

        private void UpdateRestorePreviewDetails()
        {
            if (cmbDiscoveredBackups == null || lblRestorePreviewDetails == null) return;
            DiscoveredBackupItem item = cmbDiscoveredBackups.SelectedItem as DiscoveredBackupItem;
            if (item == null) return;

            lblRestorePreviewDetails.Text = string.Format(
                "Institute   : {0}\r\n" +
                "File Path   : {1}\r\n" +
                "Version     : App v{2}  |  Schema Rev: {3}\r\n" +
                "Created     : {4}  |  Size: {5}\r\n" +
                "Status      : {6}",
                !string.IsNullOrEmpty(item.InstituteName) ? item.InstituteName : "PrathamOne Institute",
                item.FilePath,
                !string.IsNullOrEmpty(item.AppVersion) ? item.AppVersion : "Unknown",
                !string.IsNullOrEmpty(item.SchemaRevision) ? item.SchemaRevision : "Unknown",
                !string.IsNullOrEmpty(item.CreatedAt) ? item.CreatedAt : "Unknown",
                !string.IsNullOrEmpty(item.FileSizeHuman) ? item.FileSizeHuman : "Unknown",
                !string.IsNullOrEmpty(item.CompatibilityMessage) ? item.CompatibilityMessage : (item.Compatible ? "Compatible" : "Version mismatch")
            );

            if (btnApproveRestore != null && !isRestoreInProgress)
            {
                btnApproveRestore.Enabled = item.Compatible;
            }
            if (lblRestoreStatusMessage != null && !isRestoreInProgress)
            {
                lblRestoreStatusMessage.Text = item.Compatible
                    ? "Ready to verify cryptographic HMAC and restore."
                    : item.CompatibilityMessage;
            }
        }

        private void ShowRestorePromptPanel(List<DiscoveredBackupItem> backups)
        {
            if (this.InvokeRequired)
            {
                this.Invoke(new Action(() => ShowRestorePromptPanel(backups)));
                return;
            }

            EnsureRestorePromptPanel();
            discoveredBackupsList = backups ?? new List<DiscoveredBackupItem>();
            cmbDiscoveredBackups.Items.Clear();
            for (int i = 0; i < discoveredBackupsList.Count; i++)
            {
                cmbDiscoveredBackups.Items.Add(discoveredBackupsList[i]);
            }
            if (cmbDiscoveredBackups.Items.Count > 0)
            {
                cmbDiscoveredBackups.SelectedIndex = 0;
            }
            UpdateRestorePreviewDetails();

            restorePromptVisible = true;
            if (splashPanel != null) splashPanel.Visible = false;
            if (webView != null) webView.Visible = false;
            restorePromptPanel.Visible = true;
            restorePromptPanel.BringToFront();
        }

        private void StopBackendProcessOnly()
        {
            try
            {
                if (backendProcess != null && !backendProcess.HasExited)
                {
                    if (appPort > 0 && !string.IsNullOrEmpty(desktopToken))
                    {
                        try
                        {
                            string shutdownUrl = (string.IsNullOrEmpty(appScheme) ? "https" : appScheme) + "://127.0.0.1:" + appPort + "/_desktop/shutdown";
                            HttpWebRequest req = (HttpWebRequest)WebRequest.Create(shutdownUrl);
                            req.Method = "POST";
                            req.Timeout = 1500;
                            req.ReadWriteTimeout = 1500;
                            req.ContentLength = 0;
                            req.Headers.Add("X-Pratham-Client-Token", desktopToken);
                            using (HttpWebResponse resp = (HttpWebResponse)req.GetResponse()) { }
                        }
                        catch { }
                        backendProcess.WaitForExit(3500);
                    }
                    if (!backendProcess.HasExited)
                    {
                        backendProcess.Kill();
                    }
                }
            }
            catch { }

            try
            {
                foreach (string procName in new string[] { "prathamone_backend", "pythonw" })
                {
                    foreach (Process p in Process.GetProcessesByName(procName))
                    {
                        try { p.Kill(); } catch { }
                    }
                }
            }
            catch { }
        }

        private void OnApproveRestoreClicked(object sender, EventArgs e)
        {
            if (isRestoreInProgress || cmbDiscoveredBackups == null) return;
            DiscoveredBackupItem selected = cmbDiscoveredBackups.SelectedItem as DiscoveredBackupItem;
            if (selected == null) return;
            if (!selected.Compatible)
            {
                lblRestoreStatusMessage.Text = selected.CompatibilityMessage;
                return;
            }

            isRestoreInProgress = true;
            btnApproveRestore.Enabled = false;
            btnStartFresh.Enabled = false;
            cmbDiscoveredBackups.Enabled = false;
            txtRestoreLicenseKey.Enabled = false;
            lblRestoreStatusMessage.ForeColor = Color.FromArgb(147, 197, 253);
            lblRestoreStatusMessage.Text = "Verifying HMAC, recreating schema, and running Alembic migrations...";

            string backupPath = selected.FilePath;
            string licKey = txtRestoreLicenseKey != null ? txtRestoreLicenseKey.Text.Trim() : "";

            Thread restoreThread = new Thread(() =>
            {
                StopBackendProcessOnly();
                string args = "--restore-backup \"" + backupPath + "\" --approve-restore";
                if (!string.IsNullOrEmpty(licKey))
                {
                    args += " --license-key \"" + licKey + "\"";
                }
                int exitCode;
                string outJson;
                RunBackendUtility(args, out exitCode, out outJson);
                string outcome = ExtractJsonField(outJson, "outcome");
                string msg = ExtractJsonField(outJson, "error");
                if (string.IsNullOrEmpty(msg)) msg = ExtractJsonField(outJson, "message");
                LogInfo("[FIRST-RUN RESTORE] exit=" + exitCode + " outcome=" + outcome + " msg=" + msg);

                if (exitCode == 0 && string.Equals(outcome, "restored", StringComparison.OrdinalIgnoreCase))
                {
                    this.BeginInvoke(new Action(() =>
                    {
                        isRestoreInProgress = false;
                        restorePromptVisible = false;
                        restorePromptPanel.Visible = false;
                        isServiceReady = false;
                        if (splashPanel != null) splashPanel.Visible = true;
                        if (lblSplashStatus != null) lblSplashStatus.Text = "Backup restored! Launching your PrathamOne EduOS workspace...";
                        Thread restartThread = new Thread(StartServices);
                        restartThread.IsBackground = true;
                        restartThread.Start();
                    }));
                }
                else
                {
                    this.BeginInvoke(new Action(() =>
                    {
                        isRestoreInProgress = false;
                        btnApproveRestore.Enabled = true;
                        btnStartFresh.Enabled = true;
                        cmbDiscoveredBackups.Enabled = true;
                        txtRestoreLicenseKey.Enabled = true;
                        lblRestoreStatusMessage.ForeColor = Color.FromArgb(252, 165, 165);
                        if (exitCode == 2)
                        {
                            lblRestoreStatusMessage.Text = "Unlock key required: enter the backup's License Key or Recovery Secret above.";
                            txtRestoreLicenseKey.Focus();
                        }
                        else
                        {
                            lblRestoreStatusMessage.Text = !string.IsNullOrEmpty(msg) ? msg : "Restore did not succeed (code " + exitCode + ").";
                        }
                    }));
                }
            });
            restoreThread.IsBackground = true;
            restoreThread.Start();
        }

        private void OnStartFreshClicked(object sender, EventArgs e)
        {
            if (isRestoreInProgress) return;
            try
            {
                File.WriteAllText(
                    Path.Combine(dataRoot, ".first_run_restore_dismissed"),
                    DateTime.UtcNow.ToString("o") + Environment.NewLine
                );
            }
            catch { }

            restorePromptVisible = false;
            if (restorePromptPanel != null) restorePromptPanel.Visible = false;
            if (splashPanel != null) splashPanel.Visible = true;
            if (lblSplashStatus != null) lblSplashStatus.Text = "Starting fresh PrathamOne EduOS workspace...";
            ContinueToWorkspace();
        }

        private void OnOpenDiagnosticsLogClicked(object sender, EventArgs e)
        {
            try
            {
                string targetLogsDir = !string.IsNullOrEmpty(logsDir)
                    ? logsDir
                    : Program.ResolveWritableLogsDir(appDir, dataRoot);
                if (!Directory.Exists(targetLogsDir))
                {
                    Directory.CreateDirectory(targetLogsDir);
                }
                Process.Start("explorer.exe", "\"" + targetLogsDir + "\"");
                LogInfo("[RECOVERY] Opened diagnostics logs folder: " + targetLogsDir);
            }
            catch (Exception ex)
            {
                LogInfo("[RECOVERY] Open diagnostics log failed: " + ex.Message);
            }
        }

        private void OnRetryLaunchClicked(object sender, EventArgs e)
        {
            if (isRecoveryBusy) return;
            ShutdownServices();
            isServiceReady = false;
            if (recoveryPanel != null) recoveryPanel.Visible = false;
            if (splashPanel != null) splashPanel.Visible = true;
            if (lblSplashStatus != null) lblSplashStatus.Text = "Re-initializing PrathamOne Data Vault and services...";
            Thread retryThread = new Thread(StartServices);
            retryThread.IsBackground = true;
            retryThread.Start();
        }

        private void OnTrayCopyLanUrl(object sender, EventArgs e)
        {
            string localIp = GetLocalIpAddress();
            string lanUrl = appScheme + "://" + localIp + ":" + appPort + "/";
            Clipboard.SetText(lanUrl);
            trayIcon.ShowBalloonTip(2000, "PrathamOne EduOS", "LAN URL copied to clipboard:\n" + lanUrl, ToolTipIcon.Info);
        }

        private string GetLocalIpAddress()
        {
            try
            {
                using (Socket socket = new Socket(AddressFamily.InterNetwork, SocketType.Dgram, 0))
                {
                    socket.Connect("8.8.8.8", 65530);
                    IPEndPoint endPoint = socket.LocalEndPoint as IPEndPoint;
                    return endPoint.Address.ToString();
                }
            }
            catch
            {
                return "127.0.0.1";
            }
        }

        private void OnTrayExit(object sender, EventArgs e)
        {
            this.Close();
        }

        private void MainWindow_FormClosing(object sender, FormClosingEventArgs e)
        {
            LogInfo("[CLOSING] MainWindow_FormClosing. CloseReason=" + e.CloseReason + " isExiting=" + isExiting);
            if (isExiting) return;
            isExiting = true;

            // Hide window, dispose WebView2, and hide tray icon immediately for responsive UX
            this.Hide();
            try
            {
                if (webView != null) webView.Dispose();
            }
            catch { }
            if (trayIcon != null)
            {
                trayIcon.Visible = false;
                trayIcon.Dispose();
            }

            // Perform complete graceful shutdown of backend and PostgreSQL
            ShutdownServices();
        }

        private void ShutdownServices()
        {
            // 1-2. Request graceful backend shutdown & clean up orphaned worker processes
            StopBackendProcessOnly();

            // 3. Gracefully stop PrathamOne Data Vault cluster
            try
            {
                string dsCtl = Path.Combine(appDir, @"runtime\datastore\bin\pg_ctl.exe");
                if (!File.Exists(dsCtl))
                {
                    dsCtl = Path.Combine(appDir, @"pgsql\bin\pg_ctl.exe");
                }
                string appDataDir = Path.Combine(appDir, "data");
                string userDataDir = Path.Combine(dataRoot, "data");
                string dataDir = File.Exists(Path.Combine(userDataDir, "PG_VERSION"))
                    ? userDataDir
                    : appDataDir;
                if (File.Exists(dsCtl) && Directory.Exists(dataDir))
                {
                    LogDatastore("Stopping PrathamOne Data Vault cleanly (dataDir=" + dataDir + ")");
                    ProcessStartInfo psi = new ProcessStartInfo();
                    psi.FileName = dsCtl;
                    psi.Arguments = "stop -D \"" + dataDir + "\" -m fast";
                    psi.CreateNoWindow = true;
                    psi.UseShellExecute = false;
                    psi.WindowStyle = ProcessWindowStyle.Hidden;
                    Process p = Process.Start(psi);
                    if (p != null)
                    {
                        p.WaitForExit(8000);
                        LogDatastore("PrathamOne Data Vault stop completed (exit=" + (p.HasExited ? p.ExitCode.ToString() : "timeout") + ")");
                    }
                }
            }
            catch (Exception ex)
            {
                LogDatastore("Data Vault shutdown warning: " + ex.Message);
            }
        }
    }
}
