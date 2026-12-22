using System;
using System.Linq;
using System.IO;
using System.Diagnostics;
using System.Windows.Forms;
using System.Text;
using System.Globalization;
using Tecnomatix.Engineering;
using EngineeringInternalExtension;
namespace Warehouse40 {
 // PS16 DotNetCommand. Opt-in for this one local workspace and an exact PSZ.
 public sealed class Stage40Command : TxButtonCommand {
  public override string Name {get{return "Stage40 Warehouse";}}
  public override string Category {get{return "Warehouse";}}
  public override bool Expose {get{return true;}}
  public override string Identifier {get{return "Warehouse40.Model";}}
  public override bool Connect(){Host.Arm();return true;}
  public override void Disconnect(){Host.Disarm();}
  public override void Execute(object parameter){Host.Arm();}
 }
 internal static class Host {
  static Timer timer;
  public static string Root,Output,Task,PathName;
  static string log;
  static bool activated;
  internal static void Log(params object[] row){
    string s=String.Join("\t",row.Select(o=>(Convert.ToString(o,CultureInfo.InvariantCulture)??"").Replace("\r"," ").Replace("\n"," ")));
    File.AppendAllText(log,s+Environment.NewLine,new UTF8Encoding(false));
  }
  internal static void Arm(){
    if(activated||timer!=null)return;
    Root=Environment.GetEnvironmentVariable("WH40_ROOT");Output=Environment.GetEnvironmentVariable("WH40_OUT");
    Task=Environment.GetEnvironmentVariable("WH40_TASK");PathName=Environment.GetEnvironmentVariable("WH40_STUDY");
    if(string.IsNullOrEmpty(Root)||string.IsNullOrEmpty(Output)||string.IsNullOrEmpty(PathName)||!Directory.Exists(Output))return;
    if(!new[]{"local","field","inspect","inspectField","demo","run","lesson","labconnection"}.Contains(Task))return;
    log=Path.Combine(Output,"ps.tsv");if(File.Exists(log))return;
    Log("COMMAND",Process.GetCurrentProcess().Id,DateTime.Now.ToString("O"),Task,PathName);
    timer=new Timer{Interval=1200};timer.Tick+=OnTick;timer.Start();
  }
  public static void Disarm(){if(timer!=null){timer.Stop();timer.Dispose();timer=null;}}
  static void OnTick(object sender,EventArgs a){
    TxDocument d;
    try{d=TxApplication.ActiveDocument;}catch(InvalidOperationException){return;}
    if(d==null||!String.Equals(d.FinalDestination,PathName,StringComparison.OrdinalIgnoreCase))return;
    activated=true;Disarm();
    bool interactive=Task=="lesson"||Task=="labconnection";
    try{
      if(TxApplication.PlatformType.ToString()!="Offline")throw new InvalidOperationException("requires PS16 Offline");
      bool field=Task=="field"||Task=="inspectField"||Task=="labconnection";
      string channel=field?Model.Field:Model.Local;
      var m=new Model();
      if(Task=="local"||Task=="field"){
        m.Geometry();
        m.Configure(channel,Path.Combine(Output,field?"Warehouse40_PLC.psz":"Warehouse40.psz"));
      }else{
        m.CheckInitial();m.Validate(channel);
        if(Task=="inspect"||Task=="inspectField")m.Geometry();
        if(Task=="run"||Task=="demo"||interactive){
          if(field && Environment.GetEnvironmentVariable("WH40_LAB_APPROVED")!="1")throw new InvalidOperationException("manual field activation only");
          if(!new TxDocumentEx().LoadStudyFromFile(PathName,TxFileFormatEx.Psz,TxStudyImportModeEx.LineSimulationMode))throw new InvalidOperationException("Line Simulation Mode could not start");
          m=new Model();m.CheckInitial();m.Validate(channel);
          m.Run(interactive);
        }
      }
      Log("DONE",DateTime.Now.ToString("O"));
    }catch(Exception e){Log("FAIL",e);if(interactive)MessageBox.Show(e.Message,"Stage40",MessageBoxButtons.OK,MessageBoxIcon.Warning);}
    if(!interactive)Application.Exit();
  }
 }
}
