using System;
using System.Diagnostics;
using System.IO;
using System.Text;
using System.Windows.Forms;
class Launcher {
    static string Quote(string value) {
        var b = new StringBuilder("\""); int slashes = 0;
        foreach (char c in value) {
            if (c == '\\') { slashes++; continue; }
            if (c == '"') b.Append('\\', slashes * 2 + 1);
            else b.Append('\\', slashes);
            b.Append(c); slashes = 0;
        }
        b.Append('\\', slashes * 2); b.Append('"'); return b.ToString();
    }
    [STAThread] static int Main(string[] args) {
        try {
            string script = Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "launcher.py");
            if (!File.Exists(script)) throw new FileNotFoundException("Falta launcher.py junto al ejecutable", script);
            string python = Environment.GetEnvironmentVariable("T285_PYTHON");
            if (String.IsNullOrEmpty(python)) python = "python.exe";
            string arguments = Quote(script);
            foreach (string arg in args) arguments += " " + Quote(arg);
            var info = new ProcessStartInfo(python, arguments);
            info.UseShellExecute = false; info.CreateNoWindow = true;
            using (var process = Process.Start(info)) { process.WaitForExit(); return process.ExitCode; }
        } catch (Exception ex) {
            MessageBox.Show(ex.Message + "\nRequiere Python 3 con Tk. Configure T285_PYTHON si no esta en PATH.", "T285", MessageBoxButtons.OK, MessageBoxIcon.Error);
            return 1;
        }
    }
}
