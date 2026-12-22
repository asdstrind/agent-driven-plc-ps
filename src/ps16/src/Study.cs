using System;
using System.Linq;
using System.Collections.Generic;
using System.IO;
using Tecnomatix.Engineering;
using Tecnomatix.Engineering.Plc;
using EngineeringInternalExtension;
using Op=Tecnomatix.Engineering.Plc.TxPlcExpressionOperator;
namespace Warehouse40 {
 public sealed partial class Model {
  // Thin high-contrast transverse bands on the belt surface also show travel when empty.
  static string Marker(int lane,int i){return "S40_FF0"+lane+"_mark"+i;}
  readonly ITxLocatableObject[,] markers=new ITxLocatableObject[6,4];
  readonly P[,] markerOffset=new P[6,4];
  P StripeCenter(int lane,int i){return Pt(markers[lane,i])+markerOffset[lane,i];}
  static P MarkPosition(int lane,int i,double delta){
    double m=(delta+i*91.0)%364.0;if(m<0)m+=364.0;
    return new P(lane==1?-202:-1037,-837+m,918.10);
  }
  static TxTransformation At(P p){return new TxTransformation(V(p),TxTransformation.TxTransformationType.Translate);}
  void MakeMarks(){
    foreach(int i in new[]{1,5})for(int n=0;n<4;n++){
      var m=doc.PhysicalRoot.CreateLocalComponent(new TxLocalComponentCreationData(Marker(i,n)));
      var stripe=new TxBoxCreationData("Stripe",At(new P(0,0,0)),new TxVector(136,18,.16));
      stripe.SetAsPersistent();
      var box=((ITxGeometryCreation)m).CreateSolidBox(stripe);
      ((ITxDisplayableObject)box).Color=i==1?new TxColor(24,65,168):new TxColor(9,108,75);
      m.AbsoluteLocation=At(MarkPosition(i,n,0));
      markers[i,n]=m;
      var objs=new TxObjectList();objs.Add(m);
      var bounds=new TxBoundingBoxCalculator(objs).CalculateBoundingBox();
      var size=Pt(bounds.Higher)-Pt(bounds.Lower);
      Require(Math.Abs(size.X-136)<.03&&Math.Abs(size.Y-18)<.03,"direction stripe missing");
      markerOffset[i,n]=(Pt(bounds.Lower)+Pt(bounds.Higher))*.5-Pt(m);
      Shift(m,MarkPosition(i,n,0)-StripeCenter(i,n));
      var actual=new TxBoundingBoxCalculator(objs).CalculateBoundingBox();
      Require(((Pt(actual.Lower)+Pt(actual.Higher))*.5-MarkPosition(i,n,0)).Length<.03,"direction stripe alignment");
      L("MARK",m.Name,StripeCenter(i,n),Vec(actual.Lower),Vec(actual.Higher));
    }
  }
  public void Track(int lane,int dir,double delta){
    for(int i=0;i<4;i++){
      var m=markers[lane,i];if(m==null)continue;
      P pos=MarkPosition(lane,i,delta);
      Shift(m,pos-StripeCenter(lane,i));
    }
  }
  public void Configure(string channel,string file){
    Require(channel==Local||channel==Field,"invalid channel");
    Require(!player.IsLineSimulation&&signals.Count==22&&signals.Values.All(s=>!s.Active&&string.IsNullOrWhiteSpace(s.ExternalConnection)),"only on unbound Base");
    CheckInitial();
    var program=doc.PlcProgramRootOrNull.CurrentPlcProgramOrNull;
    var logic=robot.LogicBehavior;
    foreach(var a in passive){
      var lb=((ITxPlcLogicResource)Object(a)).LogicBehavior;
      lb.IsSimulated=false;
      Require(!lb.IsSimulated,"passive not saved "+a);
      L("PASSIVE",a,lb.IsSimulated);
    }
    // Break the old one-direction and grip connections. Mechanical stop devices are left in place.
    foreach(string n in new[]{"FF01","FF05","Gripper_duiduoji"}){
      var lb=((ITxPlcLogicResource)Object(n)).LogicBehavior;
      foreach(var input in lb.Entries)foreach(var s in input.ConnectedSignals.ToArray())input.DisconnectSignal(s);
    }
    foreach(var p in pins){
      TxPlcSignalBase s;
      var type=(TxPlcSignalDataType)Enum.Parse(typeof(TxPlcSignalDataType),p.type);
      string name="\""+p.name+"\"";
      if(!signals.TryGetValue(p.name,out s)){
        s=p.writable?(TxPlcSignalBase)program.CreatePlcInputSignal(new TxPlcInputSignalCreationData(name){DataType=type}):
           (TxPlcSignalBase)program.CreatePlcOutputSignal(new TxPlcOutputSignalCreationData(name){DataType=type});
        signals.Add(p.name,s);
      }
      Require(s.Name==name&&s.DataType==type&&p.writable==(s is TxPlcInputSignal),name+" declaration");
      if(!p.writable&&!logic.Entries.Any(z=>z.ConnectedSignals.Contains(s))){
        var hw=(TxPlcHardwareType)Enum.Parse(typeof(TxPlcHardwareType),p.type);
        var e=logic.CreateEntry(new TxPlcLogicBehaviorEntryCreationData("S40_"+p.name){HardwareType=hw});
        e.ConnectSignal(s);
      }
    }
    var y=logic.Parameters.OfType<TxPlcLogicBehaviorJointDistanceSensorParameter>().Single(v=>v.Name=="jds_parameterY");
    var report=logic.CreateExit(new TxPlcLogicBehaviorExitCreationData("Fork5",E(y,Op.IsBiggerThan,4.8,Op.And,y,Op.IsSmallerThan,5.2)){HardwareType=TxPlcHardwareType.Bool});
    report.ConnectSignal(signals["PS_Y5"]);
    var frame=logic.Entries.Single(x=>x.Name=="S40_FrameId");
    foreach(var move in logic.Actions.OfType<TxPlcLogicBehaviorMoveJointToValueAction>()){
      string axis=move.Joint.Name=="j1"?"X":move.Joint.Name=="j2"?"Z":"Y";
      var v=logic.Entries.Single(x=>x.Name=="E"+axis+"1");
      // Use measured position while decelerating or disabled. Keep the model stroke guard.
      double lim=axis=="X"?846.0:axis=="Z"?570.103027:184.0;
      move.Expression=E(frame,Op.IsBiggerThan,0,Op.And,Op.Not,Op.LeftParenthesis,v,Op.IsSmallerThan,-.001,Op.Or,v,Op.IsBiggerThan,lim+.001,Op.RightParenthesis);
      // These are only the PS tracking limits, not speeds sent to a physical axis.
      move.TargetVelocityExpression=E(axis=="Y"?48.0:350.0);
      move.AccelerationExpression=E(axis=="Y"?480.0:3200.0);
      move.DecelerationExpression=E(axis=="Y"?480.0:3200.0);
      L("DRIVE",axis,move.Expression,move.ValueExpression,move.TargetVelocityExpression,move.AccelerationExpression,move.DecelerationExpression);
    }
    var st=(TxLocalStorage)((ITxStorable)robot).StorageObject;
    L("LIBRARY",robot.Name,st.SaveComponent());
    // PS16 does not persist unregistered local parts in PSZ. Create these on entry to Line Simulation.
    foreach(var p in pins){var s=signals[p.name];s.ExternalConnection=channel;s.Active=true;}
    Validate(channel);
    foreach(var f in parts.OfType<TxFrame>())f.Blank();
    foreach(var f in parts.OfType<TxPoint>())f.Blank();
    TxApplication.ActiveSelection.SetItems(new TxObjectList());Overview();
    Require(!File.Exists(file)&&Path.GetDirectoryName(file)==Host.Output,"new PSZ required");
    Require(new TxDocumentEx().SaveStudyToFile(file,TxFileFormatEx.Psz,TxExportStudyAttributesMode.AllAttributes,false),"PSZ save failed");
    L("SAVE",file,new FileInfo(file).Length);
  }
  public void Validate(string channel){
    Require(signals.Values.Count(s=>s.Active)==26,"active signal count");
    var lb=robot.LogicBehavior;
    Require(lb.IsSimulated&&lb.Actions.OfType<TxPlcLogicBehaviorMoveJointToValueAction>().Count()==3,"axis driver");
    foreach(var p in pins){
      var q=signals[p.name];int b,bit;q.Address.GetAddress(out b,out bit);
      bool linked=p.writable?lb.Exits.Any(x=>x.ConnectedSignals.Contains(q)):lb.Entries.Any(x=>x.ConnectedSignals.Contains(q));
      L("SIGNAL",q.Name,q.DataType,q.Active,q.ExternalConnection,b,bit,p.writable,linked);
      Require(linked&&q.Name=="\""+p.name+"\""&&q.DataType.ToString()==p.type&&q.Active&&q.ExternalConnection==channel&&b==-1&&bit==-1&&p.writable==(q is TxPlcInputSignal),"signal failed "+p.name);
    }
    foreach(var a in passive){
      bool active=((ITxPlcLogicResource)Object(a)).LogicBehavior.IsSimulated;
      L("DISABLED",a,!active);Require(!active,"legacy behavior active "+a);
    }
    Require(!parts.Any(p=>p.Name.StartsWith("S40_FF0")),"dynamic stripe already present");
    foreach(var m in lb.Actions.OfType<TxPlcLogicBehaviorMoveJointToValueAction>())Require(m.Expression.ToString().Contains("S40_FrameId"),"old logic "+m.Name);
  }
 }
}

