// Unified Openness-side helper for an independent V16 test project
// (provision / hardware / close / close-discard / watch-create / watch-import / force-import / tables-export).
//
// Official runtime path:
//   D:\PLC\skills\tia-portal-v16\runtime\PortalOffline.exe
// Build via plc_workbench.py (or csc.exe in the same Windows session):
//   python -B D:\PLC\skills\tia-portal-v16\scripts\plc_workbench.py build-helper --evidence D:\PLC\docs\<run>\build-helper
//
// Usage (project must be under D:\PLC\test_projects and not start with AEW_V16_Acceptance_;
// the PID must be an existing TIA Portal V16 process):
//   PortalOffline.exe --capabilities
//   PortalOffline.exe provision     <project.ap16> <portalPid> <deviceName> "<orderNumber>"
//   PortalOffline.exe hardware      <project.ap16> <portalPid> <deviceName>
//   PortalOffline.exe close         <project.ap16> <portalPid>
//   PortalOffline.exe close-discard <project.ap16> <portalPid>
//   PortalOffline.exe watch-create  <project.ap16> <portalPid> <deviceName> <tableName>
//   PortalOffline.exe watch-import  <project.ap16> <portalPid> <deviceName> <xmlPath>
//   PortalOffline.exe force-import  <project.ap16> <portalPid> <deviceName> <xmlPath>
//   PortalOffline.exe tables-export <project.ap16> <portalPid> <deviceName> <outDir>
using System;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Runtime.CompilerServices;
using Siemens.Engineering;
using Siemens.Engineering.Compiler;
using Siemens.Engineering.HW;
using Siemens.Engineering.HW.Features;
using Siemens.Engineering.HW.Utilities;
using Siemens.Engineering.SW;
using Siemens.Engineering.SW.WatchAndForceTables;

internal static class PortalOffline
{
    private const string Api = @"D:\PLC\Automation\Portal V16\PublicAPI\V16";
    private const string TestRoot = @"D:\PLC\test_projects\";
    private const string CapabilitiesJson = "{\"version\":\"2.0\",\"modes\":[\"provision\",\"hardware\",\"close\",\"close-discard\",\"watch-create\",\"watch-import\",\"force-import\",\"tables-export\"]}";

    private static int Main(string[] args)
    {
        if (args.Length == 1 && (args[0] == "--capabilities" || args[0] == "capabilities"))
        {
            Console.WriteLine(CapabilitiesJson);
            return 0;
        }
        AppDomain.CurrentDomain.AssemblyResolve += (sender, request) =>
        {
            var path = Path.Combine(Api, new AssemblyName(request.Name).Name + ".dll");
            return File.Exists(path) ? Assembly.LoadFrom(path) : null;
        };
        try
        {
            if (args.Length < 3)
                throw new ArgumentException("Usage: PortalOffline.exe --capabilities | provision|hardware|close|close-discard|watch-create|watch-import|force-import|tables-export ...");
            var project = new FileInfo(Path.GetFullPath(args[1]));
            if (!project.FullName.StartsWith(TestRoot, StringComparison.OrdinalIgnoreCase)
                || !string.Equals(project.Extension, ".ap16", StringComparison.OrdinalIgnoreCase)
                || project.FullName.StartsWith(TestRoot + "AEW_V16_Acceptance_", StringComparison.OrdinalIgnoreCase))
                throw new ArgumentException("An independent test .ap16 is required.");
            for (var parent = project.Directory; parent != null; parent = parent.Parent)
                if (parent.Exists && (parent.Attributes & FileAttributes.ReparsePoint) != 0)
                    throw new ArgumentException("Project path contains a reparse point.");
            if (project.Exists && (project.Attributes & FileAttributes.ReparsePoint) != 0)
                throw new ArgumentException("Project file is a reparse point.");
            return Run(args, project);
        }
        catch (Exception error)
        {
            Console.Error.WriteLine(error);
            return 1;
        }
    }

    [MethodImpl(MethodImplOptions.NoInlining)]
    private static int Run(string[] args, FileInfo path)
    {
        var process = TiaPortal.GetProcesses().Single(item => item.Id == int.Parse(args[2]));
        if (process.ProjectPath != null && !string.Equals(process.ProjectPath.FullName, path.FullName, StringComparison.OrdinalIgnoreCase))
            throw new InvalidOperationException("The selected Portal is using another project.");
        using (var portal = process.Attach())
        {
            var borrowed = portal.Projects.Count > 0;
            var project = borrowed ? portal.Projects.Single() : portal.Projects.Open(path);
            if (!string.Equals(project.Path.FullName, path.FullName, StringComparison.OrdinalIgnoreCase))
                throw new InvalidOperationException("Unexpected project identity.");
            try
            {
                if (args[0] == "close" && args.Length == 3)
                {
                    if (!borrowed)
                        throw new InvalidOperationException("Project is not open in the selected Portal PID.");
                    if (project.IsModified)
                        throw new InvalidOperationException("Project has unsaved changes (IsModified=True). Inspect first, then save or use 'close-discard' to discard unsaved changes without restarting TIA.");
                    project.Close();
                    Console.WriteLine("Closed {0}; RemainingOpenProjects={1}", path.FullName, portal.Projects.Count);
                    return 0;
                }
                if (args[0] == "close-discard" && args.Length == 3)
                {
                    if (!borrowed)
                        throw new InvalidOperationException("Project is not open in the selected Portal PID.");
                    Console.WriteLine("Discarding unsaved changes (IsModified={0}) and closing {1}", project.IsModified, path.FullName);
                    project.Close();
                    Console.WriteLine("Closed (discarded) {0}; RemainingOpenProjects={1}", path.FullName, portal.Projects.Count);
                    return 0;
                }
                if (args[0] == "provision" && args.Length == 5)
                {
                    if (borrowed || project.Devices.Count != 0)
                        throw new InvalidOperationException("Expected a saved, closed, empty test project.");
                    var catalog = (ModuleInformationProvider)project.HwUtilities.Find("ModuleInformationProvider");
                    var candidates = catalog.FindModuleTypes(args[4].Split('/')[0]).ToArray();
                    Console.WriteLine("Catalog: {0}", string.Join(" | ", candidates));
                    var exact = candidates.Single(item => item == args[4]);
                    var target = project.Devices.CreateWithItem(exact, args[3], args[3]);
                    Console.WriteLine("Created {0}: {1}", target.Name, exact);
                    project.IsSimulationDuringBlockCompilationEnabled = true;
                    Console.WriteLine("Simulation enabled: {0}", project.IsSimulationDuringBlockCompilationEnabled);
                    project.Save();
                    return 0;
                }
                if (args[0] == "hardware" && args.Length == 4)
                {
                    var device = project.Devices.Single(item => item.Name == args[3]);
                    var result = device.GetService<ICompilable>().Compile();
                    Console.WriteLine("Hardware State={0}; Errors={1}; Warnings={2}", result.State, result.ErrorCount, result.WarningCount);
                    PrintMessages(result.Messages, 0);
                    project.Save();
                    return result.ErrorCount == 0 ? 0 : 3;
                }
                if (args[0] == "watch-create" && args.Length == 5)
                {
                    var plc = FindPlcSoftware(project, args[3]);
                    var tables = plc.WatchAndForceTableGroup.WatchTables;
                    var existing = tables.Find(args[4]);
                    if (existing == null)
                    {
                        existing = tables.Create(args[4]);
                        Console.WriteLine("Created WatchTable: {0}", existing.Name);
                    }
                    else
                    {
                        Console.WriteLine("Existing WatchTable: {0}", existing.Name);
                    }
                    project.Save();
                    return 0;
                }
                if (args[0] == "watch-import" && args.Length == 5)
                {
                    var plc = FindPlcSoftware(project, args[3]);
                    var xml = new FileInfo(Path.GetFullPath(args[4]));
                    if (!xml.Exists)
                        throw new FileNotFoundException("WatchTable XML not found", xml.FullName);
                    var imported = plc.WatchAndForceTableGroup.WatchTables.Import(xml, ImportOptions.Override);
                    foreach (var table in imported)
                        Console.WriteLine("Imported WatchTable: {0}", table.Name);
                    project.Save();
                    return 0;
                }
                if (args[0] == "force-import" && args.Length == 5)
                {
                    var plc = FindPlcSoftware(project, args[3]);
                    var xml = new FileInfo(Path.GetFullPath(args[4]));
                    if (!xml.Exists)
                        throw new FileNotFoundException("ForceTable XML not found", xml.FullName);
                    var imported = plc.WatchAndForceTableGroup.ForceTables.Import(xml, ImportOptions.Override);
                    foreach (var table in imported)
                        Console.WriteLine("Imported ForceTable: {0}", table.Name);
                    project.Save();
                    return 0;
                }
                if (args[0] == "tables-export" && args.Length == 5)
                {
                    var plc = FindPlcSoftware(project, args[3]);
                    var outDir = Directory.CreateDirectory(Path.GetFullPath(args[4]));
                    int watchCount = 0;
                    int forceCount = 0;
                    foreach (var wt in plc.WatchAndForceTableGroup.WatchTables)
                    {
                        var target = new FileInfo(Path.Combine(outDir.FullName, "watch_" + SanitizeFileName(wt.Name) + ".xml"));
                        var opt = ExportWithFallback(target, options => wt.Export(target, options));
                        Console.WriteLine("Exported WatchTable ({0}): {1} -> {2}", opt, wt.Name, target.FullName);
                        watchCount++;
                    }
                    foreach (var ft in plc.WatchAndForceTableGroup.ForceTables)
                    {
                        var target = new FileInfo(Path.Combine(outDir.FullName, "force_" + SanitizeFileName(ft.Name) + ".xml"));
                        var opt = ExportWithFallback(target, options => ft.Export(target, options));
                        Console.WriteLine("Exported ForceTable ({0}): {1} -> {2}", opt, ft.Name, target.FullName);
                        forceCount++;
                    }
                    Console.WriteLine("TablesSummary: WatchTables={0}; ForceTables={1}", watchCount, forceCount);
                    return 0;
                }
                throw new ArgumentException("Invalid operation or arguments.");
            }
            finally
            {
                if (!borrowed && !project.IsModified)
                    project.Close();
                else if (!borrowed && project.IsModified)
                    Console.Error.WriteLine("ProjectState: Open=True; IsModified=True; Path={0}", project.Path.FullName);
            }
        }
    }

    private static ExportOptions ExportWithFallback(FileInfo target, Action<ExportOptions> exporter)
    {
        if (target.Exists) target.Delete();
        try
        {
            exporter(ExportOptions.WithDefaults);
            return ExportOptions.WithDefaults;
        }
        catch (EngineeringException)
        {
            if (target.Exists) target.Delete();
            exporter(ExportOptions.None);
            return ExportOptions.None;
        }
    }

    private static PlcSoftware FindPlcSoftware(Project project, string deviceName)
    {
        var device = project.Devices.Single(item => item.Name == deviceName);
        var plc = FindPlcInItems(device.DeviceItems);
        if (plc == null)
            throw new InvalidOperationException("No PlcSoftware found on device " + deviceName);
        return plc;
    }

    private static PlcSoftware FindPlcInItems(DeviceItemComposition items)
    {
        foreach (DeviceItem item in items)
        {
            var container = item.GetService<SoftwareContainer>();
            var plc = container != null ? container.Software as PlcSoftware : null;
            if (plc != null)
                return plc;
            var nested = FindPlcInItems(item.DeviceItems);
            if (nested != null)
                return nested;
        }
        return null;
    }

    private static string SanitizeFileName(string name)
    {
        foreach (var ch in Path.GetInvalidFileNameChars())
            name = name.Replace(ch, '_');
        return name;
    }

    private static void PrintMessages(CompilerResultMessageComposition messages, int depth)
    {
        foreach (var message in messages)
        {
            Console.WriteLine("{0}{1} {2}: {3}", new string(' ', depth * 2), message.State, message.Path, message.Description);
            PrintMessages(message.Messages, depth + 1);
        }
    }
}
