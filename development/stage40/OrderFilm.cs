// Builds a silent video from the two S02 orders, the PS captures and the recorded sample clock.
// Run from the repository root on Windows. See docs/reproduce.en.md for build instructions.
using System;
using System.Collections.Generic;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Imaging;
using System.Drawing.Text;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Runtime.InteropServices;

class OrderFilm
{
    const int W = 1440, H = 900, FPS = 20;
    static Color Ink = Hex("091922"), Panel = Hex("102934"), Light = Hex("F0F7F6"),
        Dim = Hex("A5C0C7"), Teal = Hex("68E7C6"), Gold = Hex("FFCB5B"), Grid = Hex("2B4955");
    static Graphics g;
    static Color Hex(string s) { return ColorTranslator.FromHtml("#" + s); }
    static void Rect(Color c, float x, float y, float width, float height)
    { using (Brush b = new SolidBrush(c)) g.FillRectangle(b, x, y, width, height); }
    static void Text(string s, float x, float y, int size, Color c, bool bold = false, bool mono = false)
    {
        using (Font f = new Font(mono ? "Consolas" : "Microsoft YaHei UI", size, bold ? FontStyle.Bold : FontStyle.Regular, GraphicsUnit.Pixel))
        using (Brush b = new SolidBrush(c)) g.DrawString(s, f, b, x, y, StringFormat.GenericTypographic);
    }
    static void Line(Color c, float w, PointF a, PointF b)
    { using (Pen p = new Pen(c,w)) g.DrawLine(p,a,b); }
    static void Dot(PointF a, Color c, float radius)
    { using (Brush b = new SolidBrush(c)) g.FillEllipse(b,a.X-radius,a.Y-radius,2*radius,2*radius); }
    static void Face(Color c, params PointF[] pts)
    { using (Brush b = new SolidBrush(c)) g.FillPolygon(b,pts); }
    static PointF Move(PointF p, float dx, float dy) { return new PointF(p.X+dx,p.Y+dy); }
    static void Block(PointF p, float width, float height, Color c)
    {
        PointF a=Move(p,-width,0), b=Move(p,0,-width*.5f), d=Move(p,width,0), e=Move(p,0,width*.5f);
        Face(Color.FromArgb(c.R*3/4,c.G*3/4,c.B*3/4),a,e,Move(e,0,height),Move(a,0,height));
        Face(Color.FromArgb(c.R/2,c.G/2,c.B/2),e,d,Move(d,0,height),Move(e,0,height));
        Face(c,a,b,d,e);
    }
    static void Pallet(PointF center)
    {
        Block(center,42,7,Hex("CBDEDF"));
        Color[] colors={Hex("FF455B"),Hex("3676FE"),Hex("FFD33F")};
        for(int depth=0;depth<=4;depth++) for(int i=0;i<3;i++){
            int j=depth-i; if (j<0 || j>2) continue;
            Block(Move(center,11*(i-j),5.5f*(i+j-2)-10),10,10,colors[j]);
        }
    }
    class Sample
    {
        public double Clock;
        public int Step;
        public string State;
        public float[] Axis,Tray;
        public Sample(string[] v)
        {
            Clock = double.Parse(v[2]); Step=int.Parse(v[7]); State=v[22];
            Axis=Vector(v[19]); Tray=Vector(v[26]);
            if (v[6]!="2" || (State=="CARRY" && v[23]!="YL_2") || float.Parse(v[25])!=0)
                throw new InvalidDataException("Unexpected S02 payload");
        }
        static float[] Vector(string s) { return s.Split(',').Select(x=>float.Parse(x)).ToArray(); }
    }
    static PointF Map(Sample s)
    {
        // Oblique projection of the recorded YL_2 bottom centre, in world millimetres.
        float[] a=s.Tray;
        return new PointF(1096+(-a[0]-202)*.275f+(a[1]+515.5f)*.15f,
            552-(a[2]-918)*.425f-(-a[0]-202)*.058f+(a[1]+515.5f)*.27f);
    }
    static Bitmap Photo(string file)
    {
        Bitmap b=new Bitmap(960,540,PixelFormat.Format24bppRgb);
        using(Bitmap src=new Bitmap("media/stills/"+file+".png"))
        using(Graphics h=Graphics.FromImage(b)){
            h.InterpolationMode=InterpolationMode.HighQualityBicubic;
            h.DrawImage(src,new Rectangle(0,0,960,540),0,0,src.Width,src.Height,GraphicsUnit.Pixel);
        }
        return b;
    }
    static void Film(bool inbound,string[][] log,string output)
    {
        var samples=log.Where(l=>l[0]=="LIVE" && l[4]==(inbound?"2":"1"))
            .Select(l=>new Sample(l)).Where(s=>s.Step>=3 && s.Step<=10).ToArray();
        string prefix=inbound?"S02_in_":"S02_out_";
        var times=log.Where(l=>l[0]=="PICTURE" && l[1].StartsWith(prefix))
            .Select(l=>double.Parse(l[2])).ToArray();
        if(!samples.Select(s=>s.Step).Distinct().SequenceEqual(Enumerable.Range(3,8))
            || !times.Select(t=>samples.First(s=>s.Clock==t).Step).SequenceEqual(new int[]{5,7,10}))
            throw new InvalidDataException("Unmatched capture");
        double begin=samples.First().Clock, end=samples.Last().Clock;
        var images=(inbound?new[]{"s02-in-fork","s02-in-travel","s02-in"}:new[]{"s02-pick","s02-transfer","s02-drop"}).Select(Photo).ToArray();
        int frames=(int)Math.Round((end-begin)*FPS)+1+FPS; // Hold the last reading for one extra second.
        var proc = new ProcessStartInfo("ffmpeg", "-hide_banner -loglevel error -xerror -nostdin -n -f rawvideo -pix_fmt bgr24 -s 1440x900 -r 20 -i pipe:0 -an -c:v libx264 -pix_fmt yuv420p -crf 16 -preset fast -threads 4 -movflags +faststart \""+output+"\"");
        proc.UseShellExecute=false; proc.CreateNoWindow=true; proc.RedirectStandardInput=true;
        using (Process ff=Process.Start(proc))
        using (Bitmap frame=new Bitmap(W,H,PixelFormat.Format24bppRgb)){
          byte[] bytes=new byte[W*H*3];
          using (Stream st=ff.StandardInput.BaseStream)
          for(int i=0,index=0;i<frames;i++){
            double t=begin+(double)i/FPS;
            while(index+1<samples.Length && samples[index+1].Clock<=t+1e-6)index++;
            var a=samples[index]; int shot=t<times[1] ? 0 : t<times[2]?1:2;
            using(g=Graphics.FromImage(frame)){
              g.SmoothingMode=SmoothingMode.AntiAlias;
              g.TextRenderingHint=TextRenderingHint.AntiAliasGridFit;
              g.Clear(Ink);
              Rect(Teal,34,37,6,61);
              Text(inbound?"FF05  →  S02":"S02  →  FF01",61,34,45,Light,true);
              Text(inbound?"自动入库   /   STORAGE":"自动出库   /   RETRIEVAL",422,51,24,Teal,true);
              Text("STAGE 40    /    PS16    /    LOOPBACK",888,49,24,Dim,true,true);
              g.DrawImageUnscaled(images[shot],34,130);
              Rect(Panel,34,670,960,60);
              Text(t < times[0] ? "PS16   ·   缩叉截图预览  /  PREVIEW" : "PS16   ·   原生截图  /  CAPTURE",55,686,21,Dim,true);
              Text("STEP "+new[]{"05","07","10"}[shot]+"    "+times[shot].ToString("F2")+" s",680,685,25,Light,true,true);
              Rect(Panel,1016,130,390,600);
              Text("YL_2",1040,151,28,Light,true,true);
              Text("托盘轨迹  /  TRACE",1152,152,21,Teal,true);
              Text("PS  "+a.Clock.ToString("F2")+" s",1040,199,21,Dim,false,true);
              Text("STEP   "+a.Step.ToString("D2"),1252,199,21,Gold,true,true);
              var start=Map(samples.First());var stop=Map(samples.Last());
              for(int j=1;j<samples.Length;j++)Line(j<=index?Teal:Hex("506C77"),j<=index?4:2,Map(samples[j-1]),Map(samples[j]));
              Dot(start,Light,5);Dot(stop,Light,5);
              Text("S02",1083,262,21,Dim,true,true);
              Text(inbound?"FF05":"FF01",inbound?1298:1172,inbound?598:571,21,Dim,true,true);
              Pallet(Map(a));
              Rect(Grid,1040,651,342,1);
              Text(a.State=="CARRY"?"已挂载   /   CARRY":a.State=="PLACED"?"已放盘   /   PLACED":"待取盘   /   READY",1040,673,25,Light,true);
              string[] names = {"X   j1","Y   j3","Z   j2"};
              for(int n=0;n<3;n++){
                int x=34+n*462;
                Text(names[n],x,761,25,Dim,true,true);
                Text(a.Axis[n].ToString("0.00")+" mm",x+190,751,34,Light,true,true);
                Rect(Grid,x,812,411,5);
                Rect(n==1?Gold:Teal,x,812,411*Math.Min(1,Math.Max(0,a.Axis[n]/new float[]{846,5,571}[n])),5);
              }
              Rect(Teal,0,H-6,(float)W*(i+1)/frames,6);
              Text("PS 关节实测  /  JOINT READBACK",34,844,20,Dim);
              Text("20-all    /    "+(inbound?"02":"01")+"    /    YL_2",1049,845,20,Dim,true,true);
            }
            BitmapData bits=frame.LockBits(new Rectangle(0,0,W,H),ImageLockMode.ReadOnly,PixelFormat.Format24bppRgb);
            Marshal.Copy(bits.Scan0,bytes,0,bytes.Length);frame.UnlockBits(bits);
            st.Write(bytes,0,bytes.Length);
          }
          ff.WaitForExit();
          if(ff.ExitCode!=0)throw new Exception("FFmpeg failed");
        }
        foreach(var picture in images)picture.Dispose();
        Console.WriteLine(output+" frames="+frames+" samples="+samples.Length);
    }
    static void Main(string[] args)
    {
        CultureInfo.CurrentCulture=CultureInfo.InvariantCulture;
        Console.InputEncoding=new System.Text.UTF8Encoding(false);
        if(args.Length!=1 || Directory.Exists(args[0]))throw new ArgumentException("Choose a new output directory");
        Directory.CreateDirectory(args[0]);
        using(ZipArchive archive=ZipFile.OpenRead("evidence/loopback/recording.zip"))
        using(StreamReader input=new StreamReader(archive.GetEntry("20-all/ps.tsv").Open())){
            var log=input.ReadToEnd().Split(new[]{'\r','\n'},StringSplitOptions.RemoveEmptyEntries).Select(s=>s.Split('\t')).ToArray();
            Film(false,log,Path.Combine(args[0],"retrieval.mp4"));
            Film(true,log,Path.Combine(args[0],"storage.mp4"));
        }
    }
}
