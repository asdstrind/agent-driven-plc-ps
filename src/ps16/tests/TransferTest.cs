using System;
using System.Collections.Generic;
using System.Linq;
using System.Globalization;
using System.IO;
using Warehouse40;
// Deterministic, isolated geometry tests. No IO to PLC, UA, PS or disk studies.
class Fixture : IScene {
 readonly Dictionary<string,P> xyz=new Dictionary<string,P>{{"YL_2",Transfer.Shelf(2)},{"CP_15",Transfer.Shelf(15)},{"YL_6",Transfer.Shelf(6)},{"CP_7",new P(-1038,-795.5,918)}};
 public string[] Names {get{return xyz.Keys.ToArray();}}
 public P Read(string n){return xyz[n];}
 public void Place(string n,P p){xyz[n]=p;}
 public string tool=null;
 public void Parent(string tray,bool toTool){Check(toTool?tool==null:tool==tray,"parent");tool=toTool?tray:null;}
 public int grips,drops,checks,faults;
 public double travel;
 public void Track(int i,int dir,double mm){if(i==5)travel=mm;}
 public void Event(string act,string tray,string msg){
   if(act=="GRIP")grips++;
   if(act=="RELEASE")drops++;
   if(act=="REJECT")faults++;
   if(act!="BELT")Console.WriteLine(act+"\t"+tray+"\t"+msg);
 }
 public static void Check(bool b,string text){if(!b)throw new InvalidOperationException(text);}
 static P Pos(string p){var a=p.Split(',').Select(double.Parse).ToArray();return new P(a[0],a[1],a[2]);}
 public static Frame Decode(string line){
   var a=line.Split('\t');
   return new Frame{Id=int.Parse(a[1]),Job=int.Parse(a[2]),Kind=int.Parse(a[3]),Slot=int.Parse(a[4]),Step=int.Parse(a[5]),Running=a[6]=="1",Stopping=a[7]=="1",Grip=a[8]=="1",Release=a[9]=="1",Plc=Pos(a[10]),Target=Pos(a[11]),Axis=Pos(a[12]),F1=a[13]=="1",R1=a[13]=="-1",F5=a[14]=="1",R5=a[14]=="-1"};
 }
 static int Main(string[] args){
   CultureInfo.CurrentCulture=CultureInfo.InvariantCulture;
   var w=new Fixture();var t=new Transfer(w);
   int j=0;double now=0;
   foreach(string line in File.ReadLines(args[0])){
     var f=Decode(line);now=double.Parse(line.Split('\t')[0]);
     t.Tick(f,now);Check(t.Fault==null,t.Fault+" "+line);
     Check(w.tool==t.Held,"world ownership");
     if(f.Step==6&&f.Running){Check(w.tool!=null&&(w.Read(w.tool)-Transfer.Fork(f.Axis)).Length<.00001,"offset");w.checks++;}
     if(f.Step==11&&f.Running&&f.Job!=j){
       j=f.Job;Check(w.tool==null&&w.grips==j&&w.drops==j,"one cycle per job");
       P dst=f.Kind==1?Transfer.Shelf(f.Slot):Transfer.F1;
       Check((w.Read(t.LastTray)-dst).Length<.001,"alignment");
       if(f.Slot==2)Check(t.LastTray=="YL_2","original S02");
       if(f.Slot==15)Check(t.LastTray=="CP_15","original S15");
       if(f.Slot==6)Check(t.LastTray=="YL_6","original S06");
     }
   }
   Check(j==32&&w.checks>32,"route totals");
   Console.WriteLine("ROUTES\t"+j+"\t"+w.checks);
   w=new Fixture();t=new Transfer(w);
   var x=new Frame{Id=10,F5=true};
   for(int i=0;i<9;i++){x.Id++;t.Tick(x,i*.1);}
   double p=w.travel;t.Tick(x,4.0);Check(t.State=="STALE"&&w.travel==p,"stale");
   x.Id++;x.R5=true;t.Tick(x,5);Check(w.travel==p,"conflict");
   x.Id++;x.F5=false;t.Tick(x,5.1);Check(w.travel<p,"reverse");
   for(int k=0;k<12;k++){
     w=new Fixture();t=new Transfer(w);
     x=new Frame{Id=10,Job=1,Kind=2,Slot=2,Step=3,Running=true,Grip=true,Plc=Transfer.RealStation(2,2,true),Axis=Transfer.Joint(Transfer.Shelf(2))};
     x.Target=x.Axis;
     switch(k){
       case 0:x.Slot=3;break;
       case 1:x.Step=8;break;
       case 2:x.Stopping=true;break;
       case 3:x.Running=false;break;
       case 4:x.Release=true;break;
       case 5:x.Axis.Y=4;break;
       case 6:x.Plc.X+=1;break;
       case 7:x.Target.Y=184;break;
       case 8:w.Place("CP_7",Transfer.F1);break;
       case 9:w.Place("CP_7",Transfer.Shelf(2));break;
       case 10:w.Place("YL_2",Transfer.Shelf(3));break;
       case 11:x.Job=0;break;
     }
     t.Tick(x,0);Check(w.tool==null&&w.grips==0,"wrong pick "+k);
   }
   w=new Fixture();t=new Transfer(w);
   x=new Frame{Id=10,Job=1,Kind=2,Slot=2,Step=3,Running=true,Grip=true,Plc=Transfer.RealStation(2,2,true),Axis=Transfer.Joint(Transfer.Shelf(2))};
   x.Target=x.Axis;t.Tick(x,0);Check(w.tool=="YL_2","pick");x.Stopping=true;t.Tick(x,.08);
   Check(t.Fault=="STOP_WITH_LOAD"&&w.tool=="YL_2"&&w.drops==0,"abort");
   x.Stopping=false;x.Job=2;t.Tick(x,.2);Check(w.grips==1&&w.drops==0,"order change");
   Console.WriteLine("PASS\t12 negative picks, stale frame, contradictory directions, reversal, abort, changed job");return 0;
 }
}

