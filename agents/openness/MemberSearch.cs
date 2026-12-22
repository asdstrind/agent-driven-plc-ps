using System;
using System.IO;
using System.Linq;
using System.Reflection;

internal static class MemberSearch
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
        var pat = new System.Text.RegularExpressions.Regex(args[0]);
        foreach (var t in types.Where(x => x.IsPublic).OrderBy(x => x.FullName))
        {
            try
            {
                foreach (var p in t.GetProperties(BindingFlags.Public | BindingFlags.Instance | BindingFlags.Static | BindingFlags.DeclaredOnly))
                    if (pat.IsMatch(p.PropertyType.Name) || pat.IsMatch(p.Name))
                        Console.WriteLine("PROP " + t.FullName + " :: " + p.PropertyType.Name + " " + p.Name);
                foreach (var m in t.GetMethods(BindingFlags.Public | BindingFlags.Instance | BindingFlags.Static | BindingFlags.DeclaredOnly).Where(m => !m.IsSpecialName))
                    if (pat.IsMatch(m.Name) || m.GetParameters().Any(x => pat.IsMatch(x.ParameterType.Name)))
                        Console.WriteLine("METH " + t.FullName + " :: " + m.ReturnType.Name + " " + m.Name + "(" + string.Join(", ", m.GetParameters().Select(x => x.ParameterType.Name + " " + x.Name)) + ")");
            }
            catch { }
        }
        return 0;
    }
}
