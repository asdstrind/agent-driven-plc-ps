// Plan-driven TIA Portal V16 Openness helper for technology objects / motion control.
// Built for this task only; not part of the tia-portal-v16 skill runtime.
//
// Usage:
//   MotionConfig.exe <project.ap16> <portalPid> <opsFile> [--save]
// Ops file is UTF-8 text: one operation per line, fields separated by '|', '#' starts a comment.
// Full log: <opsFile>.log.txt (UTF-8).
using System;
using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Runtime.CompilerServices;
using System.Text;
using System.Text.RegularExpressions;
using Siemens.Engineering;
using Siemens.Engineering.Compiler;
using Siemens.Engineering.HW;
using Siemens.Engineering.HW.Features;
using Siemens.Engineering.SW;
using Siemens.Engineering.SW.Blocks;
using Siemens.Engineering.SW.TechnologicalObjects;
using SoftwareContainer = Siemens.Engineering.HW.Features.SoftwareContainer;
using FeatureNetworkInterface = Siemens.Engineering.HW.Features.NetworkInterface;

internal static class MotionConfig
{
    private const string Api = @"D:\PLC\Automation\Portal V16\PublicAPI\V16";
    private const string BinApi = @"D:\PLC\Automation\Portal V16\Bin\PublicAPI";

    private static readonly StringBuilder LogText = new StringBuilder();
    private static readonly Dictionary<string, object> Kept = new Dictionary<string, object>(StringComparer.OrdinalIgnoreCase);
    private static bool _failed;

    private static int Main(string[] args)
    {
        AppDomain.CurrentDomain.AssemblyResolve += ResolveAssembly;
        try
        {
            if (args.Length == 1 && args[0] == "--capabilities")
            {
                Console.WriteLine("{\"version\":\"2.0\",\"ops\":\"plan-file\",\"modes\":[\"inspect\",\"devices\",\"items\",\"plcs\",\"blocks\",\"tos\",\"toparams\",\"tocreate\",\"toexport\",\"toimport\",\"compilehw\",\"compilesw\",\"attrs\",\"attrget\",\"attrset\",\"hwdump\",\"get\",\"set\",\"invoke\",\"dump\",\"type\",\"keep\",\"save\",\"sleep\",\"probeiso\"]}");
                return 0;
            }
            if (args.Length < 3)
            {
                Console.Error.WriteLine("Usage: MotionConfig.exe <project.ap16> <portalPid> <opsFile> [--save]");
                return 2;
            }
            var projectPath = Path.GetFullPath(args[0]);
            var pid = int.Parse(args[1], CultureInfo.InvariantCulture);
            var opsFile = Path.GetFullPath(args[2]);
            var saveAtEnd = args.Skip(3).Any(a => a == "--save");
            if (!File.Exists(projectPath)) throw new FileNotFoundException("Project not found", projectPath);
            if (!File.Exists(opsFile)) throw new FileNotFoundException("Ops file not found", opsFile);
            var logPath = opsFile + ".log.txt";
            try
            {
                return Execute(projectPath, pid, opsFile, saveAtEnd);
            }
            finally
            {
                try { File.WriteAllText(logPath, LogText.ToString(), new UTF8Encoding(false)); }
                catch (Exception writeError) { Console.Error.WriteLine("log write failed: " + writeError.Message); }
            }
        }
        catch (Exception error)
        {
            Console.Error.WriteLine("FATAL: " + error);
            LogText.AppendLine("FATAL: " + error);
            return 1;
        }
    }

    private static Assembly ResolveAssembly(object sender, ResolveEventArgs request)
    {
        var name = new AssemblyName(request.Name).Name + ".dll";
        foreach (var dir in new[] { Api, BinApi })
        {
            var candidate = Path.Combine(dir, name);
            if (File.Exists(candidate)) return Assembly.LoadFrom(candidate);
        }
        return null;
    }

    private static void Log(string line)
    {
        LogText.AppendLine(line);
        Console.WriteLine(line);
    }

    [MethodImpl(MethodImplOptions.NoInlining)]
    private static int Execute(string projectPath, int pid, string opsFile, bool saveAtEnd)
    {
        var expected = new FileInfo(projectPath);
        var process = TiaPortal.GetProcesses().Single(item => item.Id == pid);
        if (process.ProjectPath != null
            && !string.Equals(process.ProjectPath.FullName, expected.FullName, StringComparison.OrdinalIgnoreCase))
        {
            throw new InvalidOperationException("The selected Portal PID has another project open: " + process.ProjectPath.FullName);
        }
        using (var portal = process.Attach())
        {
            var borrowed = false;
            Project project = null;
            foreach (Project open in portal.Projects)
                if (string.Equals(open.Path.FullName, expected.FullName, StringComparison.OrdinalIgnoreCase)) { project = open; borrowed = true; }
            if (project == null) { project = portal.Projects.Open(expected); }
            if (!string.Equals(project.Path.FullName, expected.FullName, StringComparison.OrdinalIgnoreCase))
                throw new InvalidOperationException("Unexpected project identity: " + project.Path.FullName);
            Log("PROJECT: " + project.Path.FullName);
            Log("BORROWED: " + borrowed);
            try
            {
                var ops = ReadOps(opsFile);
                Log("OPS: " + ops.Count);
                foreach (var op in ops)
                {
                    if (_failed) break;
                    Log("---- [" + op[0] + "]  " + string.Join(" | ", op.Skip(1)));
                    var started = DateTime.Now;
                    try
                    {
                        RunOp(project, op);
                    }
                    catch (Exception opError)
                    {
                        _failed = true;
                        Log("ERROR: " + opError.GetType().Name + ": " + opError.Message);
                        Log("ERROR-DETAIL: " + opError);
                    }
                    Log("ELAPSED: " + (DateTime.Now - started).TotalSeconds.ToString("0.0", CultureInfo.InvariantCulture) + " s");
                    Log("STATE: IsModified=" + project.IsModified);
                }
                if (saveAtEnd && !_failed)
                {
                    project.Save();
                    Log("SAVED: " + project.Path.FullName + "  IsModified=" + project.IsModified);
                }
                else if (_failed)
                {
                    Log("NOT-SAVED because an operation failed. IsModified=" + project.IsModified);
                }
                return _failed ? 3 : 0;
            }
            finally
            {
                Log("FINAL: IsModified=" + project.IsModified + " borrowed=" + borrowed);
            }
        }
    }

    private static List<List<string>> ReadOps(string opsFile)
    {
        var result = new List<List<string>>();
        var lineNumber = 0;
        foreach (var raw in File.ReadAllLines(opsFile, Encoding.UTF8))
        {
            lineNumber++;
            var line = raw.Trim();
            if (line.Length == 0 || line.StartsWith("#")) continue;
            var fields = line.Split('|').Select(f => f.Trim()).ToList();
            if (fields[0].Length == 0) throw new InvalidDataException("Missing op name at line " + lineNumber);
            result.Add(fields);
        }
        return result;
    }

    private static void RunOp(Project project, List<string> op)
    {
        var name = op[0].ToLowerInvariant();
        switch (name)
        {
            case "inspect": Inspect(project); return;
            case "devices": ListDevices(project); return;
            case "items": Items(project, Args(op, 1)); return;
            case "hwdump": HwDump(project, Args(op, 1)); return;
            case "plcs": Plcs(project); return;
            case "blocks": Blocks(project, Args(op, 1)); return;
            case "tos": Tos(project, Args(op, 1)); return;
            case "toparams": ToParams(project, Args(op, 2)); return;
            case "tocreate": ToCreate(project, Args(op, 4)); return;
            case "toexport": ToExport(project, Args(op, 3)); return;
            case "toimport": ToImport(project, Args(op, 2)); return;
            case "hwexport": HwExport(project, Args(op, 2)); return;
            case "getservice": GetServiceOp(project, Args(op, 2)); return;
            case "keepservice": KeepServiceOp(project, Args(op, 3)); return;
            case "setparam": SetParam(project, Args(op, 4)); return;
            case "param": GetParam(project, Args(op, 3)); return;
            case "params": FilterParams(project, Args(op, 3)); return;
            case "attrnames": AttrNames(project, Args(op, 1)); return;
            case "list": ListOp(project, Args(op, 1)); return;
            case "delete": DeleteOp(project, Args(op, 1)); return;
            case "compilehw": CompileDevice(project, Args(op, 1)); return;
            case "compilesw": CompileSoftware(project, Args(op, 1)); return;
            case "attrs": Attrs(project, Args(op, 1)); return;
            case "attrget": AttrGet(project, Args(op, 2)); return;
            case "attrset": AttrSet(project, Args(op, 3)); return;
            case "probeiso": ProbeIso(project, Args(op, 1)); return;
            case "get": GetOp(project, Args(op, 1)); return;
            case "set": SetOp(project, Args(op, 2)); return;
            case "invoke": InvokeOp(project, Args(op, 1)); return;
            case "dump": Dump(project, Args(op, 1)); return;
            case "type": TypeOp(Args(op, 1)); return;
            case "keep": KeepOp(project, Args(op, 2)); return;
            case "save": project.Save(); Log("RESULT: saved IsModified=" + project.IsModified); return;
            case "sleep": System.Threading.Thread.Sleep(int.Parse(op[1], CultureInfo.InvariantCulture)); return;
            default: throw new ArgumentException("Unknown op: " + op[0]);
        }
    }

    // ---------------- hardware export / technology object parameters ----------------

    private static void HwExport(Project project, string[] args)
    {
        var device = RequireDevice(project, args[0]);
        var file = new FileInfo(Path.GetFullPath(args[1]));
        if (file.Directory != null && !file.Directory.Exists) file.Directory.Create();
        var exportMethod = device.GetType().GetMethods(BindingFlags.Public | BindingFlags.Instance)
            .FirstOrDefault(m => m.Name == "Export" && m.GetParameters().Length == 2);
        if (exportMethod == null) throw new InvalidOperationException("Device has no Export(FileInfo, ExportOptions)");
        foreach (var option in new[] { ExportOptions.WithDefaults, ExportOptions.None })
        {
            try
            {
                if (file.Exists) file.Delete();
                exportMethod.Invoke(device, new object[] { file, option });
                Log("RESULT: hwexport(" + option + ") device='" + device.Name + "' file='" + file.FullName + "' bytes=" + file.Length);
                return;
            }
            catch (Exception error)
            {
                var inner = error.InnerException ?? error;
                Log("  export " + option + " failed: " + inner.GetType().Name + ": " + inner.Message);
            }
        }
        throw new InvalidOperationException("Device export failed for " + device.Name);
    }

    private static Type FindPublicApiType(string typeName)
    {
        foreach (var assembly in AppDomain.CurrentDomain.GetAssemblies())
        {
            Type[] types;
            try { types = assembly.GetTypes(); }
            catch (ReflectionTypeLoadException ex) { types = ex.Types.Where(t => t != null).ToArray(); }
            catch { continue; }
            var found = types.FirstOrDefault(t => string.Equals(t.FullName, typeName, StringComparison.OrdinalIgnoreCase));
            if (found != null) return found;
        }
        foreach (var assembly in AppDomain.CurrentDomain.GetAssemblies())
        {
            Type[] types;
            try { types = assembly.GetTypes(); }
            catch { continue; }
            var found = types.FirstOrDefault(t => string.Equals(t.Name, typeName, StringComparison.OrdinalIgnoreCase));
            if (found != null) return found;
        }
        throw new InvalidOperationException("Openness type not found: " + typeName);
    }

    private static object CallGetService(object owner, string typeName)
    {
        var target = FindPublicApiType(typeName);
        var method = owner.GetType().GetMethods(BindingFlags.Public | BindingFlags.Instance)
            .FirstOrDefault(m => m.Name == "GetService" && m.IsGenericMethodDefinition && m.GetParameters().Length == 0);
        if (method == null) throw new InvalidOperationException("Object has no generic GetService<T>(): " + owner.GetType().FullName);
        var closed = method.MakeGenericMethod(target);
        try
        {
            var result = closed.Invoke(owner, null);
            Log("  GetService<" + target.FullName + ">() -> " + (result == null ? "<null>" : result.GetType().FullName));
            return result;
        }
        catch (Exception error)
        {
            var inner = error.InnerException ?? error;
            throw new InvalidOperationException("GetService<" + target.FullName + ">() failed: " + inner.GetType().Name + ": " + inner.Message);
        }
    }

    private static void GetServiceOp(Project project, string[] args)
    {
        var owner = Resolve(project, args[0]);
        var service = CallGetService(owner, args[1]);
        Log("RESULT: getservice '" + args[0] + "' <" + args[1] + "> -> " + Describe(service));
    }

    private static void KeepServiceOp(Project project, string[] args)
    {
        var owner = Resolve(project, args[1]);
        var service = CallGetService(owner, args[2]);
        Kept[args[0]] = service;
        Log("RESULT: keepservice '" + args[0] + "' from '" + args[1] + "' <" + args[2] + "> -> " + Describe(service));
    }

    private static object ConvertToValueType(string raw, object current)
    {
        if (current == null) return raw;
        var type = current.GetType();
        if (type == typeof(string)) return raw;
        if (type == typeof(bool)) return bool.Parse(raw);
        if (type == typeof(int)) return int.Parse(raw, CultureInfo.InvariantCulture);
        if (type == typeof(uint)) return uint.Parse(raw, CultureInfo.InvariantCulture);
        if (type == typeof(long)) return long.Parse(raw, CultureInfo.InvariantCulture);
        if (type == typeof(double)) return double.Parse(raw, CultureInfo.InvariantCulture);
        if (type.IsEnum) return Enum.Parse(type, raw, true);
        return Convert.ChangeType(raw, type, CultureInfo.InvariantCulture);
    }

    private static TechnologicalParameter FindParameter(TechnologicalInstanceDB to, string parameterName)
    {
        var parameters = ParametersOf(to);
        if (parameters == null) throw new InvalidOperationException("Technology object has no parameters: " + to.Name);
        TechnologicalParameter parameter = null;
        try { parameter = parameters.Find(parameterName); } catch (Exception error) { Log("  PARAM-FIND-ERROR " + error.Message); }
        if (parameter == null)
            throw new InvalidOperationException("Parameter '" + parameterName + "' not found on technology object '" + to.Name + "'");
        return parameter;
    }

    private static void SetParam(Project project, string[] args)
    {
        var plc = RequirePlcSoftware(project, args[0]);
        var to = FindTo(plc, args[1]);
        var parameter = FindParameter(to, args[2]);
        var rawValue = args[3];
        object before = parameter.Value;
        parameter.Value = ConvertToValueType(rawValue, before);
        object after = parameter.Value;
        var ok = string.Equals(Convert.ToString(before, CultureInfo.InvariantCulture),
                               Convert.ToString(after, CultureInfo.InvariantCulture), StringComparison.Ordinal)
                 && !string.Equals(Convert.ToString(after, CultureInfo.InvariantCulture), rawValue, StringComparison.OrdinalIgnoreCase);
        Log("RESULT: setparam '" + to.Name + "'." + args[2] + " before=" + FormatValue(before)
            + " after=" + FormatValue(after) + " requested=" + rawValue
            + (ok ? "  [UNCHANGED-BY-TIA]" : "  [written]"));
    }

    private static void GetParam(Project project, string[] args)
    {
        var plc = RequirePlcSoftware(project, args[0]);
        var to = FindTo(plc, args[1]);
        var parameter = FindParameter(to, args[2]);
        Log("RESULT: param '" + to.Name + "'." + args[2] + " = " + FormatValue(parameter.Value)
            + "  (" + (parameter.Value == null ? "null" : parameter.Value.GetType().Name) + ")");
    }

    private static void FilterParams(Project project, string[] args)
    {
        var plc = RequirePlcSoftware(project, args[0]);
        var to = FindTo(plc, args[1]);
        var pattern = new Regex(args[2]);
        var parameters = ParametersOf(to);
        Log("RESULT: params '" + to.Name + "' filter='" + args[2] + "' count=" + parameters.Count);
        var index = 0;
        foreach (TechnologicalParameter parameter in parameters)
        {
            if (!pattern.IsMatch(parameter.Name)) { index++; continue; }
            object value = null;
            try { value = parameter.Value; } catch (Exception error) { value = "<error:" + error.Message + ">"; }
            Log("  P[" + index + "] '" + parameter.Name + "' = " + FormatValue(value)
                + "  (" + (value == null ? "null" : value.GetType().Name) + ")");
            index++;
        }
    }

    private static void AttrNames(Project project, string[] args)
    {
        var target = Resolve(project, args[0]);
        var names = SafeAttributeInfos(target);
        Log("RESULT: attrnames '" + args[0] + "' count=" + names.Count);
        foreach (var name in names)
            Log("  A " + name + " = " + FormatValue(GetAttributeSafe(target, name)));
    }

    private static void ListOp(Project project, string[] args)
    {
        var target = Resolve(project, args[0]);
        var enumerable = target as IEnumerable;
        if (enumerable == null || target is IEngineeringObject)
        {
            Log("RESULT: list '" + args[0] + "' -> " + Describe(target));
            return;
        }
        var index = 0;
        foreach (var item in enumerable)
        {
            Log("  [" + index + "] " + Describe(item));
            index++;
        }
        Log("RESULT: list '" + args[0] + "' count=" + index);
    }

    private static void DeleteOp(Project project, string[] args)
    {
        var target = Resolve(project, args[0]);
        var method = target.GetType().GetMethods(BindingFlags.Public | BindingFlags.Instance)
            .FirstOrDefault(m => m.Name == "Delete" && m.GetParameters().Length == 0);
        if (method == null) throw new InvalidOperationException("Object has no Delete(): " + target.GetType().FullName);
        method.Invoke(target, null);
        Log("RESULT: deleted '" + args[0] + "'");
    }

    private static string[] Args(List<string> op, int count)
    {
        if (op.Count - 1 < count)
            throw new ArgumentException("Operation '" + op[0] + "' needs " + count + " argument(s), got " + (op.Count - 1));
        return op.Skip(1).ToArray();
    }

    // ---------------- device / software lookup ----------------

    private static Device RequireDevice(Project project, string name)
    {
        foreach (Device device in project.Devices)
            if (string.Equals(device.Name, name, StringComparison.OrdinalIgnoreCase)) return device;
        throw new InvalidOperationException("Device not found: " + name + " (available: "
            + string.Join(", ", project.Devices.Select(d => d.Name).ToArray()) + ")");
    }

    private static List<DeviceItem> WalkItems(Device device)
    {
        var result = new List<DeviceItem>();
        WalkItemsInto(device.DeviceItems, result);
        return result;
    }

    private static void WalkItemsInto(DeviceItemComposition items, List<DeviceItem> result)
    {
        foreach (DeviceItem item in items)
        {
            result.Add(item);
            WalkItemsInto(item.DeviceItems, result);
        }
    }

    private static PlcSoftware RequirePlcSoftware(Project project, string deviceName)
    {
        var device = RequireDevice(project, deviceName);
        foreach (var item in WalkItems(device))
        {
            SoftwareContainer container = null;
            try { container = item.GetService<SoftwareContainer>(); } catch { }
            if (container == null) continue;
            var software = container.Software as PlcSoftware;
            if (software != null) return software;
        }
        throw new InvalidOperationException("No PlcSoftware under device " + deviceName);
    }

    // ---------------- basic dumps ----------------

    private static void ListDevices(Project project)
    {
        Log("RESULT: devices=" + project.Devices.Count + " subnets=" + project.Subnets.Count);
        foreach (Device device in project.Devices)
            Log("  DEVICE '" + device.Name + "' type='" + device.TypeIdentifier + "' items=" + device.DeviceItems.Count);
    }

    private static void Items(Project project, string[] args)
    {
        var device = RequireDevice(project, args[0]);
        Log("RESULT: items device='" + device.Name + "' type='" + device.TypeIdentifier + "'");
        DumpItems(device.DeviceItems, 1);
    }

    private static void DumpItems(DeviceItemComposition items, int depth)
    {
        foreach (DeviceItem item in items)
        {
            Log(new string(' ', depth * 2) + "ITEM '" + item.Name + "' pos=" + item.PositionNumber
                + " plugged=" + item.IsPlugged + " type='" + item.TypeIdentifier + "'"
                + " OrderNumber=" + FormatValue(GetAttributeSafe(item, "OrderNumber"))
                + " FirmwareVersion=" + FormatValue(GetAttributeSafe(item, "FirmwareVersion"))
                + " TypeName=" + FormatValue(GetAttributeSafe(item, "TypeName")));
            DumpItems(item.DeviceItems, depth + 1);
        }
    }

    private static void HwDump(Project project, string[] args)
    {
        var device = RequireDevice(project, args[0]);
        Log("RESULT: hwdump device='" + device.Name + "'");
        HwDumpItems(device.DeviceItems, 1);
    }

    private static void HwDumpItems(DeviceItemComposition items, int depth)
    {
        foreach (DeviceItem item in items)
        {
            var pad = new string(' ', depth * 2);
            Log(pad + "ITEM '" + item.Name + "' pos=" + item.PositionNumber + " type='" + item.TypeIdentifier + "'");
            foreach (var attrName in SafeAttributeInfos(item))
                Log(pad + "   A " + attrName + " = " + FormatValue(GetAttributeSafe(item, attrName)));
            HwDumpItems(item.DeviceItems, depth + 1);
        }
    }

    private static void Plcs(Project project)
    {
        Log("RESULT: plcs");
        foreach (Device device in project.Devices)
        {
            foreach (var item in WalkItems(device))
            {
                SoftwareContainer container = null;
                try { container = item.GetService<SoftwareContainer>(); } catch { }
                if (container == null) continue;
                var plc = container.Software as PlcSoftware;
                Log("  PLC device='" + device.Name + "' item='" + item.Name + "' softwareClass="
                    + (container.Software == null ? "<null>" : container.Software.GetType().FullName)
                    + (plc == null ? "" : " name='" + plc.Name + "' toGroup='" + plc.TechnologicalObjectGroup.Name
                        + "' toCount=" + plc.TechnologicalObjectGroup.TechnologicalObjects.Count + "'"));
            }
        }
    }

    private static void Blocks(Project project, string[] args)
    {
        var plc = RequirePlcSoftware(project, args[0]);
        Log("RESULT: blocks device='" + args[0] + "' software='" + plc.Name + "'");
        DumpBlockGroup(plc.BlockGroup, 1);
    }

    private static void DumpBlockGroup(PlcBlockGroup group, int depth)
    {
        foreach (PlcBlock block in group.Blocks)
        {
            var ob = block as OB;
            Log(new string(' ', depth * 2) + "BLOCK '" + block.Name + "' number=" + block.Number
                + " lang=" + block.ProgrammingLanguage + " type=" + block.GetType().Name
                + (ob == null ? "" : " obType=" + FormatValue(GetAttributeSafe(ob, "SecondaryType")))
                + " modified=" + FormatValue(GetAttributeSafe(block, "IsConsistent")));
        }
        foreach (PlcBlockGroup child in group.Groups) DumpBlockGroup(child, depth + 1);
    }

    // ---------------- technology objects ----------------

    private static void Tos(Project project, string[] args)
    {
        var plc = RequirePlcSoftware(project, args[0]);
        var objects = plc.TechnologicalObjectGroup.TechnologicalObjects;
        Log("RESULT: tos device='" + args[0] + "' count=" + objects.Count);
        var index = 0;
        foreach (TechnologicalInstanceDB to in objects)
        {
            Log("  TO[" + index + "] name='" + to.Name + "' sysLibElement='" + to.OfSystemLibElement
                + "' sysLibVersion='" + to.OfSystemLibVersion + "' params=" + ParametersOf(to).Count);
            index++;
        }
    }

    private static TechnologicalParameterComposition ParametersOf(TechnologicalInstanceDB to)
    {
        try { return to.Parameters; }
        catch (Exception error) { Log("  PARAMS-ERROR " + error.Message); return null; }
    }

    private static void ToParams(Project project, string[] args)
    {
        var plc = RequirePlcSoftware(project, args[0]);
        var to = FindTo(plc, args[1]);
        Log("RESULT: toparams name='" + to.Name + "' sysLibElement='" + to.OfSystemLibElement
            + "' sysLibVersion='" + to.OfSystemLibVersion + "'");
        var parameters = ParametersOf(to);
        if (parameters == null) return;
        Log("  PARAM-COUNT " + parameters.Count);
        var index = 0;
        foreach (TechnologicalParameter parameter in parameters)
        {
            object value = null;
            try { value = parameter.Value; } catch (Exception error) { value = "<error:" + error.Message + ">"; }
            var pad = new string(' ', 2);
            Log("  " + pad + "P[" + index + "] '" + parameter.Name + "' = " + FormatValue(value)
                + "  (" + (value == null ? "null" : value.GetType().FullName) + ")");
            index++;
        }
    }

    private static TechnologicalInstanceDB FindTo(PlcSoftware plc, string name)
    {
        var objects = plc.TechnologicalObjectGroup.TechnologicalObjects;
        TechnologicalInstanceDB found = null;
        try { found = objects.Find(name); } catch (Exception error) { Log("  FIND-ERROR " + error.Message); }
        if (found == null)
            throw new InvalidOperationException("Technology object not found: " + name + " (available: "
                + string.Join(", ", objects.Select(o => o.Name).ToArray()) + ")");
        return found;
    }

    private static void ToCreate(Project project, string[] args)
    {
        var plc = RequirePlcSoftware(project, args[0]);
        var objects = plc.TechnologicalObjectGroup.TechnologicalObjects;
        var version = Version.Parse(args[3]);
        Log("  before count=" + objects.Count);
        var created = objects.Create(args[1], args[2], version);
        Log("RESULT: tocreate name='" + created.Name + "' sysLibElement='" + created.OfSystemLibElement
            + "' sysLibVersion='" + created.OfSystemLibVersion + "' params=" + ParametersOf(created).Count);
        foreach (var attrName in SafeAttributeInfos(created))
            Log("   A " + attrName + " = " + FormatValue(GetAttributeSafe(created, attrName)));
        Log("  after count=" + objects.Count);
    }

    private static void ToExport(Project project, string[] args)
    {
        var plc = RequirePlcSoftware(project, args[0]);
        var to = FindTo(plc, args[1]);
        var file = new FileInfo(Path.GetFullPath(args[2]));
        if (file.Directory != null && !file.Directory.Exists) file.Directory.Create();
        if (file.Exists) file.Delete();
        try
        {
            to.Export(file, ExportOptions.WithDefaults);
            Log("RESULT: toexport(WithDefaults) name='" + to.Name + "' file='" + file.FullName + "' bytes=" + file.Length);
        }
        catch (Exception error)
        {
            Log("  Export WithDefaults failed: " + error.Message + " -> retry None");
            if (file.Exists) file.Delete();
            to.Export(file, ExportOptions.None);
            Log("RESULT: toexport(None) name='" + to.Name + "' file='" + file.FullName + "' bytes=" + file.Length);
        }
    }

    private static void ToImport(Project project, string[] args)
    {
        var plc = RequirePlcSoftware(project, args[0]);
        var objects = plc.TechnologicalObjectGroup.TechnologicalObjects;
        var file = new FileInfo(Path.GetFullPath(args[1]));
        if (!file.Exists) throw new FileNotFoundException("TO xml not found", file.FullName);
        Log("  before count=" + objects.Count);
        var imported = objects.Import(file, ImportOptions.Override);
        Log("RESULT: toimport file='" + file.FullName + "' imported=" + imported.Count);
        foreach (var to in imported)
            Log("  IMPORTED name='" + to.Name + "' sysLibElement='" + to.OfSystemLibElement
                + "' sysLibVersion='" + to.OfSystemLibVersion + "' params=" + ParametersOf(to).Count);
        Log("  after count=" + objects.Count);
    }

    // ---------------- compile ----------------

    private static void CompileDevice(Project project, string[] args)
    {
        var device = RequireDevice(project, args[0]);
        var compiler = device.GetService<ICompilable>();
        if (compiler == null) throw new InvalidOperationException("Device has no ICompilable service: " + device.Name);
        var result = compiler.Compile();
        Log("RESULT: compilehw device='" + device.Name + "' State=" + result.State + " Errors=" + result.ErrorCount
            + " Warnings=" + result.WarningCount);
        PrintMessages(result.Messages, 1);
    }

    private static void CompileSoftware(Project project, string[] args)
    {
        var plc = RequirePlcSoftware(project, args[0]);
        var compiler = plc.GetService<ICompilable>();
        if (compiler == null) throw new InvalidOperationException("PlcSoftware has no ICompilable service");
        var result = compiler.Compile();
        Log("RESULT: compilesw device='" + args[0] + "' State=" + result.State + " Errors=" + result.ErrorCount
            + " Warnings=" + result.WarningCount);
        PrintMessages(result.Messages, 1);
    }

    private static void PrintMessages(CompilerResultMessageComposition messages, int depth)
    {
        if (messages == null) return;
        foreach (CompilerResultMessage message in messages)
        {
            Log(new string(' ', depth * 2) + "MSG " + message.State + " | " + message.Path + " | " + message.Description);
            PrintMessages(message.Messages, depth + 1);
        }
    }

    // ---------------- attributes ----------------

    private static HardwareObject ResolveHardwarePath(Project project, string path)
    {
        var segments = path.Split(new[] { '/' }, StringSplitOptions.RemoveEmptyEntries);
        if (segments.Length == 0) throw new ArgumentException("Empty path");
        var device = RequireDevice(project, segments[0]);
        HardwareObject current = device;
        for (var i = 1; i < segments.Length; i++)
        {
            DeviceItem next = null;
            foreach (DeviceItem child in current.DeviceItems)
                if (string.Equals(child.Name, segments[i], StringComparison.OrdinalIgnoreCase)) { next = child; break; }
            if (next == null)
                throw new InvalidOperationException("Item '" + segments[i] + "' not found under '" + current.Name
                    + "' (available: " + string.Join(", ", Children(current).Select(c => c.Name).ToArray()) + ")");
            current = next;
        }
        return current;
    }

    private static IEnumerable<DeviceItem> Children(HardwareObject owner)
    {
        var list = new List<DeviceItem>();
        try { foreach (DeviceItem item in owner.DeviceItems) list.Add(item); } catch { }
        return list;
    }

    private static void Attrs(Project project, string[] args)
    {
        var target = ResolveHardwarePath(project, args[0]);
        Log("RESULT: attrs target='" + target.Name + "' class=" + target.GetType().FullName);
        foreach (var attrName in SafeAttributeInfos(target))
            Log("  A " + attrName + " = " + FormatValue(GetAttributeSafe(target, attrName))
                + "  (" + TypeOfAttribute(target, attrName) + ")");
    }

    private static string TypeOfAttribute(object owner, string name)
    {
        object value = GetAttributeSafe(owner, name);
        return value == null ? "null" : value.GetType().Name;
    }

    private static void AttrGet(Project project, string[] args)
    {
        var target = ResolveHardwarePath(project, args[0]);
        Log("RESULT: attrget target='" + target.Name + "' " + args[1] + " = "
            + FormatValue(GetAttributeSafe(target, args[1])));
    }

    private static void AttrSet(Project project, string[] args)
    {
        var target = ResolveHardwarePath(project, args[0]);
        var attributeName = args[1];
        var rawValue = args[2];
        object before = GetAttributeSafe(target, attributeName);
        SetAttributeSmart(target, attributeName, rawValue);
        object after = GetAttributeSafe(target, attributeName);
        Log("RESULT: attrset target='" + target.Name + "' attr=" + attributeName
            + " before=" + FormatValue(before) + " after=" + FormatValue(after));
    }

    private static void ProbeIso(Project project, string[] args)
    {
        var device = RequireDevice(project, args[0]);
        Log("RESULT: probeiso device='" + device.Name + "'");
        var candidates = new[]
        {
            "IsochronousMode", "Isochronous", "IsochronousModeType", "SyncRole", "SyncDomain", "SendClock",
            "Ti", "To", "TiValue", "ToValue", "IsochronousTi", "IsochronousTo", "IsochronousTiToCalculationMode",
            "IsIsochronous", "ObIsochronousMode", "SyncObject", "SyncObjectName", "ApplicationCycle",
            "IsochronousModeEnabled", "DpIsochronousMode", "CycleTime", "ReductionRatio", "GearFactor"
        };
        foreach (var item in WalkItems(device))
        {
            var names = SafeAttributeInfos(item);
            var hits = names.Where(n => candidates.Any(c => n.IndexOf(c, StringComparison.OrdinalIgnoreCase) >= 0)).ToArray();
            if (hits.Length == 0) continue;
            Log("  ITEM '" + item.Name + "' pos=" + item.PositionNumber + " type='" + item.TypeIdentifier + "'");
            foreach (var hit in hits)
                Log("    A " + hit + " = " + FormatValue(GetAttributeSafe(item, hit)));
        }
    }

    // ---------------- generic reflection navigation ----------------

    private static void KeepOp(Project project, string[] args)
    {
        var value = Resolve(project, args[1]);
        Kept[args[0]] = value;
        Log("RESULT: keep '" + args[0] + "' -> " + Describe(value));
    }

    private static void GetOp(Project project, string[] args)
    {
        var value = Resolve(project, args[0]);
        Log("RESULT: get '" + args[0] + "' -> " + Describe(value));
    }

    private static void SetOp(Project project, string[] args)
    {
        var expr = args[0];
        var lastSlash = expr.LastIndexOf('/');
        if (lastSlash <= 0) throw new ArgumentException("set needs <object>/<property> form: " + expr);
        var owner = Resolve(project, expr.Substring(0, lastSlash));
        var propertyName = expr.Substring(lastSlash + 1);
        var property = owner.GetType().GetProperties(BindingFlags.Public | BindingFlags.Instance)
            .FirstOrDefault(p => string.Equals(p.Name, propertyName, StringComparison.OrdinalIgnoreCase));
        if (property == null) throw new InvalidOperationException("Property '" + propertyName + "' not found on " + owner.GetType().FullName);
        if (!property.CanWrite) throw new InvalidOperationException("Property '" + propertyName + "' is read-only");
        var value = ConvertArg(args[1], property.PropertyType, project);
        property.SetValue(owner, value, null);
        Log("RESULT: set '" + expr + "' = " + Describe(property.GetValue(owner, null)));
    }

    private static void InvokeOp(Project project, string[] args)
    {
        var owner = Resolve(project, args[0]);
        var methodName = args[1];
        var rawArgs = args.Skip(2).ToArray();
        var methods = owner.GetType().GetMethods(BindingFlags.Public | BindingFlags.Instance)
            .Where(m => string.Equals(m.Name, methodName, StringComparison.OrdinalIgnoreCase)
                        && m.GetParameters().Length == rawArgs.Length).ToArray();
        if (methods.Length == 0)
            throw new InvalidOperationException("Method '" + methodName + "' with " + rawArgs.Length
                + " arg(s) not found on " + owner.GetType().FullName);
        Exception lastError = null;
        foreach (var method in methods)
        {
            try
            {
                var parameters = method.GetParameters();
                var converted = new object[rawArgs.Length];
                for (var i = 0; i < rawArgs.Length; i++) converted[i] = ConvertArg(rawArgs[i], parameters[i].ParameterType, project);
                var result = method.Invoke(owner, converted);
                Log("RESULT: invoke '" + args[0] + "." + methodName + "(" + string.Join(", ", rawArgs) + ")' -> " + Describe(result));
                return;
            }
            catch (Exception error)
            {
                lastError = error.InnerException ?? error;
            }
        }
        throw new InvalidOperationException("invoke '" + methodName + "' failed: "
            + (lastError == null ? "unknown" : lastError.GetType().Name + ": " + lastError.Message));
    }

    private static void Dump(Project project, string[] args)
    {
        var target = Resolve(project, args[0]);
        Log("RESULT: dump '" + args[0] + "' class=" + target.GetType().FullName);
        foreach (var property in target.GetType().GetProperties(BindingFlags.Public | BindingFlags.Instance))
        {
            object value;
            try { value = property.GetValue(target, null); }
            catch (Exception error) { value = "<error:" + (error.InnerException ?? error).Message + ">"; }
            Log("  P " + property.PropertyType.Name + " " + property.Name + (property.CanWrite ? " {set}" : "") + " = " + Describe(value));
        }
        foreach (var method in target.GetType().GetMethods(BindingFlags.Public | BindingFlags.Instance).Where(m => !m.IsSpecialName))
            Log("  M " + method.ReturnType.Name + " " + method.Name + "("
                + string.Join(", ", method.GetParameters().Select(p => p.ParameterType.Name + " " + p.Name).ToArray()) + ")");
    }

    private static void TypeOp(string[] args)
    {
        var asm = Assembly.LoadFrom(Path.Combine(Api, "Siemens.Engineering.dll"));
        Type[] types;
        try { types = asm.GetTypes(); }
        catch (ReflectionTypeLoadException ex) { types = ex.Types.Where(t => t != null).ToArray(); }
        var pattern = new Regex(args[0]);
        foreach (var type in types.Where(t => (t.IsPublic || t.IsNestedPublic) && pattern.IsMatch(t.FullName)).OrderBy(t => t.FullName))
        {
            Log("\n== " + type.FullName + (type.BaseType != null ? " : " + type.BaseType.FullName : "")
                + (type.IsInterface ? " [interface]" : "") + (type.IsEnum ? " [enum]" : ""));
            if (type.IsEnum) { Log("   values: " + string.Join(", ", Enum.GetNames(type))); continue; }
            foreach (var property in type.GetProperties(BindingFlags.Public | BindingFlags.Instance | BindingFlags.Static | BindingFlags.DeclaredOnly))
                Log("   P " + property.PropertyType.Name + " " + property.Name + (property.CanWrite ? " {set}" : ""));
            foreach (var method in type.GetMethods(BindingFlags.Public | BindingFlags.Instance | BindingFlags.Static | BindingFlags.DeclaredOnly).Where(m => !m.IsSpecialName))
                Log("   M " + method.ReturnType.Name + " " + method.Name + "("
                    + string.Join(", ", method.GetParameters().Select(p => p.ParameterType.Name + " " + p.Name).ToArray()) + ")");
        }
    }

    private static object Resolve(Project project, string expr)
    {
        var segments = expr.Split(new[] { '/' }, StringSplitOptions.None);
        var head = segments[0];
        object current;
        if (head.StartsWith("keep:", StringComparison.OrdinalIgnoreCase))
        {
            var key = head.Substring(5);
            if (!Kept.ContainsKey(key)) throw new InvalidOperationException("Unknown kept object: " + key);
            current = Kept[key];
        }
        else if (head.Equals("project", StringComparison.OrdinalIgnoreCase))
        {
            current = project;
        }
        else
        {
            var colon = head.IndexOf(':');
            if (colon < 0) throw new ArgumentException("Unknown expression head: " + head);
            var kind = head.Substring(0, colon).ToLowerInvariant();
            var argument = head.Substring(colon + 1);
            switch (kind)
            {
                case "dev": current = RequireDevice(project, argument); break;
                case "soft": current = RequirePlcSoftware(project, argument); break;
                case "tos": current = RequirePlcSoftware(project, argument).TechnologicalObjectGroup.TechnologicalObjects; break;
                case "togroup": current = RequirePlcSoftware(project, argument).TechnologicalObjectGroup; break;
                case "to":
                {
                    var plc = RequirePlcSoftware(project, argument.Split(':')[0]);
                    var toName = argument.Contains(":") ? argument.Substring(argument.IndexOf(':') + 1) : argument;
                    current = FindTo(plc, toName);
                    break;
                }
                case "item":
                {
                    var parts = argument.Split(':');
                    var device = RequireDevice(project, parts[0]);
                    HardwareObject currentItem = device;
                    for (var i = 1; i < parts.Length; i++)
                    {
                        DeviceItem next = null;
                        foreach (DeviceItem child in currentItem.DeviceItems)
                            if (string.Equals(child.Name, parts[i], StringComparison.OrdinalIgnoreCase)) { next = child; break; }
                        if (next == null) throw new InvalidOperationException("Item not found: " + parts[i]);
                        currentItem = next;
                    }
                    current = currentItem;
                    break;
                }
                case "plc": current = RequireDevice(project, argument); break;
                default: throw new ArgumentException("Unknown expression kind: " + kind);
            }
        }
        for (var i = 1; i < segments.Length; i++)
            current = Step(current, segments[i], project);
        return current;
    }

    private static object Step(object owner, string segment, Project project)
    {
        if (owner == null) throw new InvalidOperationException("Cannot navigate null with '" + segment + "'");
        var match = Regex.Match(segment, @"^([A-Za-z_][A-Za-z0-9_]*)\[(\d+|\""[^\""]*\"")\]$");
        if (match.Success)
        {
            var collection = Step(owner, match.Groups[1].Value, project);
            var indexRaw = match.Groups[2].Value;
            if (indexRaw.StartsWith("\"")) return IndexOf(collection, indexRaw.Trim('"'));
            return IndexOf(collection, int.Parse(indexRaw, CultureInfo.InvariantCulture));
        }
        var callMatch = Regex.Match(segment, @"^([A-Za-z_][A-Za-z0-9_]*)\((.*)\)$");
        if (callMatch.Success)
        {
            var methodName = callMatch.Groups[1].Value;
            var rawArgs = callMatch.Groups[2].Value.Length == 0
                ? new string[0]
                : SplitArguments(callMatch.Groups[2].Value);
            return InvokeOn(owner, methodName, rawArgs, project);
        }
        var property = owner.GetType().GetProperties(BindingFlags.Public | BindingFlags.Instance)
            .FirstOrDefault(p => string.Equals(p.Name, segment, StringComparison.OrdinalIgnoreCase));
        if (property != null) return property.GetValue(owner, null);
        return InvokeOn(owner, segment, new string[0], project);
    }

    private static string[] SplitArguments(string text)
    {
        var result = new List<string>();
        var buffer = new StringBuilder();
        var inQuotes = false;
        foreach (var ch in text)
        {
            if (ch == '"') { inQuotes = !inQuotes; buffer.Append(ch); continue; }
            if (ch == ',' && !inQuotes) { result.Add(buffer.ToString().Trim()); buffer.Clear(); continue; }
            buffer.Append(ch);
        }
        if (buffer.Length > 0) result.Add(buffer.ToString().Trim());
        return result.Select(a => a.StartsWith("\"") ? a : a).ToArray();
    }

    private static object InvokeOn(object owner, string methodName, string[] rawArgs, Project project)
    {
        var methods = owner.GetType().GetMethods(BindingFlags.Public | BindingFlags.Instance)
            .Where(m => string.Equals(m.Name, methodName, StringComparison.OrdinalIgnoreCase)
                        && m.GetParameters().Length == rawArgs.Length).ToArray();
        if (methods.Length == 0)
            throw new InvalidOperationException("No method '" + methodName + "' with " + rawArgs.Length + " arg(s) on " + owner.GetType().FullName);
        Exception lastError = null;
        foreach (var method in methods)
        {
            try
            {
                var parameters = method.GetParameters();
                var converted = new object[rawArgs.Length];
                for (var i = 0; i < rawArgs.Length; i++) converted[i] = ConvertArg(rawArgs[i], parameters[i].ParameterType, project);
                return method.Invoke(owner, converted);
            }
            catch (Exception error) { lastError = error.InnerException ?? error; }
        }
        throw new InvalidOperationException("Method '" + methodName + "' failed: "
            + (lastError == null ? "unknown" : lastError.GetType().Name + ": " + lastError.Message));
    }

    private static object IndexOf(object collection, int index)
    {
        var enumerable = collection as IEnumerable;
        if (enumerable == null) throw new InvalidOperationException("Not enumerable: " + Describe(collection));
        var list = enumerable.Cast<object>().ToList();
        if (index < 0 || index >= list.Count) throw new InvalidOperationException("Index out of range: " + index + " of " + list.Count);
        return list[index];
    }

    private static object IndexOf(object collection, string key)
    {
        var find = collection.GetType().GetMethods(BindingFlags.Public | BindingFlags.Instance)
            .FirstOrDefault(m => m.Name == "Find" && m.GetParameters().Length == 1
                                 && m.GetParameters()[0].ParameterType == typeof(string));
        if (find != null) return find.Invoke(collection, new object[] { key });
        throw new InvalidOperationException("No Find(string) on " + collection.GetType().FullName);
    }

    private static object ConvertArg(string raw, Type targetType, Project project)
    {
        if (raw.StartsWith("@", StringComparison.Ordinal)) return Resolve(project, raw.Substring(1));
        if (targetType == typeof(string)) return raw;
        if (targetType == typeof(FileInfo)) return new FileInfo(Path.GetFullPath(raw));
        if (targetType == typeof(Version)) return Version.Parse(raw);
        if (targetType == typeof(int)) return int.Parse(raw, CultureInfo.InvariantCulture);
        if (targetType == typeof(long)) return long.Parse(raw, CultureInfo.InvariantCulture);
        if (targetType == typeof(double)) return double.Parse(raw, CultureInfo.InvariantCulture);
        if (targetType == typeof(bool)) return bool.Parse(raw);
        if (targetType.IsEnum) return Enum.Parse(targetType, raw, true);
        if (targetType == typeof(object)) return raw;
        // best effort for interface parameters: tried as expression
        try { return Resolve(project, raw); } catch { }
        return Convert.ChangeType(raw, targetType, CultureInfo.InvariantCulture);
    }

    private static string Describe(object value)
    {
        if (value == null) return "<null>";
        var text = value as string;
        if (text != null) return "[" + text + "]";
        var enumerable = value as IEnumerable;
        if (enumerable != null && !(value is IEngineeringObject))
        {
            var items = new List<string>();
            foreach (var item in enumerable) items.Add(item == null ? "<null>" : item.ToString());
            return "[" + items.Count + " items] " + string.Join(" ; ", items.Take(60).ToArray());
        }
        if (value is IEngineeringObject) return "'" + value + "' (" + value.GetType().FullName + ")";
        return "[" + Convert.ToString(value, CultureInfo.InvariantCulture) + "] (" + value.GetType().Name + ")";
    }

    // ---------------- attribute reflection helpers ----------------

    private static List<string> SafeAttributeInfos(object owner)
    {
        var result = new List<string>();
        if (owner == null) return result;
        var method = owner.GetType().GetMethods(BindingFlags.Public | BindingFlags.Instance)
            .FirstOrDefault(m => m.Name == "GetAttributeInfos" && m.GetParameters().Length == 0);
        if (method == null) return result;
        object infos;
        try { infos = method.Invoke(owner, null); } catch { return result; }
        if (infos == null) return result;
        var enumerable = infos as IEnumerable;
        if (enumerable == null) return result;
        foreach (var info in enumerable)
        {
            if (info == null) continue;
            var nameProperty = info.GetType().GetProperty("Name");
            if (nameProperty == null) continue;
            var name = Convert.ToString(nameProperty.GetValue(info, null), CultureInfo.InvariantCulture);
            if (!string.IsNullOrEmpty(name)) result.Add(name);
        }
        return result;
    }

    private static object GetAttributeSafe(object owner, string name)
    {
        try
        {
            var method = owner.GetType().GetMethods(BindingFlags.Public | BindingFlags.Instance)
                .FirstOrDefault(m => m.Name == "GetAttribute" && m.GetParameters().Length == 1);
            if (method == null) return "<no-getter>";
            return method.Invoke(owner, new object[] { name });
        }
        catch (Exception error)
        {
            return "<error:" + (error.InnerException ?? error).Message + ">";
        }
    }

    private static void SetAttributeSmart(object owner, string name, string rawValue)
    {
        var methods = owner.GetType().GetMethods(BindingFlags.Public | BindingFlags.Instance)
            .Where(m => m.Name == "SetAttribute" && m.GetParameters().Length == 2).ToArray();
        if (methods.Length == 0) throw new InvalidOperationException("Object has no SetAttribute: " + owner.GetType().Name);
        var setter = methods[0];
        var current = GetAttributeSafe(owner, name);
        var candidates = new List<object> { rawValue };
        bool boolValue;
        if (bool.TryParse(rawValue, out boolValue)) candidates.Add(boolValue);
        int intValue;
        if (int.TryParse(rawValue, NumberStyles.Integer, CultureInfo.InvariantCulture, out intValue)) candidates.Add(intValue);
        long longValue;
        if (long.TryParse(rawValue, NumberStyles.Integer, CultureInfo.InvariantCulture, out longValue)) candidates.Add(longValue);
        if (current != null && current.GetType().IsEnum)
        {
            try { candidates.Insert(0, Enum.Parse(current.GetType(), rawValue, true)); } catch { }
        }
        Exception lastError = null;
        foreach (var candidate in candidates)
        {
            try
            {
                setter.Invoke(owner, new[] { (object)name, candidate });
                return;
            }
            catch (Exception error) { lastError = error.InnerException ?? error; }
        }
        throw new InvalidOperationException("SetAttribute('" + name + "', '" + rawValue + "') refused: "
            + (lastError == null ? "unknown" : lastError.GetType().Name + ": " + lastError.Message));
    }

    private static void Inspect(Project project)
    {
        Log("RESULT: project='" + project.Name + "' path='" + project.Path.FullName + "' devices=" + project.Devices.Count
            + " subnets=" + project.Subnets.Count + " IsModified=" + project.IsModified);
        foreach (Device device in project.Devices)
        {
            Log("DEVICE '" + device.Name + "' type='" + device.TypeIdentifier + "'");
            DumpItems(device.DeviceItems, 1);
        }
        foreach (Subnet subnet in project.Subnets)
        {
            Log("SUBNET '" + subnet.Name + "' type='" + subnet.TypeIdentifier + "' nodes=" + subnet.Nodes.Count);
            foreach (IoSystem ioSystem in subnet.IoSystems)
            {
                Log("  IOSYSTEM '" + ioSystem.Name + "' number=" + ioSystem.Number
                    + " connectedDevices=" + ioSystem.ConnectedIoDevices.Count);
                foreach (IoConnector connector in ioSystem.ConnectedIoDevices)
                {
                    var iface = connector.Parent as FeatureNetworkInterface;
                    Log("    IOSYSTEM-DEVICE " + (iface != null && iface.OwnedBy != null ? iface.OwnedBy.Name : "?"));
                }
            }
        }
    }

    private static string FormatValue(object value)
    {
        if (value == null) return "<null>";
        var text = Convert.ToString(value, CultureInfo.InvariantCulture);
        return "[" + text + "]";
    }
}
