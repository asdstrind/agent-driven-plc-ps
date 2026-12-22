using System;
using System.Collections.Generic;
using System.Linq;
using System.IO;
using System.Threading;
using Tecnomatix.Engineering;
using Tecnomatix.Engineering.Plc;
namespace Warehouse40 {
 public sealed partial class Model {
  Frame current;
  int pics,events;
  Transfer transfer;
  Readout panel;
  int lastView;
  TxViewerControl hidden;
  void CourseView(){Camera(new P(-610,-440,1100),new P(1810,2840,1650));}
  void PanelLayout(bool begin){
    try{
      var mgr=TxApplication.ViewersManager;
      if(begin){
        var v=mgr.ViewrsControl.FirstOrDefault(a=>a.IsOpen && (a.Title=="Simulation Panel"||a.Title=="仿真面板"||a.Name.Replace(" ","").IndexOf("SimulationPanel",StringComparison.OrdinalIgnoreCase)>=0));
        if(v!=null && mgr.IsViewerVisible(v) && mgr.ShowViewer(v,false)){hidden=v;L("PANEL_HIDE",v.Name);}
      }else if(hidden!=null){
        L("PANEL_RESTORE",hidden.Name,mgr.ShowViewer(hidden,true));
        hidden=null;
      }
    }catch(Exception e){L("LAYOUT_INFO",e.Message);}
  }
  void LiveView(Frame f){
    bool field=Host.Task=="labconnection";
    if(panel!=null)panel.ShowState(f,transfer,field);
    if(field)return;
    int lane=f.Running?0:f.Belt(1)!=0?1:f.Belt(5)!=0?5:0;
    if(lane==0&&!f.Running&&lastView!=0&&f.Axis.X<=10.01&&f.Axis.Z<10.51)return;
    if(lane==lastView)return;
    lastView=lane;
    if(lane==0)CourseView();
    else Camera(new P(lane==1?-202:-1037,-664,940),new P(lane==1?1220:-1220,-930,702));
  }
  HashSet<string> snapshots=new HashSet<string>();
  int Number(string k){return signals[k].Value.DIntValue;}
  double Real(string k){return signals[k].Value.RealValue;}
  bool Bool(string k){return signals[k].Value.BooleanValue;}
  P Vector(string k){return new P(Real(k+"X"),Real(k+"Y"),Real(k+"Z"));}
  Frame Sample(){
    return new Frame{Id=Number("FrameId"),Job=Number("JobId"),Slot=Number("JobSlot"),Kind=Number("JobKind"),Step=Number("StepNo"),
      Running=Bool("AutoRunning"),Stopping=Bool("AutoStopping"),Grip=Bool("duiduoji_ToGrip"),Release=Bool("duiduoji_ToRelease"),
      F1=Bool("FF01Fwd"),R1=Bool("FF01Rev"),F5=Bool("FF05Fwd"),R5=Bool("FF05Rev"),
      Ex=Bool("EnableX"),Ey=Bool("EnableY"),Ez=Bool("EnableZ"),Plc=Vector("PlcPos"),Target=Vector("TargetPos"),
      Axis=new P(joint[0].CurrentValue,joint[2].CurrentValue,joint[1].CurrentValue)};
  }
  public void Event(string action,string name,string msg){
    events++;var f=current;
    L("EVENT",sw.ElapsedMilliseconds,D(player.CurrentTime),f.Id,f.Job,f.Kind,f.Slot,f.Step,action,name,msg,f.Axis,f.Plc);
  }
  void Picture(string k,P focus,P eye){
    if(!snapshots.Add(k))return;
    Shot(k,focus,eye);pics++;
  }
  void Watch(Frame f){
    if(f.Id<=0)return;
    if(!f.Running){
      if(f.Belt(1)!=0||f.Belt(5)!=0){
        string k="belts_"+(f.Belt(1)+1)+(f.Belt(5)+1);
        var lane=f.Belt(1)!=0?1:5;
        Picture(k,new P(lane==1?-202:-1037,-664,940),new P(lane==1?1220:-1220,-930,702));
      }else if(f.Job==0&&Math.Abs(f.Axis.Y-5)<.05&&f.Axis.Z>20)
        Picture("manual5",new P(-355,-351,1020),new P(852,1090,810));
      return;
    }
    if(f.Slot!=2&&f.Slot!=15)return;
    var name="S"+f.Slot.ToString("D2")+(f.Kind==1?"_in":"_out");
    if(transfer.Held!=null&&f.Step==5&&Math.Abs(f.Axis.Y)<.10)
      Picture(name+"_fork",Read(transfer.Held),new P(760,1140,802));
    if(transfer.Held!=null&&f.Step==7)
      Picture(name+"_travel",new P(-617,-414,1150),new P(2010,3040,1910));
    if(transfer.State=="PLACED"&&f.Step>=10)
      Picture(name+"_placed",Read(transfer.LastTray),new P(1020,1410,860));
  }
  string Note(Frame f,double chipsError){
    return string.Join("\t",f.Id,f.Job,f.Kind,f.Slot,f.Step,f.Running,f.Stopping,f.Grip,f.Release,
             f.Ex,f.Ey,f.Ez,f.Belt(1),f.Belt(5),f.Plc,f.Target,f.Axis,Vector("ActualPos"),Bool("PS_Y5"),
             transfer.State,transfer.Held??"-",transfer.LastTray??"-",D(chipsError),
             String.Join("\t",trays.Select(n=>Read(n)+"\t"+ID(cargo[n].AttachmentParent))),
             StripeCenter(1,0),StripeCenter(5,0),Pt(fork.TCPF));
  }
  public void Run(bool interactive){
    L("MODE",doc.PlatformGlobalServicesProvider.IsLineSimulationMode,player.IsLineSimulation,player.IsSimulationRunning());
    Require(doc.PlatformGlobalServicesProvider.IsLineSimulationMode&&!player.IsSimulationRunning(),"expected stopped Line Simulation Mode");
    transfer=new Transfer(this);player.TimeInterval=.05;
    MakeMarks();
    if(interactive){
      if(Host.Task=="lesson")PanelLayout(true);
      CourseView();
      try{panel=new Readout(Host.Task=="labconnection");}catch(Exception e){L("PANEL_INFO",e.Message);}
    }
    bool capture=Host.Task=="demo"||Host.Task=="run";
    if(capture)Picture("initial",new P(-613,-435,960),new P(2680,4200,2450));
    string finish=Path.Combine(Host.Output,"complete"),cancel=Path.Combine(Host.Output,"stop");
    Exception err=null;int ticks=0;long last=-1,limit=0;
    long.TryParse(Environment.GetEnvironmentVariable("WH40_LIMIT"),out limit);
    bool ok=false;
    L("COLUMNS","wall_ms","PS_time","frame","job","kind","slot","step","running","stopping","grip","release","enableX","enableY","enableZ","FF01","FF05","plc_xyz","target_j1_j3_j2","read_j1_j3_j2","sensor_xyz","ps_y5","state","held","last","chip_error","YL_2","parent2","YL_6","parent6","CP_15","parent15","CP_7","parent7","marker1","marker5","tcp");
    TxSimulationPlayer_TimeIntervalReachedEventHandler tick=(sender,args)=>{
      try{
        long ms=sw.ElapsedMilliseconds;
        int before=events;
        if(ticks==0){
          L("PLAYER",player.IsLineSimulation,player.IsSimulationRunning(),D(player.TimeInterval));
          Require(player.IsLineSimulation&&player.IsSimulationRunning(),"Line Simulation inactive");
        }
        current=Sample();ticks++;
        transfer.Tick(current,ms*.001);
        if(ms-last>=55||last<0||before!=events){
          double error=BlocksError();
          Require(error<.03,"nine-block misalignment "+D(error));
          L("LIVE",ms,D(player.CurrentTime),Note(current,error));last=ms;
          if(interactive)LiveView(current);
          if(capture)Watch(current);
        }
        if(ticks%8==0){
          if(File.Exists(cancel))throw new OperationCanceledException("local test stopped");
          if(!interactive&&limit>0&&ms>limit*1000)throw new TimeoutException("external input timeout");
          if(File.Exists(finish)){
            ok=true;if(capture)Picture("final",new P(-613,-435,960),new P(2680,4200,2450));
            L("FINISH",ms,ticks,events,pics,current.Job,transfer.State,transfer.Fault);
            player.Pause();return;
          }
        }
        Thread.Sleep(5);
      }catch(Exception e){err=e;player.Pause();}
    };
    player.TimeIntervalReached+=tick;
    try{sw.Restart();player.Play();}
    finally{
      player.TimeIntervalReached-=tick;
      if(panel!=null)panel.End(ok);
      if(interactive)PanelLayout(false);
    }
    if(err!=null)throw err;
    L("PAUSED",ticks,sw.ElapsedMilliseconds,player.CurrentTime,ok);
    if(!interactive)Require(ok&&ticks>=8,"not a completed external run");
    if(!interactive || (Host.Task=="lesson" && ok)){
      player.Stop();player.ResetToDefaultSetting();
      L("STOPPED",player.IsSimulationRunning(),D(player.CurrentTime));
      // Restore a local demonstration to its saved pose. Never reload a field session here.
      bool clean=new EngineeringInternalExtension.TxDocumentEx().LoadStudyFromFile(Host.PathName,
        EngineeringInternalExtension.TxFileFormatEx.Psz,EngineeringInternalExtension.TxStudyImportModeEx.RobcadMode);
      L("RETURN_STANDARD",clean,TxApplication.ActiveDocument.PlatformGlobalServicesProvider.IsLineSimulationMode);
      Require(clean&&!TxApplication.ActiveDocument.PlatformGlobalServicesProvider.IsLineSimulationMode,"standard study reopen failed");
    }
  }
 }
}
