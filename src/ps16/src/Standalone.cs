using System;
using System.IO;
using System.Reflection;
using System.Windows.Forms;

namespace Warehouse40 {
 // Stage34's private PS16 offline .NET host, restricted to the Stage40 workspace.
 // No changes to the installed Tune.exe or any installed library.
 public sealed class Standalone : AppDomainManager {
   public override void InitializeNewDomain(AppDomainSetup setup){
     string root=Environment.GetEnvironmentVariable("WH40_ROOT");
     if(String.IsNullOrEmpty(root)||String.IsNullOrEmpty(Environment.GetEnvironmentVariable("WH40_STUDY")))return;
     string expected=Path.GetFullPath(Path.Combine(root,"work","PS16")).TrimEnd('\\');
     if(!String.Equals(AppDomain.CurrentDomain.BaseDirectory.TrimEnd('\\'),expected,StringComparison.OrdinalIgnoreCase))return;
     AppDomain.CurrentDomain.AssemblyResolve+=(sender,args)=>{
       var n=new AssemblyName(args.Name).Name;
       return n=="UiInternalControls"||n=="DnApplicativeInfra" ?
         Assembly.LoadFrom(Path.Combine(@"C:\Program Files\Tecnomatix_16.0\eMPower",n+".dll")) : null;
     };
     Host.Arm();
   }
 }
}
