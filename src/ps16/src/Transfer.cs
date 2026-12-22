using System;
using System.Linq;
using System.Collections.Generic;

namespace Warehouse40 {
 // Coordinates in mm. P refers to the centre of the pallet bottom, not the CAD object origin.
 public struct P {
  public double X,Y,Z;
  public P(double x,double y,double z){X=x;Y=y;Z=z;}
  public static P operator +(P a,P b){return new P(a.X+b.X,a.Y+b.Y,a.Z+b.Z);}
  public static P operator -(P a,P b){return new P(a.X-b.X,a.Y-b.Y,a.Z-b.Z);}
  public static P operator *(P a,double m){return new P(a.X*m,a.Y*m,a.Z*m);}
  public double Length {get{return Math.Sqrt(X*X+Y*Y+Z*Z);}}
  public override string ToString(){return String.Format(System.Globalization.CultureInfo.InvariantCulture,"{0:0.#####},{1:0.#####},{2:0.#####}",X,Y,Z);}
 }
 public sealed class Frame {
  public int Id,Job,Kind,Slot,Step;
  public bool Running,Stopping,Grip,Release,Ex,Ey,Ez,F1,R1,F5,R5;
  public P Plc,Target,Axis;
  public int Belt(int n){return n==1?(F1?1:0)-(R1?1:0):(F5?1:0)-(R5?1:0);}
 }
 public interface IScene {
  string[] Names {get;}
  P Read(string tray);
  void Place(string tray,P where);
  void Parent(string tray,bool toTool);
  void Track(int belt,int direction,double mm);
  void Event(string action,string tray,string detail);
 }
 public sealed class Transfer {
  public static readonly P F1=new P(-202,-509.5,918),F5=new P(-1038,-515.5,918);
  public static P Shelf(int n){
   if(n<1||n>16)throw new ArgumentOutOfRangeException("n");
   return new P(-192-new[]{10.0,274.18,579.85,n==12?845.61:844.61}[(n-1)%4],-515.5,
                n==15?1072.13745:new[]{1462.6002,1330.41015,1199.9602,1069.9602}[(n-1)/4]);
  }
  public static P Joint(P center){return new P(-192-center.X,5,center.Z-907.498);}
  public static P Fork(P axis){return new P(-192-axis.X,-331.5-axis.Y,907.498+axis.Z);}
  public static P RealStation(int k,int n,bool source){
   if((k==2)==source)return new P(new[]{0.0,265.0,568.0,835.0}[(n-1)%4],5,new[]{545.0,415.9,285.0,154.0}[(n-1)/4]);
   return new P(k==1?835:0,5,0);
  }
  readonly IScene scene;
  readonly double[] distance=new double[6];
  readonly int[] prevDir=new int[6];
  readonly int[] belts={1,5};
  int frame,job,kind,slot,lastStep;
  double now,lastSeen=-1,clock=-1,since,approach=-1,forward,stageStart;
  bool picked,placed,blocked,stale,lowSeen,extended,frozen;
  P source,dest,origin,stageFrom,stageTo,haltOffset;
  string held,prepared,last,reason;
  public string Held{get{return held;}}
  public string LastTray{get{return last;}}
  public string State{get{return stale?"STALE":blocked?"CHECK":placed?"PLACED":held!=null?"CARRY":prepared!=null?"STAGE":"FREE";}}
  public string Fault{get{return reason;}}
  public Transfer(IScene world){scene=world;}
  static double Blend(double t){t=Math.Max(0,Math.Min(t,1));return t*t*(3-2*t);}
  static P Cross(P a,P b,double u,double rise){return a+(b-a)*u+new P(0,0,4*u*(1-u)*rise);}
  void Error(string message){
    if(!blocked){scene.Event("REJECT",held??prepared??"-",message);reason=message;}
    blocked=true;
  }
  string At(P p,string except=null){
    var trays=scene.Names.Where(n=>n!=except&&(scene.Read(n)-p).Length<=1.0).ToArray();
    if(trays.Length>1){Error("AMBIGUOUS "+p);return null;}
    return trays.SingleOrDefault();
  }
  bool Occupied(P p,string except){
    foreach(var n in scene.Names)if(n!=except){
      P dp=scene.Read(n)-p;
      if(Math.Abs(dp.X)<159.95 && Math.Abs(dp.Y)<159.95 && Math.Abs(dp.Z)<65)return true;
    }
    return false;
  }
  IEnumerable<string> On(int num){
    P p=num==1?F1:F5;
    return scene.Names.Where(n=>{
      P a=scene.Read(n);
      return n!=held&&n!=prepared&&Math.Abs(a.X-p.X)<1&&Math.Abs(a.Z-p.Z)<1&&a.Y>=-796.5&&a.Y<=p.Y+1;
    });
  }
  void Belts(Frame f,double dt){
    foreach(int i in belts){
      int v=f.Belt(i);
      if(prevDir[i]!=v)scene.Event("BELT","FF0"+i,v.ToString());
      prevDir[i]=v;
      double delta=dt*v*(i==1?-1:1)*115.0;
      distance[i]+=delta;
      scene.Track(i,v,distance[i]);
      if(v==0)continue;
      foreach(var n in On(i).ToArray()){
        P p=scene.Read(n);
        p.Y=Math.Max(-795.5,Math.Min((i==1?F1:F5).Y,p.Y+delta));
        if(!Occupied(p,n))scene.Place(n,p);
      }
    }
  }
  // Course-only replenishment between independent orders. No output or feedback to PLC.
  // Only moves a free tray from a conveyor, never a neighbouring shelf.
  void Stage(string part,P end){
    if(part==null||Occupied(end,part)){Error("NO_STAGE_SPACE");return;}
    stageFrom=scene.Read(part);stageTo=end;stageStart=now;prepared=part;
    scene.Event("STAGE_BEGIN",part,stageFrom+" -> "+end);
  }
  void StageTick(){
    if(prepared==null)return;
    double u=Blend((now-stageStart)/.78);
    scene.Place(prepared,Cross(stageFrom,stageTo,u,Math.Abs(stageFrom.X-stageTo.X)>100?92:32));
    if(u>=1){scene.Event("STAGE_END",prepared,scene.Read(prepared).ToString());prepared=null;}
  }
  void Begin(Frame f){
    job=f.Job;kind=f.Kind;slot=f.Slot;lastStep=f.Step;
    picked=placed=blocked=lowSeen=extended=false;reason=null;approach=-1;forward=0;
    source=kind==1?F5:Shelf(slot);dest=kind==1?Shelf(slot):F1;
    scene.Event("JOB","-",kind+" "+slot+" "+source+" -> "+dest);
    if(f.Step>2)return;
    if(kind==1 && At(F5)==null && f.Belt(1)==0 && f.Belt(5)==0){
      var part=On(1).FirstOrDefault(n=>n==last)??On(1).FirstOrDefault()??On(5).FirstOrDefault();
      if(part!=null)Stage(part,F5);
    }else if(kind==2&&Occupied(F1,null)&&f.Belt(1)==0){
      var part=On(1).OrderByDescending(n=>scene.Read(n).Y).FirstOrDefault();
      if(part!=null)Stage(part,new P(F1.X,-795.5,F1.Z));
    }
  }
  // Both reported PLC position and the PS joint readback must agree with this station.
  bool Aligned(Frame f,bool pick,double bottom,double top,bool full){
    P plc=RealStation(kind,slot,pick),ps=Joint(pick?source:dest);
    P a=f.Plc-plc,b=f.Axis-ps,t=f.Target-ps;
    if(!(Math.Abs(a.X)<=.51&&Math.Abs(t.X)<=.6&&Math.Abs(b.X)<=.65))return false;
    if(!(a.Z>=bottom-.51&&a.Z<=top+.51&&b.Z>=bottom-.65&&b.Z<=top+.65&&t.Z>=bottom-.6&&t.Z<=top+.6))return false;
    if(!(Math.Abs(f.Target.Y-f.Plc.Y)<.001))return false;
    if(full)return Math.Abs(a.Y)<=.201&&Math.Abs(b.Y)<=.06;
    return f.Axis.Y>=-.21&&f.Axis.Y<=5.21&&f.Plc.Y>=-.21&&f.Plc.Y<=5.21;
  }
  void Take(Frame f){
    if(f.Step!=3&&f.Step!=4)return;
    if(!f.Grip||f.Release||!Aligned(f,true,0,f.Step==4?15:0,true))return;
    if(!lowSeen&&f.Step==4&&f.Axis.Z-Joint(source).Z>3)return;
    string n=At(source);
    if(blocked)return;
    if(n==null){Error("NO_TRAY_AT_SOURCE");return;}
    if(Occupied(dest,n)){Error("DESTINATION_OCCUPIED");return;}
    if((kind==1&&f.Belt(5)!=0)||(kind==2&&f.Belt(1)!=0&&Occupied(dest,null)))return;
    origin=scene.Read(n);held=n;picked=true;since=now;
    scene.Parent(n,true);scene.Place(n,origin);
    scene.Event("GRIP",n,origin.ToString());
  }
  void Follow(Frame f){
    P load=Fork(f.Axis);
    if(frozen||blocked){scene.Place(held,load+haltOffset);return;}
    // Only the virtual material crosses the remaining distance to the rack.
    double u=Blend((now-since)/.34);
    if(f.Step>=5)u=1;
    if(f.Step==8||f.Step==9){
      if(Aligned(f,false,0,15,true)){
        extended=true;
        if(approach<0)approach=now;
      }
    }
    if(approach>=0)forward=Blend((now-approach)/.34);
    P where=Cross(origin,load,u,8);
    if(forward>0){
      P over=new P(dest.X,dest.Y,dest.Z+Math.Max(0,f.Axis.Z-Joint(dest).Z));
      where=Cross(load,over,forward,4);
    }
    scene.Place(held,where);
    haltOffset=where-load;
    if(!extended||!f.Release||f.Grip||!(f.Step==9||f.Step==10)||!Aligned(f,false,0,0,f.Step==9))return;
    if(Math.Abs(f.Plc.Z-RealStation(kind,slot,false).Z)>.201||Math.Abs(f.Axis.Z-Joint(dest).Z)>.32||forward<1)return;
    if(Occupied(dest,held)){Error("DESTINATION_CHANGED");return;}
    scene.Parent(held,false);scene.Place(held,dest);
    last=held;held=null;placed=true;
    scene.Event("RELEASE",last,scene.Read(last).ToString());
  }
  public void Tick(Frame f,double seconds){
    double dt=clock<0?0:Math.Max(0,Math.Min(.12,seconds-clock));clock=seconds;
    if(f.Id>0&&f.Id!=frame){lastSeen=seconds;frame=f.Id;}
    if(f.Id<=0||lastSeen<0||seconds-lastSeen>1.25){
      if(!stale){scene.Event("STALE","-","no live frame");foreach(int i in belts)scene.Track(i,0,distance[i]);}
      stale=true;return;
    }
    if(stale){dt=0;scene.Event("RESUME","-","frame "+f.Id);}stale=false;now+=dt;
    Belts(f,dt);
    if(!f.Running||f.Stopping||f.Job<=0||f.Slot<1||f.Slot>16||(f.Kind!=1&&f.Kind!=2)||f.Step<0||f.Step>13){
      if(held!=null){frozen=true;Error("STOP_WITH_LOAD");Follow(f);}
      else if(prepared!=null){scene.Place(prepared,stageFrom);prepared=null;Error("PREPARATION_ABORTED");}
      return;
    }
    if(f.Job!=job){
      if(held!=null||prepared!=null){Error("ORDER_CHANGED_DURING_TRANSFER");if(held!=null)Follow(f);return;}
      Begin(f);
    }
    if(f.Kind!=kind||f.Slot!=slot||f.Step<lastStep){Error("ORDER_OR_STEP_MISMATCH");}
    lastStep=f.Step;
    if(blocked){if(held!=null)Follow(f);return;}
    if(prepared!=null){StageTick();if(prepared!=null)return;}
    if(placed)return;
    if(!picked){
      if((f.Step==2||f.Step==3||f.Step==4)&&Aligned(f,true,0,0,false))lowSeen=true;
      Take(f);
      if(f.Step>4&&!picked)Error("MISSED_PICK");
    }
    if(held!=null){
      if(f.Step>10)Error("MISSED_DROP");
      Follow(f);
    }
  }
 }
}

