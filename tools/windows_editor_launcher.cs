using System;
using System.Collections.Generic;
using System.ComponentModel;
using System.Diagnostics;
using System.IO;
using System.Reflection;
using System.Windows.Forms;

[assembly: AssemblyTitle("LoreEngine Editor")]
[assembly: AssemblyProduct("LoreEngine")]
[assembly: AssemblyVersion("1.0.0.0")]
[assembly: AssemblyFileVersion("1.0.0.0")]

internal static class WindowsEditorLauncher
{
    [STAThread]
    private static int Main()
    {
        string root = AppDomain.CurrentDomain.BaseDirectory;
        string interpreter = Path.Combine(root, "python", "python.exe");
        string app = Path.Combine(root, "app");
        if (!File.Exists(interpreter) || !Directory.Exists(app))
            return Report("Keep LoreEngineEditor.exe with the app and python folders from the v1 editor package.");

        var start = new ProcessStartInfo(interpreter, "-B -m loreengine.editor")
        {
            WorkingDirectory = app,
            UseShellExecute = false,
            CreateNoWindow = true,
            RedirectStandardError = true
        };

        try
        {
            using (Process editor = Process.Start(start))
            {
                var tail = new Queue<string>();
                string line;
                while ((line = editor.StandardError.ReadLine()) != null)
                {
                    if (tail.Count == 16)
                        tail.Dequeue();
                    tail.Enqueue(line);
                }
                editor.WaitForExit();
                if (editor.ExitCode == 0)
                    return 0;
                return Report("The editor exited with code " + editor.ExitCode + ".\n\n" +
                    String.Join("\n", tail.ToArray()));
            }
        }
        catch (Win32Exception error)
        {
            return Report(error.Message);
        }
        catch (IOException error)
        {
            return Report(error.Message);
        }
    }

    private static int Report(string message)
    {
        MessageBox.Show(message, "LoreEngine Editor 1.0.0", MessageBoxButtons.OK, MessageBoxIcon.Error);
        return 1;
    }
}
