using System;
using System.Diagnostics;
using System.IO;
using System.IO.Compression;
using System.Reflection;
using System.Threading;
using System.Windows.Forms;

[assembly: AssemblyTitle("Yapı")]
[assembly: AssemblyProduct("Yapı")]
[assembly: AssemblyDescription("Yerel satranç analizi")]
[assembly: AssemblyVersion("1.0.0.0")]

internal static class YapiLauncher
{
    static void Unpack(string name, string folder)
    {
        Directory.CreateDirectory(folder);
        using (Stream stream = Assembly.GetExecutingAssembly().GetManifestResourceStream(name))
        using (var archive = new ZipArchive(stream, ZipArchiveMode.Read))
            archive.ExtractToDirectory(folder);
    }

    static void Cleanup(string path)
    {
        for (int i = 0; i < 5; i++)
        {
            try { Directory.Delete(path, true); return; }
            catch (DirectoryNotFoundException) { return; }
            catch (IOException) { Thread.Sleep(200); }
            catch (UnauthorizedAccessException) { Thread.Sleep(200); }
        }
    }

    [STAThread]
    static int Main(string[] args)
    {
        bool test = args.Length == 1 && args[0] == "--test";
        string work = null;
        try
        {
            string home = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "Yapi");
            string runId = Guid.NewGuid().ToString("N");
            string parent = test ? AppDomain.CurrentDomain.BaseDirectory : home;
            work = Path.Combine(parent, "run-" + runId);
            string data = test ? Path.Combine(work, "profil") : Path.Combine(home, "profil");
            Directory.CreateDirectory(data);
            Unpack("app.zip", work);
            Unpack("python.zip", Path.Combine(work, ".yapi", "python"));
            Unpack("stockfish.zip", Path.Combine(work, ".yapi", "stockfish"));
            string python = Path.Combine(work, ".yapi", "python", test ? "python.exe" : "pythonw.exe");
            var start = new ProcessStartInfo(python, "-I -B -X utf8 " + (test ? "paket_kontrol.py" : "ekran.pyw"));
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
        finally { if (work != null) Cleanup(work); }
    }
}
