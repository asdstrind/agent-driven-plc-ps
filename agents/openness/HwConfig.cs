// Plan-driven TIA Portal V16 Openness helper for hardware configuration of an existing project.
// Built for this task only; not part of the tia-portal-v16 skill runtime.
//
// Usage:
//   HwConfig.exe <project.ap16> <portalPid> <opsFile> [--save]
// Ops file is UTF-8 text: one operation per line, fields separated by '|', '#' starts a comment.
// Full log: <opsFile>.log.txt (UTF-8).
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Runtime.CompilerServices;
using System.Text;
using Siemens.Engineering;
using Siemens.Engineering.Compiler;
using Siemens.Engineering.HW;
using Siemens.Engineering.HW.Features;
using Siemens.Engineering.HW.Utilities;
using Siemens.Engineering.Hmi;
using Siemens.Engineering.Hmi.Communication;
using FeatureNetworkInterface = Siemens.Engineering.HW.Features.NetworkInterface;
using HmiConnection = Siemens.Engineering.Hmi.Communication.Connection;

internal static class HwConfig
{
    private const string Api = @"D:\PLC\Automation\Portal V16\PublicAPI\V16";
    private const string BinApi = @"D:\PLC\Automation\Portal V16\Bin\PublicAPI";

    private static readonly StringBuilder LogText = new StringBuilder();
    private static bool _failed;

    private static int Main(string[] args)
    {
        AppDomain.CurrentDomain.AssemblyResolve += ResolveAssembly;
        try
        {
            if (args.Length == 1 && args[0] == "--capabilities")
            {
                Console.WriteLine("{\"version\":\"1.0\",\"ops\":\"plan-file\"}");
                return 0;
            }
            if (args.Length < 3)
            {
                Console.Error.WriteLine("Usage: HwConfig.exe <project.ap16> <portalPid> <opsFile> [--save]");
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
            if (project == null) project = portal.Projects.Open(expected);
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
            case "catalog": Catalog(project, Args(op, 1)); return;
            case "inspect": Inspect(project, new string[0]); return;
            case "devices": ListDevices(project); return;
            case "createdevice": CreateDevice(project, Args(op, 2)); return;
            case "createdevice2": CreateDevice2(project, Args(op, 3)); return;
            case "trycreatedevice2": TryCreateDevice2(project, Args(op, 4)); return;
            case "createdeviceonly": CreateDeviceOnly(project, Args(op, 2)); return;
            case "trycreate": TryCreate(project, Args(op, 2)); return;
            case "trycreateonly": TryCreateOnly(project, Args(op, 2)); return;
            case "tryplug": TryPlug(project, Args(op, 3)); return;
            case "findcontainer": FindContainer(project, Args(op, 1)); return;
            case "items": Items(project, Args(op, 1)); return;
            case "deleteitem": DeleteItem(project, Args(op, 1)); return;
            case "deletedevice": DeleteDevice(project, Args(op, 1)); return;
            case "renamedevice": RenameDevice(project, Args(op, 2)); return;
            case "plug": Plug(project, Args(op, 4)); return;
            case "pluglocations": PlugLocations(project, Args(op, 1)); return;
            case "nodes": ShowNodes(project, Args(op, 1)); return;
            case "nodeattrs": NodeAttrs(project, Args(op, 1)); return;
            case "setnodeattr": SetNodeAttr(project, Args(op, 3)); return;
            case "createsubnet": CreateSubnet(project, Args(op, 2)); return;
            case "renamesubnet": RenameSubnet(project, Args(op, 2)); return;
            case "attachments": ShowAttachments(project); return;
            case "attachsubnet": AttachSubnet(project, Args(op, 2)); return;
            case "createiosystem": CreateIoSystem(project, Args(op, 2)); return;
            case "connectio": ConnectIo(project, Args(op, 3)); return;
            case "ioconnectors": ShowIoConnectors(project, Args(op, 1)); return;
            case "ports": ShowPorts(project, Args(op, 1)); return;
            case "connectports": ConnectPorts(project, Args(op, 4)); return;
            case "disconnectports": DisconnectPorts(project, Args(op, 4)); return;
            case "compiledevice": CompileDevice(project, Args(op, 1)); return;
            case "save": project.Save(); Log("RESULT: saved IsModified=" + project.IsModified); return;
            case "simulationenable":
                project.IsSimulationDuringBlockCompilationEnabled = true;
                Log("RESULT: IsSimulationDuringBlockCompilationEnabled=" + project.IsSimulationDuringBlockCompilationEnabled);
                return;
            case "hmiconnections": HmiConnections(project, Args(op, 1)); return;
            case "hmiconnectionexport": HmiConnectionExport(project, Args(op, 2)); return;
            case "hmiconnectionprobepubliccreate": HmiConnectionProbe(project, Args(op, 2)); return;
            case "hmitargetinfo": HmiTargetInfo(project, Args(op, 1)); return;
            case "addr": ShowAddresses(project, Args(op, 1)); return;
            case "setitemname": SetItemName(project, Args(op, 2)); return;
            case "setattr": SetAttrOp(project, Args(op, 3)); return;
            case "getattr": GetAttrOp(project, Args(op, 2)); return;
            case "itemattrs": ItemAttrs(project, Args(op, 1)); return;
            case "sleep": System.Threading.Thread.Sleep(int.Parse(op[1], CultureInfo.InvariantCulture)); return;
            default: throw new ArgumentException("Unknown op: " + op[0]);
        }
    }

    private static string[] Args(List<string> op, int count)
    {
        if (op.Count - 1 < count)
            throw new ArgumentException("Operation '" + op[0] + "' needs " + count + " argument(s), got " + (op.Count - 1));
        return op.Skip(1).ToArray();
    }

    // ---------------- catalog ----------------

    private static void Catalog(Project project, string[] patterns)
    {
        var catalog = project.HwUtilities.Find("ModuleInformationProvider") as ModuleInformationProvider;
        if (catalog == null) throw new InvalidOperationException("ModuleInformationProvider not available");
        foreach (var pattern in patterns)
        {
            try
            {
                var found = catalog.FindModuleTypes(pattern).ToArray();
                Log("RESULT: catalog[" + pattern + "] count=" + found.Length);
                foreach (var item in found) Log("  CATALOG " + item);
            }
            catch (Exception error)
            {
                Log("RESULT: catalog[" + pattern + "] ERROR " + error.GetType().Name + ": " + error.Message);
            }
        }
    }

    // ---------------- devices ----------------

    private static void ListDevices(Project project)
    {
        Log("RESULT: devices=" + project.Devices.Count);
        foreach (Device device in project.Devices)
            Log("  DEVICE " + device.Name + "  type='" + device.TypeIdentifier + "'  items=" + device.DeviceItems.Count);
    }

    private static void CreateDevice(Project project, string[] args)
    {
        var typeIdentifier = args[0];
        var deviceName = args[1];
        var existing = FindDeviceOrNull(project, deviceName);
        if (existing != null)
        {
            Log("RESULT: exists name=" + existing.Name + " type='" + existing.TypeIdentifier + "' (not recreated)");
            return;
        }
        var device = project.Devices.CreateWithItem(typeIdentifier, deviceName, deviceName);
        Log("RESULT: created name=" + device.Name + " type='" + device.TypeIdentifier + "' items=" + device.DeviceItems.Count);
        DumpItems(device.DeviceItems, 1);
    }

    private static void DeleteDevice(Project project, string[] args)
    {
        var device = RequireDevice(project, args[0]);
        device.Delete();
        Log("RESULT: deleted " + args[0]);
    }

    private static void CreateDevice2(Project project, string[] args)
    {
        var typeIdentifier = args[0];
        var itemName = args[1];
        var deviceName = args[2];
        var existing = FindDeviceOrNull(project, deviceName);
        if (existing != null)
        {
            Log("RESULT: exists name=" + existing.Name + " type='" + existing.TypeIdentifier + "' (not recreated)");
            return;
        }
        var device = project.Devices.CreateWithItem(typeIdentifier, itemName, deviceName);
        Log("RESULT: created name=" + device.Name + " type='" + device.TypeIdentifier + "' items=" + device.DeviceItems.Count);
        DumpItems(device.DeviceItems, 1);
    }

    private static void TryCreateDevice2(Project project, string[] args)
    {
        var baseName = args[0];
        var typeIdentifier = args[1];
        var itemName = args[2];
        var deviceName = args[3];
        var existing = FindDeviceOrNull(project, deviceName);
        if (existing != null) { Log("RESULT: exists already name=" + existing.Name); return; }
        try
        {
            var device = project.Devices.CreateWithItem(typeIdentifier, itemName, deviceName);
            Log("RESULT: CREATE-OK typeId='" + typeIdentifier + "' item='" + itemName + "' device='" + deviceName
                + "' -> name='" + device.Name + "' type='" + device.TypeIdentifier + "' items=" + device.DeviceItems.Count);
            DumpItems(device.DeviceItems, 1);
            device.Delete();
            Log("  cleaned up probe device");
        }
        catch (Exception error)
        {
            var inner = error.InnerException ?? error;
            Log("RESULT: CREATE-FAIL typeId='" + typeIdentifier + "' item='" + itemName + "' device='" + deviceName
                + "' -> " + inner.GetType().Name + ": " + inner.Message);
        }
    }

    private static void CreateDeviceOnly(Project project, string[] args)
    {
        var typeIdentifier = args[0];
        var deviceName = args[1];
        var existing = FindDeviceOrNull(project, deviceName);
        if (existing != null)
        {
            Log("RESULT: exists name=" + existing.Name + " type='" + existing.TypeIdentifier + "' (not recreated)");
            DumpItems(existing.DeviceItems, 1);
            return;
        }
        var device = project.Devices.Create(typeIdentifier, deviceName);
        Log("RESULT: created-only name=" + device.Name + " type='" + device.TypeIdentifier + "' items=" + device.DeviceItems.Count);
        DumpItems(device.DeviceItems, 1);
        try
        {
            foreach (var location in device.GetPlugLocations())
                Log("  DEVICELOCATION " + DescribePlugLocation(location));
        }
        catch (Exception error)
        {
            Log("  DEVICELOCATION error: " + error.Message);
        }
    }

    private static void Items(Project project, string[] args)
    {
        var device = RequireDevice(project, args[0]);
        Log("RESULT: items device='" + device.Name + "' type='" + device.TypeIdentifier + "'");
        DumpItems(device.DeviceItems, 1);
    }

    private static void TryCreate(Project project, string[] args)
    {
        var baseName = args[0];
        var candidates = args.Skip(1).ToArray();
        var index = 0;
        foreach (var typeIdentifier in candidates)
        {
            index++;
            var name = baseName + "_" + index;
            try
            {
                var device = project.Devices.CreateWithItem(typeIdentifier, name, name);
                Log("RESULT: CREATE-OK typeId='" + typeIdentifier + "' -> name='" + device.Name + "' type='" + device.TypeIdentifier
                    + "' items=" + device.DeviceItems.Count);
                DumpItems(device.DeviceItems, 1);
                device.Delete();
                Log("  cleaned up probe device");
            }
            catch (Exception error)
            {
                var inner = error.InnerException ?? error;
                Log("RESULT: CREATE-FAIL typeId='" + typeIdentifier + "' -> " + inner.GetType().Name + ": " + inner.Message);
            }
        }
    }

    private static void TryCreateOnly(Project project, string[] args)
    {
        var baseName = args[0];
        var candidates = args.Skip(1).ToArray();
        var index = 0;
        foreach (var typeIdentifier in candidates)
        {
            index++;
            var name = baseName + "_" + index;
            try
            {
                var device = project.Devices.Create(typeIdentifier, name);
                Log("RESULT: CREATEONLY-OK typeId='" + typeIdentifier + "' -> name='" + device.Name + "' type='" + device.TypeIdentifier
                    + "' items=" + device.DeviceItems.Count);
                DumpItems(device.DeviceItems, 1);
                try
                {
                    foreach (var location in device.GetPlugLocations())
                        Log("  DEVICELOCATION " + DescribePlugLocation(location));
                }
                catch (Exception locationError)
                {
                    Log("  DEVICELOCATION error: " + locationError.Message);
                }
                device.Delete();
                Log("  cleaned up probe device");
            }
            catch (Exception error)
            {
                var inner = error.InnerException ?? error;
                Log("RESULT: CREATEONLY-FAIL typeId='" + typeIdentifier + "' -> " + inner.GetType().Name + ": " + inner.Message);
            }
        }
    }

    private static void TryPlug(Project project, string[] args)
    {
        var targetPath = args[0];
        var position = int.Parse(args[1], CultureInfo.InvariantCulture);
        var candidates = args.Skip(2).ToArray();
        var index = 0;
        foreach (var typeIdentifier in candidates)
        {
            index++;
            var itemName = "Item_" + index;
            var target = ResolvePath(project, targetPath);
            try
            {
                var can = target.CanPlugNew(typeIdentifier, itemName, position);
                Log("RESULT: CANPLUG typeId='" + typeIdentifier + "' pos=" + position + " -> " + can);
                if (!can)
                {
                    Log("  skipped because CanPlugNew is false");
                    continue;
                }
            }
            catch (Exception error)
            {
                var inner = error.InnerException ?? error;
                Log("RESULT: CANPLUG-ERROR typeId='" + typeIdentifier + "' -> " + inner.GetType().Name + ": " + inner.Message);
                continue;
            }
            try
            {
                var item = target.PlugNew(typeIdentifier, itemName, position);
                Log("RESULT: PLUG-OK typeId='" + typeIdentifier + "' -> item='" + item.Name + "' pos=" + item.PositionNumber
                    + " type='" + item.TypeIdentifier + "'");
                DumpItems(item.DeviceItems, 1);
            }
            catch (Exception error)
            {
                var inner2 = error.InnerException ?? error;
                Log("RESULT: PLUG-FAIL typeId='" + typeIdentifier + "' -> " + inner2.GetType().Name + ": " + inner2.Message);
            }
        }
    }

    private static void FindContainer(Project project, string[] args)
    {
        var catalog = project.HwUtilities.Find("ModuleInformationProvider") as ModuleInformationProvider;
        if (catalog == null) throw new InvalidOperationException("ModuleInformationProvider not available");
        foreach (var typeIdentifier in args)
        {
            try
            {
                var found = catalog.FindContainerTypes(typeIdentifier);
                Log("RESULT: containerTypes[" + typeIdentifier + "] count=" + found.Length);
                foreach (var item in found) Log("  CONTAINER " + item);
            }
            catch (Exception error)
            {
                var inner = error.InnerException ?? error;
                Log("RESULT: containerTypes[" + typeIdentifier + "] ERROR " + inner.Message);
            }
        }
    }

    private static void DeleteItem(Project project, string[] args)
    {
        var resolved = ResolvePath(project, args[0]);
        var device = resolved as Device;
        if (device != null) { device.Delete(); Log("RESULT: deleted device " + args[0]); return; }
        var item = resolved as DeviceItem;
        if (item == null) throw new InvalidOperationException("Not deletable: " + args[0]);
        item.Delete();
        Log("RESULT: deleted item " + args[0]);
    }

    private static void RenameDevice(Project project, string[] args)
    {
        var device = RequireDevice(project, args[0]);
        device.Name = args[1];
        Log("RESULT: renamed " + args[0] + " -> " + device.Name);
    }

    private static void Plug(Project project, string[] args)
    {
        var targetPath = args[0];
        var typeIdentifier = args[1];
        var itemName = args[2];
        var position = int.Parse(args[3], CultureInfo.InvariantCulture);
        var target = ResolvePath(project, targetPath);
        if (position >= 0)
        {
            try
            {
                var can = target.CanPlugNew(typeIdentifier, itemName, position);
                Log("RESULT: CanPlugNew(" + typeIdentifier + ", " + position + ")=" + can);
            }
            catch (Exception error)
            {
                Log("RESULT: CanPlugNew probe error " + error.Message);
            }
        }
        var plugged = target.PlugNew(typeIdentifier, itemName, position);
        Log("RESULT: plugged name=" + plugged.Name + " position=" + plugged.PositionNumber
            + " type='" + plugged.TypeIdentifier + "' plugged=" + plugged.IsPlugged);
    }

    private static void PlugLocations(Project project, string[] args)
    {
        var target = ResolvePath(project, args[0]);
        Log("RESULT: plugLocations target=" + target.Name);
        foreach (var location in target.GetPlugLocations())
        {
            var text = DescribePlugLocation(location);
            Log("  LOCATION " + text);
        }
        Log("  ITEMS: " + string.Join(", ", Children(target).Select(i => i.Name + "@" + i.PositionNumber).ToArray()));
    }

    private static string DescribePlugLocation(object location)
    {
        if (location == null) return "null";
        var parts = new List<string>();
        foreach (var property in location.GetType().GetProperties(BindingFlags.Public | BindingFlags.Instance))
        {
            object value;
            try { value = property.GetValue(location, null); }
            catch { continue; }
            if (value == null) continue;
            var text = value.ToString();
            if (text.Length > 120) text = text.Substring(0, 120) + "...";
            parts.Add(property.Name + "=" + text);
        }
        return string.Join("; ", parts.ToArray());
    }

    // ---------------- network interfaces, nodes ----------------

    private static void ShowNodes(Project project, string[] args)
    {
        var device = RequireDevice(project, args[0]);
        var interfaces = FindInterfaces(device);
        Log("RESULT: device=" + device.Name + " interfaces=" + interfaces.Count);
        var index = 0;
        foreach (var iface in interfaces)
        {
            var owner = iface.OwnedBy;
            Log("  INTERFACE[" + index + "] item='" + owner.Name + "' type=" + iface.InterfaceType + " nodes=" + iface.Nodes.Count
                + " ports=" + iface.Ports.Count + " ioControllers=" + iface.IoControllers.Count + " ioConnectors=" + iface.IoConnectors.Count);
            var nodeIndex = 0;
            foreach (Node node in iface.Nodes)
            {
                Log("    NODE[" + nodeIndex + "] name='" + node.Name + "' id='" + node.NodeId + "' type=" + node.NodeType
                    + " subnet=" + (node.ConnectedSubnet == null ? "<none>" : "'" + node.ConnectedSubnet.Name + "'"));
                foreach (var info in SafeAttributeInfos(node))
                {
                    var attrName = info;
                    object value;
                    try { value = node.GetAttribute(attrName); } catch { value = "<unreadable>"; }
                    Log("      ATTR " + attrName + " = " + FormatValue(value));
                }
                nodeIndex++;
            }
            var portIndex = 0;
            foreach (NetworkPort port in iface.Ports)
            {
                Log("    PORT[" + portIndex + "] " + DescribePort(port));
                portIndex++;
            }
            foreach (IoConnector connector in iface.IoConnectors)
                Log("    IOCONNECTOR connected=" + (connector.ConnectedToIoSystem == null ? "<none>"
                    : "'" + connector.ConnectedToIoSystem.Name + "'"));
            foreach (IoController controller in iface.IoControllers)
                Log("    IOCONTROLLER ioSystem=" + (controller.IoSystem == null ? "<none>" : "'" + controller.IoSystem.Name + "'"));
            index++;
        }
    }

    private static void NodeAttrs(Project project, string[] args)
    {
        var node = ResolveNode(project, args[0], 0);
        Log("RESULT: node='" + node.Name + "' type=" + node.NodeType
            + " subnet=" + (node.ConnectedSubnet == null ? "<none>" : node.ConnectedSubnet.Name));
        foreach (var attrName in SafeAttributeInfos(node))
        {
            object value;
            try { value = node.GetAttribute(attrName); } catch { value = "<unreadable>"; }
            Log("  ATTR " + attrName + " = " + FormatValue(value) + "  (" + (value == null ? "null" : value.GetType().Name) + ")");
        }
    }

    private static void SetNodeAttr(Project project, string[] args)
    {
        var node = ResolveNode(project, args[0], 0);
        var attributeName = args[1];
        var rawValue = args[2];
        object before;
        try { before = node.GetAttribute(attributeName); } catch { before = "<unreadable>"; }
        SetAttributeSmart(node, attributeName, rawValue);
        object after;
        try { after = node.GetAttribute(attributeName); } catch { after = "<unreadable>"; }
        Log("RESULT: node='" + node.Name + "' attr=" + attributeName + " before=" + FormatValue(before) + " after=" + FormatValue(after));
    }

    private static void CreateSubnet(Project project, string[] args)
    {
        var typeIdentifier = args[0];
        var subnetName = args[1];
        Subnet subnet;
        try { subnet = project.Subnets.Find(subnetName); }
        catch { subnet = null; }
        if (subnet != null)
        {
            Log("RESULT: subnet exists name='" + subnet.Name + "' type='" + subnet.TypeIdentifier + "' netType=" + subnet.NetType);
            return;
        }
        subnet = project.Subnets.Create(typeIdentifier, subnetName);
        Log("RESULT: subnet created name='" + subnet.Name + "' type='" + subnet.TypeIdentifier + "' netType=" + subnet.NetType
            + " totalSubnets=" + project.Subnets.Count);
    }

    private static void RenameSubnet(Project project, string[] args)
    {
        var subnet = project.Subnets.Find(args[0]);
        if (subnet == null) throw new InvalidOperationException("Subnet not found: " + args[0]);
        subnet.Name = args[1];
        Log("RESULT: subnet renamed to '" + subnet.Name + "'");
    }

    private static void ShowAttachments(Project project)
    {
        Log("RESULT: subnets=" + project.Subnets.Count);
        foreach (Subnet subnet in project.Subnets)
        {
            Log("  SUBNET '" + subnet.Name + "' type='" + subnet.TypeIdentifier + "' netType=" + subnet.NetType
                + " nodes=" + subnet.Nodes.Count + " ioSystems=" + subnet.IoSystems.Count);
            foreach (Node node in subnet.Nodes)
                Log("    SUBNETNODE '" + node.Name + "' id='" + node.NodeId + "' owner='" + (node.Parent == null ? "?" : node.Parent.ToString()) + "'");
            foreach (IoSystem ioSystem in subnet.IoSystems)
            {
                Log("    IOSYSTEM '" + ioSystem.Name + "' number=" + ioSystem.Number + " connectedDevices=" + ioSystem.ConnectedIoDevices.Count);
                foreach (IoConnector connected in ioSystem.ConnectedIoDevices)
                    Log("    IOSYSTEM-DEVICE owner='" + DescribeConnectorOwner(connected) + "'");
            }
        }
        foreach (Device device in project.Devices)
        {
            foreach (var iface in FindInterfaces(device))
            {
                foreach (IoController controller in iface.IoControllers)
                    Log("  IOCONTROLLER device='" + device.Name + "' item='" + iface.OwnedBy.Name + "' ioSystem="
                        + (controller.IoSystem == null ? "<none>" : "'" + controller.IoSystem.Name + "' number=" + controller.IoSystem.Number));
            }
        }
    }

    private static void AttachSubnet(Project project, string[] args)
    {
        var path = args[0];
        var subnetName = args[1];
        var subnet = project.Subnets.Find(subnetName);
        if (subnet == null) throw new InvalidOperationException("Subnet not found: " + subnetName);
        var node = ResolveNode(project, path, 0);
        if (node.ConnectedSubnet != null)
        {
            Log("RESULT: node='" + node.Name + "' already connected to '" + node.ConnectedSubnet.Name + "'");
            return;
        }
        node.ConnectToSubnet(subnet);
        Log("RESULT: node='" + node.Name + "' connectedTo='" + (node.ConnectedSubnet == null ? "<none>" : node.ConnectedSubnet.Name) + "'");
    }

    private static void CreateIoSystem(Project project, string[] args)
    {
        var path = args[0];
        var ioSystemName = args[1];
        var controller = ResolveIoController(project, path);
        if (controller.IoSystem != null)
        {
            Log("RESULT: ioSystem exists '" + controller.IoSystem.Name + "'");
            return;
        }
        var ioSystem = controller.CreateIoSystem(ioSystemName);
        Log("RESULT: ioSystem created '" + ioSystem.Name + "' number=" + ioSystem.Number
            + " subnet='" + (ioSystem.Subnet == null ? "<none>" : ioSystem.Subnet.Name) + "'");
    }

    private static void ConnectIo(Project project, string[] args)
    {
        var ioSystemName = args[0];
        var path = args[1];
        var device = RequireDevice(project, path);
        IoSystem target = null;
        foreach (Subnet subnet in project.Subnets)
            foreach (IoSystem ioSystem in subnet.IoSystems)
                if (string.Equals(ioSystem.Name, ioSystemName, StringComparison.OrdinalIgnoreCase)) target = ioSystem;
        if (target == null)
        {
            foreach (var iface in FindInterfaces(device))
                foreach (IoController controller in iface.IoControllers)
                    if (controller.IoSystem != null) target = controller.IoSystem;
        }
        if (target == null) throw new InvalidOperationException("No IO system found (name '" + ioSystemName + "')");
        var connectors = new List<IoConnector>();
        foreach (var iface in FindInterfaces(device))
            foreach (IoConnector connector in iface.IoConnectors) connectors.Add(connector);
        if (connectors.Count == 0) throw new InvalidOperationException("Device has no IO connector: " + device.Name);
        foreach (var connector in connectors)
        {
            if (connector.ConnectedToIoSystem != null) { Log("RESULT: already connected '" + connector.ConnectedToIoSystem.Name + "'"); continue; }
            try
            {
                connector.ConnectToIoSystem(target);
                Log("RESULT: ioConnector connected ioSystem='" + (connector.ConnectedToIoSystem == null ? "<none>" : connector.ConnectedToIoSystem.Name)
                    + "' controller='" + ConnectorControllerName(connector) + "'");
            }
            catch (Exception error)
            {
                var inner = error.InnerException ?? error;
                Log("RESULT: ioConnector connect refused: " + inner.GetType().Name + ": " + inner.Message);
            }
        }
    }

    private static string ConnectorControllerName(IoConnector connector)
    {
        try
        {
            var controller = connector.GetIoController();
            return controller == null ? "<none>" : (controller.IoSystem == null ? "<no iosystem>" : controller.IoSystem.Name);
        }
        catch (Exception error) { return "<error:" + error.Message + ">"; }
    }

    private static void ShowIoConnectors(Project project, string[] args)
    {
        var device = RequireDevice(project, args[0]);
        foreach (var iface in FindInterfaces(device))
        {
            var index = 0;
            foreach (IoConnector connector in iface.IoConnectors)
            {
                Log("RESULT: ioConnector[" + index + "] of '" + iface.OwnedBy.Name + "'");
                foreach (var attrName in SafeAttributeInfos(connector))
                {
                    var value = GetAttributeSafe(connector, attrName);
                    Log("  ATTR " + attrName + " = " + FormatValue(value));
                }
                index++;
            }
        }
    }

    // ---------------- ports and topology ----------------

    private static void ShowPorts(Project project, string[] args)
    {
        var device = RequireDevice(project, args[0]);
        Log("RESULT: ports device=" + device.Name);
        foreach (var iface in FindInterfaces(device))
        {
            Log("  INTERFACE item='" + iface.OwnedBy.Name + "' ports=" + iface.Ports.Count);
            var index = 0;
            foreach (NetworkPort port in iface.Ports)
            {
                Log("    PORT[" + index + "] " + DescribePort(port));
                index++;
            }
        }
    }

    private static string DescribePort(NetworkPort port)
    {
        var parts = new List<string>();
        try { parts.Add("name='" + GetAttributeSafe(port, "Name") + "'"); } catch { }
        try { parts.Add("number=" + GetAttributeSafe(port, "PortNumber")); } catch { }
        try
        {
            var connected = new List<string>();
            foreach (NetworkPort partner in port.ConnectedPorts)
            {
                var partnerOwner = partner.Interface == null || partner.Interface.OwnedBy == null ? "?" : partner.Interface.OwnedBy.Name;
                connected.Add(GetAttributeSafe(partner, "Name") + "@" + partnerOwner);
            }
            parts.Add("connected=[" + string.Join(", ", connected.ToArray()) + "]");
        }
        catch (Exception error) { parts.Add("connected=<error:" + error.Message + ">"); }
        return string.Join(" ", parts.ToArray());
    }

    private static void ConnectPorts(Project project, string[] args)
    {
        var portA = ResolvePort(project, args[0], args[1]);
        var portB = ResolvePort(project, args[2], args[3]);
        int before = portA.ConnectedPorts.Count;
        portA.ConnectToPort(portB);
        Log("RESULT: connect '" + DescribePort(portA) + "' <-> '" + DescribePort(portB) + "' before=" + before
            + " after=" + portA.ConnectedPorts.Count);
    }

    private static void DisconnectPorts(Project project, string[] args)
    {
        var portA = ResolvePort(project, args[0], args[1]);
        var portB = ResolvePort(project, args[2], args[3]);
        portA.DisconnectFromPort(portB);
        Log("RESULT: disconnect done, remaining=" + portA.ConnectedPorts.Count);
    }

    private static NetworkPort ResolvePort(Project project, string path, string portName)
    {
        var interfaceItem = ResolveInterfaceItem(project, path);
        var iface = interfaceItem.GetService<FeatureNetworkInterface>();
        if (iface == null) throw new InvalidOperationException("No network interface on " + path);
        var matches = new List<NetworkPort>();
        foreach (NetworkPort port in iface.Ports)
        {
            var name = Convert.ToString(GetAttributeSafe(port, "Name"), CultureInfo.InvariantCulture);
            if (string.Equals(name, portName, StringComparison.OrdinalIgnoreCase)) matches.Add(port);
        }
        if (matches.Count == 1) return matches[0];
        var available = string.Join(", ", iface.Ports.Select(p => Convert.ToString(GetAttributeSafe(p, "Name"), CultureInfo.InvariantCulture)).ToArray());
        throw new InvalidOperationException("Port '" + portName + "' not found on " + path + " (available: " + available + ")");
    }

    // ---------------- compile ----------------

    private static void CompileDevice(Project project, string[] args)
    {
        var device = RequireDevice(project, args[0]);
        var compiler = device.GetService<ICompilable>();
        if (compiler == null) throw new InvalidOperationException("Device has no ICompilable service: " + device.Name);
        var result = compiler.Compile();
        Log("RESULT: compile device='" + device.Name + "' State=" + result.State + " Errors=" + result.ErrorCount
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

    // ---------------- addresses ----------------

    private static void ShowAddresses(Project project, string[] args)
    {
        var device = RequireDevice(project, args[0]);
        foreach (var item in WalkItems(device))
        {
            if (item.Addresses.Count == 0) continue;
            foreach (Address address in item.Addresses)
            {
                object start = null, length = null;
                try { start = address.GetAttribute("StartAddress"); } catch { }
                try { length = address.GetAttribute("Length"); } catch { }
                Log("  ADDR item='" + item.Name + "' position=" + item.PositionNumber + " start=" + FormatValue(start) + " length=" + FormatValue(length));
            }
        }
    }

    // ---------------- generic attribute access ----------------

    private static void SetItemName(Project project, string[] args)
    {
        var item = ResolvePath(project, args[0]) as DeviceItem;
        if (item == null) throw new InvalidOperationException("Not a device item: " + args[0]);
        item.Name = args[1];
        Log("RESULT: item renamed to '" + item.Name + "'");
    }

    private static void SetAttrOp(Project project, string[] args)
    {
        var owner = ResolvePath(project, args[0]);
        SetAttributeSmart(owner, args[1], args[2]);
        Log("RESULT: attr set on '" + owner.Name + "' " + args[1] + "=" + FormatValue(GetAttributeSafe(owner, args[1])));
    }

    private static void GetAttrOp(Project project, string[] args)
    {
        var owner = ResolvePath(project, args[0]);
        Log("RESULT: attr '" + args[1] + "' = " + FormatValue(GetAttributeSafe(owner, args[1])));
    }

    private static void ItemAttrs(Project project, string[] args)
    {
        var owner = ResolvePath(project, args[0]);
        Log("RESULT: item='" + owner.Name + "' type='" + owner.TypeIdentifier + "'");
        foreach (var attrName in SafeAttributeInfos(owner))
        {
            var value = GetAttributeSafe(owner, attrName);
            Log("  ATTR " + attrName + " = " + FormatValue(value));
        }
    }

    // ---------------- HMI ----------------

    private static void HmiConnections(Project project, string[] args)
    {
        var hmi = RequireHmi(project, args[0]);
        Log("RESULT: hmi='" + hmi.Name + "' connections=" + hmi.Connections.Count);
        foreach (HmiConnection connection in hmi.Connections)
        {
            Log("  HMICONNECTION '" + connection.Name + "'");
            foreach (var attrName in SafeAttributeInfos(connection))
            {
                var value = GetAttributeSafe(connection, attrName);
                Log("    ATTR " + attrName + " = " + FormatValue(value));
            }
        }
    }

    private static void HmiConnectionExport(Project project, string[] args)
    {
        var hmi = RequireHmi(project, args[0]);
        var target = new FileInfo(Path.GetFullPath(args[1]));
        var count = 0;
        foreach (HmiConnection connection in hmi.Connections)
        {
            var file = new FileInfo(Path.Combine(target.DirectoryName, target.Name.Replace(".xml", "") + "_" + Sanitize(connection.Name) + ".xml"));
            if (!string.IsNullOrEmpty(target.Name))
            {
                connection.Export(file, ExportOptions.None);
                Log("RESULT: exported '" + connection.Name + "' -> " + file.FullName);
                count++;
            }
        }
        Log("RESULT: exported connections=" + count);
    }

    private static void HmiConnectionProbe(Project project, string[] args)
    {
        var hmi = RequireHmi(project, args[0]);
        var plc = RequireDevice(project, args[1]);
        Log("RESULT: probe public-create HMI connection hmi='" + hmi.Name + "' plc='" + plc.Name + "'");
        var engineeringObject = hmi as IEngineeringObject;
        if (engineeringObject == null) { Log("RESULT: HmiTarget is not IEngineeringObject"); return; }
        var methods = engineeringObject.GetType().GetMethods(BindingFlags.Public | BindingFlags.Instance)
            .Where(m => m.Name == "Create").ToArray();
        Log("RESULT: IEngineeringObject.Create overloads=" + methods.Length);
        foreach (var method in methods)
        {
            var parameters = method.GetParameters();
            Log("  OVERLOAD " + method.ReturnType.Name + " Create(" + string.Join(", ",
                parameters.Select(p => p.ParameterType.Name + " " + p.Name).ToArray()) + ")");
            if (parameters.Length != 3) continue;
            var argsForCall = new object[3];
            argsForCall[0] = "Connections";
            argsForCall[1] = typeof(HmiConnection);
            argsForCall[2] = new object[0];
            try
            {
                var created = method.Invoke(engineeringObject, argsForCall);
                Log("  RESULT-CREATE: " + (created == null ? "<null>" : created.ToString()));
            }
            catch (Exception error)
            {
                var inner = error.InnerException ?? error;
                Log("  RESULT-CREATE-REFUSED: " + inner.GetType().Name + ": " + inner.Message);
            }
        }
    }

    private static void HmiTargetInfo(Project project, string[] args)
    {
        var hmi = RequireHmi(project, args[0]);
        Log("RESULT: hmi name='" + hmi.Name + "' connections=" + hmi.Connections.Count);
        foreach (var property in hmi.GetType().GetProperties(BindingFlags.Public | BindingFlags.Instance))
        {
            object value;
            try { value = property.GetValue(hmi, null); } catch { continue; }
            if (value == null) continue;
            var props = value.GetType().GetProperties(BindingFlags.Public | BindingFlags.Instance)
                .Where(p => p.Name == "Count").ToArray();
            var countText = "";
            if (props.Length == 1)
            {
                try { countText = " count=" + props[0].GetValue(value, null); } catch { }
            }
            Log("  HMI." + property.Name + " -> " + value.GetType().Name + countText);
        }
    }

    // ---------------- resolution helpers ----------------

    private static Device FindDeviceOrNull(Project project, string name)
    {
        foreach (Device device in project.Devices)
            if (string.Equals(device.Name, name, StringComparison.Ordinal)) return device;
        return null;
    }

    private static Device RequireDevice(Project project, string name)
    {
        var device = FindDeviceOrNull(project, name);
        if (device == null) throw new InvalidOperationException("Device not found: " + name);
        return device;
    }

    private static HardwareObject ResolvePath(Project project, string path)
    {
        var segments = path.Split(new[] { '/' }, StringSplitOptions.RemoveEmptyEntries);
        if (segments.Length == 0) throw new ArgumentException("Empty path");
        var device = RequireDevice(project, segments[0]);
        HardwareObject current = device;
        for (var i = 1; i < segments.Length; i++)
        {
            var next = Children(current).FirstOrDefault(item => string.Equals(item.Name, segments[i], StringComparison.Ordinal));
            if (next == null)
            {
                var available = string.Join(", ", Children(current).Select(item => item.Name).ToArray());
                throw new InvalidOperationException("Item '" + segments[i] + "' not found under '" + current.Name + "' (available: " + available + ")");
            }
            current = next;
        }
        return current;
    }

    private static IEnumerable<DeviceItem> Children(HardwareObject owner)
    {
        var list = new List<DeviceItem>();
        try { foreach (DeviceItem item in owner.DeviceItems) list.Add(item); }
        catch { }
        return list;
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

    private static List<FeatureNetworkInterface> FindInterfaces(Device device)
    {
        var result = new List<FeatureNetworkInterface>();
        foreach (var item in WalkItems(device))
        {
            try
            {
                var iface = item.GetService<FeatureNetworkInterface>();
                if (iface != null) result.Add(iface);
            }
            catch { }
        }
        return result;
    }

    private static DeviceItem ResolveInterfaceItem(Project project, string path)
    {
        var resolved = ResolvePath(project, path);
        var item = resolved as DeviceItem;
        if (item != null)
        {
            var iface = item.GetService<FeatureNetworkInterface>();
            if (iface != null) return item;
            foreach (var child in WalkItemsFrom(item))
            {
                var childInterface = child.GetService<FeatureNetworkInterface>();
                if (childInterface != null) return child;
            }
            throw new InvalidOperationException("No network interface under " + path);
        }
        var device = (Device)resolved;
        foreach (var candidate in WalkItems(device))
        {
            var iface = candidate.GetService<FeatureNetworkInterface>();
            if (iface != null) return candidate;
        }
        throw new InvalidOperationException("Device has no network interface: " + path);
    }

    private static IEnumerable<DeviceItem> WalkItemsFrom(DeviceItem root)
    {
        foreach (DeviceItem child in root.DeviceItems)
        {
            yield return child;
            foreach (var nested in WalkItemsFrom(child)) yield return nested;
        }
    }

    private static Node ResolveNode(Project project, string path, int nodeIndex)
    {
        var interfaceItem = ResolveInterfaceItem(project, path);
        var iface = interfaceItem.GetService<FeatureNetworkInterface>();
        if (iface.Nodes.Count == 0) throw new InvalidOperationException("No node on interface of " + path);
        var index = nodeIndex < 0 ? 0 : nodeIndex;
        if (index >= iface.Nodes.Count) throw new InvalidOperationException("Node index " + index + " out of range (" + iface.Nodes.Count + ")");
        return iface.Nodes[index];
    }

    private static IoController ResolveIoController(Project project, string path)
    {
        var interfaceItem = ResolveInterfaceItem(project, path);
        var iface = interfaceItem.GetService<FeatureNetworkInterface>();
        if (iface.IoControllers.Count == 0) throw new InvalidOperationException("No IO controller on interface of " + path);
        return iface.IoControllers[0];
    }

    private static HmiTarget RequireHmi(Project project, string deviceName)
    {
        var device = RequireDevice(project, deviceName);
        foreach (var item in WalkItems(device))
        {
            try
            {
                var container = item.GetService<SoftwareContainer>();
                if (container == null) continue;
                var hmi = container.Software as HmiTarget;
                if (hmi != null) return hmi;
            }
            catch { }
        }
        throw new InvalidOperationException("No HMI target found on device " + deviceName);
    }

    private static List<string> SafeAttributeInfos(object owner)
    {
        var result = new List<string>();
        var method = owner.GetType().GetMethods(BindingFlags.Public | BindingFlags.Instance)
            .FirstOrDefault(m => m.Name == "GetAttributeInfos" && m.GetParameters().Length == 0);
        if (method == null) return result;
        object infos;
        try { infos = method.Invoke(owner, null); } catch { return result; }
        if (infos == null) return result;
        var enumerable = infos as System.Collections.IEnumerable;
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
            catch (Exception error)
            {
                lastError = error.InnerException ?? error;
            }
        }
        throw new InvalidOperationException("SetAttribute('" + name + "', '" + rawValue + "') refused: "
            + (lastError == null ? "unknown" : lastError.GetType().Name + ": " + lastError.Message));
    }

    private static void DumpItems(DeviceItemComposition items, int depth)
    {
        foreach (DeviceItem item in items)
        {
            Log(new string(' ', depth * 2) + "ITEM '" + item.Name + "' pos=" + item.PositionNumber
                + " plugged=" + item.IsPlugged + " builtIn=" + item.IsBuiltIn + " type='" + item.TypeIdentifier + "'");
            DumpItems(item.DeviceItems, depth + 1);
        }
    }

    private static void DumpItemsDetailed(DeviceItemComposition items, int depth)
    {
        foreach (DeviceItem item in items)
        {
            Log(new string(' ', depth * 2) + "ITEM '" + item.Name + "' pos=" + item.PositionNumber
                + " plugged=" + item.IsPlugged + " builtIn=" + item.IsBuiltIn
                + " type='" + item.TypeIdentifier + "'"
                + " OrderNumber=" + FormatValue(GetAttributeSafe(item, "OrderNumber"))
                + " FirmwareVersion=" + FormatValue(GetAttributeSafe(item, "FirmwareVersion"))
                + " TypeName=" + FormatValue(GetAttributeSafe(item, "TypeName")));
            DumpItemsDetailed(item.DeviceItems, depth + 1);
        }
    }

    private static void Inspect(Project project, string[] args)
    {
        Log("RESULT: project='" + project.Name + "' path='" + project.Path.FullName + "' devices=" + project.Devices.Count
            + " subnets=" + project.Subnets.Count + " IsModified=" + project.IsModified);
        foreach (Device device in project.Devices)
        {
            Log("DEVICE '" + device.Name + "' type='" + device.TypeIdentifier + "'");
            DumpItemsDetailed(device.DeviceItems, 1);
            foreach (var iface in FindInterfaces(device))
            {
                Log("  IFACE item='" + iface.OwnedBy.Name + "' type=" + iface.InterfaceType
                    + " nodes=" + iface.Nodes.Count + " ports=" + iface.Ports.Count);
                foreach (Node node in iface.Nodes)
                    Log("    NODE '" + node.Name + "' id='" + node.NodeId + "' subnet="
                        + (node.ConnectedSubnet == null ? "<none>" : node.ConnectedSubnet.Name)
                        + " Address=" + FormatValue(GetAttributeSafe(node, "Address"))
                        + " SubnetMask=" + FormatValue(GetAttributeSafe(node, "SubnetMask"))
                        + " PnDeviceName=" + FormatValue(GetAttributeSafe(node, "PnDeviceName")));
                foreach (NetworkPort port in iface.Ports)
                    Log("    PORT " + DescribePort(port));
                foreach (IoConnector connector in iface.IoConnectors)
                    Log("    IOCONNECTOR to=" + (connector.ConnectedToIoSystem == null ? "<none>" : connector.ConnectedToIoSystem.Name));
                foreach (IoController controller in iface.IoControllers)
                    Log("    IOCONTROLLER ioSystem=" + (controller.IoSystem == null ? "<none>" : controller.IoSystem.Name));
            }
        }
        foreach (Subnet subnet in project.Subnets)
        {
            Log("SUBNET '" + subnet.Name + "' type='" + subnet.TypeIdentifier + "' nodes=" + subnet.Nodes.Count);
            foreach (IoSystem ioSystem in subnet.IoSystems)
            {
                Log("  IOSYSTEM '" + ioSystem.Name + "' number=" + ioSystem.Number + " connectedDevices=" + ioSystem.ConnectedIoDevices.Count);
                foreach (IoConnector connector in ioSystem.ConnectedIoDevices)
                    Log("    IOSYSTEM-DEVICE " + DescribeConnectorOwner(connector));
            }
        }
    }

    private static string DescribeConnectorOwner(IoConnector connector)
    {
        try
        {
            var iface = connector.Parent as FeatureNetworkInterface;
            if (iface != null && iface.OwnedBy != null) return iface.OwnedBy.Name;
            return connector.Parent == null ? "?" : connector.Parent.ToString();
        }
        catch { return "?"; }
    }

    private static string FormatValue(object value)
    {
        if (value == null) return "<null>";
        var text = Convert.ToString(value, CultureInfo.InvariantCulture);
        return "[" + text + "]";
    }

    private static string Sanitize(string name)
    {
        foreach (var ch in Path.GetInvalidFileNameChars()) name = name.Replace(ch, '_');
        return name;
    }
}
