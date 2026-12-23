using System;
using System.Diagnostics;
using System.IO;
using System.Reflection;
using System.Windows.Forms;

[assembly: AssemblyTitle("Yapı")]
[assembly: AssemblyProduct("Yapı")]
[assembly: AssemblyDescription("Yerel satranç analizi")]
[assembly: AssemblyVersion("1.1.0.0")]

internal static class YapiLauncher
{
    [STAThread]
    static int Main(string[] args)
    {
        bool test = args.Length == 1 && args[0] == "--test";
        try
        {
            string work = Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "nessesary");
            string runtime = Path.Combine(work, ".yapi");
            string python = Path.Combine(runtime, "python", test ? "python.exe" : "pythonw.exe");
            string script = test ? "paket_kontrol.py" : "ekran.pyw";
            if (!File.Exists(python) || !File.Exists(Path.Combine(work, script)) ||
                !File.Exists(Path.Combine(runtime, "stockfish", "stockfish-windows-x86-64-universal.exe")) ||
                !File.Exists(Path.Combine(work, "assets", "yapi.ico")) ||
                !File.Exists(Path.Combine(work, "assets", "yapi.png")))
                throw new FileNotFoundException("Yapı.exe ile nessesary klasörünü birlikte tutun. ZIP dosyasının tamamını çıkarın.");

            string home = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
            string data = test ? Path.Combine(Path.GetTempPath(), Guid.NewGuid().ToString("N"))
                               : Path.Combine(home, "Yapi", "profil");
            if (!test) Directory.CreateDirectory(data);
            var start = new ProcessStartInfo(python, "-I -B -X utf8 " + script);
            start.WorkingDirectory = work;
            start.UseShellExecute = false;
            start.CreateNoWindow = true;
            start.RedirectStandardError = true;
            start.StandardErrorEncoding = System.Text.Encoding.UTF8;
            start.EnvironmentVariables["YAPI_EXE_DATA"] = data;
            foreach (string key in new [] { "PYTHONHOME", "PYTHONPATH", "TCL_LIBRARY", "TK_LIBRARY" })
                start.EnvironmentVariables.Remove(key);
            using (Process child = Process.Start(start))
            {
                string error = child.StandardError.ReadToEnd();
                child.WaitForExit();
                if (child.ExitCode != 0)
                    throw new Exception(error.Length == 0 ? "Uygulama kodu " + child.ExitCode : error);
            }
            return 0;
        }
        catch (Exception ex)
        {
            if (test) Console.Error.WriteLine(ex);
            else MessageBox.Show("Yapı çalıştırılamadı.\n\n" + ex.Message,
                                 "Yapı", MessageBoxButtons.OK, MessageBoxIcon.Error);
            return 1;
        }
    }
}
