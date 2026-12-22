using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.Drawing.Imaging;
using System.Linq;
using System.IO;
using System.Globalization;
using System.Text;
using System.Web.Script.Serialization;
using Tecnomatix.Engineering;
using Tecnomatix.Engineering.Plc;
using EngineeringInternalExtension;
using Op=Tecnomatix.Engineering.Plc.TxPlcExpressionOperator;
namespace Warehouse40 {
 public sealed class Pin {
   public string name{get;set;}
   public string type{get;set;}
   public bool writable{get;set;}
 }
 public sealed partial class Model : IScene {
  internal const string Local="WarehouseStage191UacLab",Field="Warehouse40_PLC";
  static readonly string[] trays={"YL_2","YL_6","CP_15","CP_7"};
  static readonly string[] letters={"X","Y","Z"};
  static string[] passive={"XPZN-ST01","XPZN-ST05","Gripper_ST01","Gripper_ST05","Gripper_duiduoji","FF01","FF05"};
  readonly TxDocument doc;
  readonly TxRobot robot;
  readonly TxGripper fork;
  readonly TxSimulationPlayer player;
  readonly TxJoint[] joint;
  readonly ITxLocatableObject[] parts;
  readonly Dictionary<string,TxPlcSignalBase> signals;
  readonly Pin[] pins;
  readonly Dictionary<string,ITxLocatableObject> cargo=new Dictionary<string,ITxLocatableObject>(),skid=new Dictionary<string,ITxLocatableObject>();
  readonly ITxLocatableObject baseParent;
  readonly TxComponent[] chips;
  readonly P[] offsets;
  readonly Stopwatch sw=Stopwatch.StartNew();
  static void Require(bool good,string desc){if(!good)throw new InvalidOperationException(desc);}
  static string ID(ITxObject o){return o==null?"-":o.Id.ToString();}
  static string Label(ITxObject o){return o==null?"-":o.Name;}
  static string Vec(TxVector v){return D(v.X)+","+D(v.Y)+","+D(v.Z);}
  // Measured again after PSZ reopen. Layout comparisons use the physical objects, not the project filename.
  public void Geometry(){
    foreach(var o in parts){
      var loc=o.AbsoluteLocation;
      string lo="",hi="";
      if(!(o is TxFrame)&&!(o is TxPoint)){
        var group=new TxObjectList();group.Add(o);
        var box=new TxBoundingBoxCalculator(group).CalculateBoundingBox();
        if(box.Lower.X<=box.Higher.X){lo=Vec(box.Lower);hi=Vec(box.Higher);}
      }
      L("OBJ",ID(o),o.Name,o.GetType().Name,ID(o.Collection),Label(o.Collection),ID(o.AttachmentParent),Label(o.AttachmentParent),Vec(loc.Translation),Vec(loc.RotationRPY_XYZ),lo,hi);
    }
  }
  static P Pt(TxVector v){return new P(v.X,v.Y,v.Z);}
  static P Pt(ITxLocatableObject o){return Pt(o.AbsoluteLocation.Translation);}
  static TxVector V(P p){return new TxVector(p.X,p.Y,p.Z);}
  static string D(double i){return i.ToString("0.######",CultureInfo.InvariantCulture);}
  static void L(params object[] line){Host.Log(line);}
  static ITxLocatableObject[] Children(ITxObjectCollection c){return c.GetAllDescendants(new TxTypeFilter(typeof(ITxLocatableObject))).OfType<ITxLocatableObject>().ToArray();}
  ITxLocatableObject Object(string n){return parts.Single(p=>p.Name==n);}
  public Model(){
    doc=TxApplication.ActiveDocument;player=doc.SimulationPlayer;
    Require(TxApplication.PlatformType.ToString()=="Offline","PS16 Standalone required");
    parts=Children(doc.PhysicalRoot);
    robot=parts.OfType<TxRobot>().Single(z=>z.Name=="duiduoji");
    fork=parts.OfType<TxGripper>().Single(z=>z.Name=="Gripper_duiduoji");
    joint=robot.DrivingJoints.OfType<TxJoint>().ToArray();
    Require(joint.Length==3&&string.Join(",",joint.Select(q=>q.Name))=="j1,j2,j3","joint order");
    signals=doc.PlcProgramRootOrNull.CurrentPlcProgramOrNull.GetSignals(new TxTypeFilter(typeof(ITxPlcSignal))).OfType<TxPlcSignalBase>().ToDictionary(s=>s.Name.Trim('"'));
    pins=new JavaScriptSerializer().Deserialize<Pin[]>(File.ReadAllText(Path.Combine(Host.Root,"lab","nodes.json"),Encoding.UTF8));
    Require(pins.Length==26&&string.Join(",",pins.Where(q=>q.writable).Select(q=>q.name).OrderBy(v=>v))=="ActualPosX,ActualPosY,ActualPosZ,PS_Y5","unexpected mapping");
    foreach(string n in trays){cargo[n]=Object(n);skid[n]=Children((ITxObjectCollection)cargo[n]).Single(v=>v.Name=="conveyingFrame");}
    baseParent=cargo["YL_2"].AttachmentParent;
    chips=parts.OfType<TxComponent>().Where(z=>ID(z.AttachmentParent)==ID(cargo["YL_2"])).ToArray();
    Require(chips.Length==9,"expected nine material blocks");
    offsets=chips.Select(z=>Pt(z)-Pt(cargo["YL_2"])).ToArray();
    L("STUDY",doc.FinalDestination,parts.Length,signals.Count,player.IsLineSimulation,ID(baseParent),ID(fork.TCPF));
  }
  public void CheckInitial(){
    Require(!player.IsSimulationRunning(),"study is playing");
    P[] start={Transfer.Shelf(2),Transfer.Shelf(6),Transfer.Shelf(15),new P(-1038,-795.5,918)};
    for(int i=0;i<trays.Length;i++){
      string n=trays[i];double err=(Read(n)-start[i]).Length;
      L("INITIAL",n,ID(cargo[n]),Read(n),D(err),ID(cargo[n].AttachmentParent));
      Require(err<.02&&ID(cargo[n].AttachmentParent)==ID(baseParent),"not at initial pose "+n);
    }
    for(int i=0;i<chips.Length;i++)L("CHIP",chips[i].Name,ID(chips[i]),ID(chips[i].AttachmentParent),offsets[i]);
    for(int i=1;i<=16;i++)L("SLOT",i,Transfer.Shelf(i),Transfer.Joint(Transfer.Shelf(i)));
    foreach(var m in robot.LogicBehavior.Actions.OfType<TxPlcLogicBehaviorMoveJointToValueAction>())
      L("AXIS",m.Joint.Name,m.Expression,m.ValueExpression,m.TargetVelocityExpression,m.AccelerationExpression);
    foreach(var p in robot.LogicBehavior.Parameters.OfType<TxPlcLogicBehaviorJointDistanceSensorParameter>())
      L("SENSOR",p.Name,p.SensorData.Joint.Name);
  }
  double BlocksError(){
    double error=0;
    for(int i=0;i<chips.Length;i++){
      if(ID(chips[i].AttachmentParent)!=ID(cargo["YL_2"]))throw new InvalidOperationException("loose chip");
      error=Math.Max(error,(Pt(chips[i])-Pt(cargo["YL_2"])-offsets[i]).Length);
    }
    return error;
  }
  public string[] Names {get{return trays;}}
  public P Read(string n){return Pt(skid[n])-new P(0,0,n=="YL_6"?2.5:0);}
  void Shift(ITxLocatableObject o,P move){
    if(move.Length<.00001)return;
    var x=new TxTransformation(o.AbsoluteLocation);x.Translation+=V(move);o.AbsoluteLocation=x;
  }
  public void Place(string n,P p){Shift(cargo[n],p-Read(n));}
  public void Parent(string n,bool take){
    ITxLocatableObject root=take?fork.TCPF:baseParent;
    P where=Read(n);
    if(ID(cargo[n].AttachmentParent)!=ID(root))cargo[n].AttachTo(root);
    Require(ID(cargo[n].AttachmentParent)==ID(root),"attachment failed "+n);
    Place(n,where);
    L("ATTACH",n,ID(cargo[n]),root.Name,ID(root),Read(n));
  }
  static TxPlcExpression E(params object[] a){
    var b=new TxPlcExpressionBuilder();
    foreach(object t in a){
      if(t is Op)b.Add((Op)t);
      else if(t is ITxPlcLogicBehaviorEntry)b.Add((ITxPlcLogicBehaviorEntry)t);
      else if(t is ITxPlcLogicBehaviorParameter)b.Add((ITxPlcLogicBehaviorParameter)t);
      else if(t is int)b.Add(TxPlcSignalDataType.DInt,new TxPlcValue{DIntValue=(int)t});
      else b.Add(TxPlcSignalDataType.Real,new TxPlcValue{RealValue=Convert.ToSingle(t)});
    }
    return b.Expression;
  }
  void Camera(P focus,P eye){
    TxGraphicViewer.ShowNavigationCube=false;TxGraphicViewer.ShowNavigationFrame=false;
    TxApplication.ViewersManager.GraphicViewer.CurrentCamera=new TxCamera(V(focus),V(focus+eye),new TxVector(0,0,1));
  }
  void Overview(){Camera(new P(-613,-435,960),new P(2680,4200,2450));}
  void Shot(string label,P focus,P eye){
    string path=Path.Combine(Host.Output,label+".png");if(File.Exists(path))return;
    Camera(focus,eye);
    using(var bitmap=TxApplication.ViewersManager.GraphicViewer.GetImage(new Size(1600,900),true))
        bitmap.Save(path,ImageFormat.Png);
    L("PICTURE",label,D(player.CurrentTime));Overview();
  }
 }
}

