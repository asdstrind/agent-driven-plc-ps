using System;
using System.Diagnostics;
using System.Globalization;
using System.Drawing;
using System.Windows.Forms;
using Tecnomatix.Engineering;

namespace Warehouse40 {
 // Read-only course readout. There is no command or write path in this window.
 internal sealed class Readout : Form {
  sealed class OwnerWindow : IWin32Window {
    public IntPtr Handle {get;set;}
  }
  static readonly string[] stages={"工单已受理","到取料列","对准取料高度","伸叉取料","抬升","带盘缩叉","到目标列","到放料高位","伸叉对位","下降放料","空叉缩回","X 返回","Z 返回","本单完成"};
  readonly Color ink=Color.FromArgb(235,243,249),pale=Color.FromArgb(171,193,211),green=Color.FromArgb(90,228,188),amber=Color.FromArgb(251,197,96);
  Label signal,order,action,pos,axes,belts,load,source;
  float scale=1F;
  int Px(int logical){return (int)Math.Round(logical*scale);}
  internal Readout(bool field){
    Text="Stage40  |  智能仓储";
    Font=new Font("Microsoft YaHei UI",9F);AutoScaleMode=AutoScaleMode.None;
    BackColor=Color.FromArgb(21,39,55);
    FormBorderStyle=FormBorderStyle.FixedToolWindow;ShowInTaskbar=false;
    StartPosition=FormStartPosition.Manual;
    using(var g=CreateGraphics())scale=Math.Max(1F,g.DpiX/96F);
    ClientSize=new Size(Px(332),Px(285));
    var parent=new OwnerWindow{Handle=Process.GetCurrentProcess().MainWindowHandle};
    Rectangle area=Screen.FromHandle(parent.Handle).WorkingArea;
    Location=new Point(area.Left+Px(18),area.Top+Math.Max(Px(36),area.Height-ClientSize.Height-Px(90)));
    signal=Line(0,31,9F,green,true);
    signal.BackColor=Color.FromArgb(29,56,74);
    order=Line(34,38,13F,ink,true);
    action=Line(72,27,10F,green,false);
    source=Line(107,23,9F,pale,false);
    pos=Line(131,28,10F,ink,true);
    axes=Line(163,25,9F,pale,false);
    belts=Line(202,27,10F,ink,true);
    load=Line(233,33,9F,green,false);
    signal.Text=field?"实验室外控  /  等待连接":"本机回环  /  等待连接";
    source.Text=field?"PLC 实际位置    /    mm":"回环模拟实位    /    mm";
    if(parent.Handle!=IntPtr.Zero)Show(parent);else Show();
    Host.Log("PANEL",scale,ClientSize.Width,ClientSize.Height);
  }
  Label Line(int y,int height,float pt,Color color,bool bold){
    var ctrl=new Label{Location=new Point(0,Px(y)),Size=new Size(ClientSize.Width,Px(height)),Padding=new Padding(Px(14),0,Px(8),0),
      Font=new Font("Microsoft YaHei UI",pt*scale*4F/3F,bold?FontStyle.Bold:FontStyle.Regular,GraphicsUnit.Pixel),TextAlign=ContentAlignment.MiddleLeft,
      ForeColor=color,AutoEllipsis=true};
    Controls.Add(ctrl);return ctrl;
  }
  static string Belt(int n){return n>0?"正转":n<0?"反转":"停止";}
  static string AxisStatus(bool b){return b?"开":"关";}
  static void SetText(Label l,string text){if(l.Text!=text)l.Text=text;}
  public void ShowState(Frame f,Transfer t,bool field){
    if(IsDisposed)return;
    bool good=f.Id>0&&t.State!="STALE";
    signal.ForeColor=good?green:amber;
    SetText(signal,(field?"实验室外控":"本机回环")+"    /    "+(good?"OPC UA   ·   帧 "+f.Id:"等待有效数据"));
    SetText(order,f.Stopping?"停轴中":f.Running?String.Format("{0}   S{1:00}     第 {2} 单",f.Kind==1?"入库":"出库",f.Slot,f.Job):f.Step==13?"本单完成":"手动  /  待机");
    SetText(action,f.Running&&f.Step>=0&&f.Step<stages.Length?String.Format("步 {0:00}   {1}",f.Step,stages[f.Step]):"PS 货叉    "+f.Axis.Y.ToString("0.00")+" mm");
    SetText(source,(field?"PLC 实际位置":"回环模拟实位")+"   /   mm      PS 货叉  "+f.Axis.Y.ToString("0.00")+" mm");
    SetText(pos,String.Format(CultureInfo.InvariantCulture,"X  {0:0.00}    Y  {1:0.00}    Z  {2:0.00}",f.Plc.X,f.Plc.Y,f.Plc.Z));
    SetText(axes,"使能     X "+AxisStatus(f.Ex)+"      Y "+AxisStatus(f.Ey)+"      Z "+AxisStatus(f.Ez));
    SetText(belts,"FF01   "+Belt(f.Belt(1))+"           FF05   "+Belt(f.Belt(5)));
    load.ForeColor=t.Fault!=null?amber:green;
    SetText(load,t.Fault!=null?"交接暂停    "+t.Fault:t.State=="STAGE"?"演示补盘    移向交接点":t.Held!=null?"随叉搬运    "+t.Held:t.State=="PLACED"?"已释放    "+t.LastTray:"虚拟交接    空叉");
  }
  internal void End(bool complete){
    if(IsDisposed)return;
    SetText(signal,complete?"本机回环已结束":"外控已暂停");
    SetText(action,"关闭 PS 窗口后可再次启动演示");
    if(complete){SetText(order,"演示完成");SetText(load,"物料已复位，关闭此工程即可");}
  }
 }
}

