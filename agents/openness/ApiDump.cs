using System;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Collections.Generic;

internal static class ApiDump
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
        var patterns = args.Length == 0 ? new[] { "Subnet" } : args;
        Type[] types;
        try { types = asm.GetTypes(); }
        catch (ReflectionTypeLoadException ex) { types = ex.Types.Where(t => t != null).ToArray(); }
        var publicTypes = types.Where(t => t.IsPublic || t.IsNestedPublic).ToArray();
        Console.WriteLine("types=" + publicTypes.Length);
        foreach (var pat in patterns)
        {
            Console.WriteLine("\n##### PATTERN " + pat);
            foreach (var t in publicTypes.Where(t => System.Text.RegularExpressions.Regex.IsMatch(t.FullName, pat)).OrderBy(t => t.FullName))
            {
                Console.WriteLine("\n== " + t.FullName + (t.BaseType != null ? " : " + t.BaseType.FullName : "") + (t.IsInterface ? " [interface]" : "") + (t.IsEnum ? " [enum]" : ""));
                if (t.IsEnum) { Console.WriteLine("   values: " + string.Join(", ", Enum.GetNames(t))); continue; }
                foreach (var p in t.GetProperties(BindingFlags.Public | BindingFlags.Instance | BindingFlags.Static | BindingFlags.DeclaredOnly))
                    Console.WriteLine("   P " + p.PropertyType.Name + " " + p.Name + (p.CanWrite ? " {set}" : ""));
                foreach (var m in t.GetMethods(BindingFlags.Public | BindingFlags.Instance | BindingFlags.Static | BindingFlags.DeclaredOnly).Where(m => !m.IsSpecialName))
                    Console.WriteLine("   M " + m.ReturnType.Name + " " + m.Name + "(" + string.Join(", ", m.GetParameters().Select(x => x.ParameterType.Name + " " + x.Name)) + ")");
                foreach (var f in t.GetFields(BindingFlags.Public | BindingFlags.Static | BindingFlags.Instance | BindingFlags.DeclaredOnly))
                    Console.WriteLine("   F " + f.FieldType.Name + " " + f.Name);
            }
        }
        return 0;
    }
}
