using System;
using System.IO;
using System.Linq;
using System.Reflection;

internal static class MethodSearch
{
    private const string Api = @"D:\PLC\Automation\Portal V16\PublicAPI\V16";
    private const string BinApi = @"D:\PLC\Automation\Portal V16\Bin\PublicAPI";
    private static int Main(string[] args)
    {
        AppDomain.CurrentDomain.AssemblyResolve += (s, e) =>
        {
            var name = new AssemblyName(e.Name).Name + ".dll";
            foreach (var dir in new[] { Api, BinApi })
            {
                var p = Path.Combine(dir, name);
                if (File.Exists(p)) return Assembly.LoadFrom(p);
            }
            return null;
        };
        var asm = Assembly.LoadFrom(Path.Combine(Api, "Siemens.Engineering.dll"));
        Type[] types;
        try { types = asm.GetTypes(); } catch (ReflectionTypeLoadException ex) { types = ex.Types.Where(t => t != null).ToArray(); }
        var pat = args[0];
        foreach (var t in types.Where(x => x.IsPublic).OrderBy(x => x.FullName))
        {
            MethodInfo[] methods;
            try { methods = t.GetMethods(BindingFlags.Public | BindingFlags.Instance | BindingFlags.Static | BindingFlags.DeclaredOnly); }
            catch { continue; }
            foreach (var m in methods.Where(m => System.Text.RegularExpressions.Regex.IsMatch(m.Name, pat)))
                Console.WriteLine(t.FullName + " :: " + m.ReturnType.Name + " " + m.Name + "(" + string.Join(", ", m.GetParameters().Select(x => x.ParameterType.Name + " " + x.Name)) + ")");
        }
        return 0;
    }
}
