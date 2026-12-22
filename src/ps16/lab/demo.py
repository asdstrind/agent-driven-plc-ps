"""Loopback only. Produces 22 stimulus variables. Only an external client can supply the 4 PS readings."""
from pathlib import Path
import argparse,asyncio,logging,math,sys,time,traceback
from tempfile import TemporaryDirectory
from datetime import datetime
from protocol import Input,TO_PS,FROM_PS,fit,plus,routes,waypoints
from server import HERE,serve,variant
M=time.monotonic
TITLE=['工单开始','X 到取盘站','Z 对准低位','Y 伸 5 mm 取盘','Z 抬升 15 mm','Y 带盘缩回','X 到放盘站','Z 到高位','Y 伸 5 mm 对位','Z 降 15 mm','Y 空叉缩回','X 返回','Z 返回','本单结束']
class Loop:
    def __init__(self,nodes,args,audit):
        self.nodes=nodes;self.args=args;self.audit=audit;self.s=Input()
        self.interval=.05;self.last={};self.stopped=False
    async def send(self):
        self.s.frame=plus(self.s.frame);desired=self.s.publish()
        # Publish a complete snapshot before the counter changes.
        for k in [name for name,v in desired.items() if name!='FrameId' and v!=self.last.get(name)]+['FrameId']:
            if k not in TO_PS:raise ValueError(k)
            await self.nodes[k].write_value(variant(k,desired[k]))
        self.last=desired
        if (self.args.out/'stop').exists():raise InterruptedError("本次回环已停止")
    async def delay(self,sec):
        end=M()+sec
        while True:
            await self.send()
            if M()>=end:return
            await asyncio.sleep(min(self.interval,end-M()))
    async def readback(self):
        return {key:await self.nodes[key].read_value() for key in FROM_PS}
    async def reached(self,label,timeout=40):
        desired=fit(*self.s.xyz);end=M()+timeout
        count=0
        while True:
            await self.send()
            got=await self.readback()
            pos=[got['ActualPos'+a] for a in 'XYZ']
            good=all(math.isfinite(a) and abs(a-b)<=.04 for a,b in zip(pos,desired))
            if self.s.xyz[1] in (5.,0.):good=good and (got['PS_Y5']==(self.s.xyz[1]==5.0))
            count=count+1 if good else 0
            if count>=3:
                self.audit('reached',label=label,job=self.s.job,step=self.s.step,frame=self.s.frame,expected=desired,feedback=got)
                return
            if M()>end:
                self.audit('timeout',label=label,job=self.s.job,step=self.s.step,expected=desired,feedback=got)
                raise TimeoutError(f"{label} 未收到匹配的 PS 实测位置。期望 {desired}，收到 {got}")
            await asyncio.sleep(self.interval)
    async def move(self,label,xyz,hold=.14,manual=False):
        initial=self.s.xyz
        speed=(10,5,10)
        self.audit('segment',label=label,job=self.s.job,kind=self.s.kind,slot=self.s.slot,step=self.s.step,start=initial,end=xyz,enable=self.s.enable,belts=self.s.belts)
        print(f"  {label}     {xyz}",flush=True)
        duration=max(abs(b-a)/v for a,b,v in zip(initial,xyz,speed))/self.args.factor
        # Preserve a visible 5 mm fork stroke and lift, even in the accelerated lab exercise.
        if max(map(abs,(i-j for i,j in zip(xyz,initial))))>0:
            duration=max(duration,.48 if self.s.step in (3,4,5,8,9,10) else .25)
        start=M()
        while M()-start<duration:
            u=min(1.,(M()-start)/duration)
            self.s.xyz=tuple(a+(b-a)*u for a,b in zip(initial,xyz))
            await self.send()
            await asyncio.sleep(self.interval)
        self.s.xyz=xyz
        await self.reached(label)
        await self.delay(hold)
    async def conveyor(self,q,r,seconds):
        self.s.belts=(q,r);print('  FF01 / FF05',q,r,flush=True)
        self.audit('belts',FF01=q,FF05=r,seconds=seconds,enabled=self.s.enable)
        await self.delay(seconds)
    async def manual(self):
        self.s.enable=(False,False,False)
        await self.conveyor(0,1,1.15);await self.conveyor(0,0,.4)
        await self.conveyor(1,-1,1.6);await self.conveyor(0,0,.5)
        await self.conveyor(-1,0,1.1);await self.conveyor(0,0,.5)
        self.s.enable=(True,True,True)
        for a,b in [('X+', (110.,0.,0.)),('Z+', (110.,0.,74.)),('Y+', (110.,5.,74.)),('Y-',(110.,0.,74.)),('Z-',(110.,0.,0.)),('X-',(0.,0.,0.))]:
            await self.move('手动 '+a,b,.6,True)
            if a=='Y+':
                self.s.enable=(False,False,False)
                await self.delay(.68);self.s.enable=(True,True,True)
    async def job(self,kind,n):
        desc=('入库' if kind==1 else '出库')+f' S{n:02d}'
        self.s.job=plus(self.s.job);self.s.slot=n;self.s.kind=kind
        self.s.running=True;self.s.step=0;self.s.enable=(True,True,True)
        print(f'\n{self.s.job:02d}  {desc}',flush=True)
        self.audit('order',job=self.s.job,kind=kind,slot=n)
        for step,xyz in enumerate(waypoints(kind,n,self.s.xyz)):
            self.s.step=step;self.s.running=step!=13
            delay=.52 if step in (3,8,9) else .24 if step in (4,5,10,13) else .12
            await self.move(f'{step:02d} {TITLE[step]}',xyz,delay)
        self.audit('job_end',job=self.s.job,kind=kind,slot=n)

    async def free_run(self):
        # Test a free-running source like the real PLC publisher. The only
        # synchronization before an order is the initial loopback connection.
        # Never wait for a PS measurement between steps in this test.
        self.s.enable=(True,True,True)
        for k,n in [(2,15),(1,15)]:
            self.s.kind=k;self.s.job=plus(self.s.job);self.s.slot=n
            self.audit('order',job=self.s.job,kind=k,slot=n,no_wait=True)
            print('实际速度输入试验   S15', '出库' if k==2 else '入库',flush=True)
            for step,q in enumerate(waypoints(k,n,self.s.xyz)):
                self.s.step=step;self.s.running=step!=13
                start=self.s.xyz;speed=(10.,5.,10.)
                dur=max(abs(a-b)/v for a,b,v in zip(start,q,speed))
                self.audit('continuous',job=self.s.job,step=step,start=start,end=q,duration=dur)
                print('  ',step,TITLE[step],dur,flush=True)
                if step in (0,13):
                    await self.delay(.35 if not step else .85);continue
                begin=M()
                while M()-begin<dur:
                    u=min(1.,(M()-begin)/dur)
                    self.s.xyz=tuple(a+(b-a)*u for a,b in zip(start,q))
                    await self.send()
                    await asyncio.sleep(self.interval)
                self.s.xyz=q;await self.send()
                await asyncio.sleep(.025)
            self.audit('job_end',job=self.s.job,kind=k,slot=n)
        await self.delay(.6)

    async def keyboard(self):
        print('输入 x 120 / y 5 / z 15 设模拟实位，b 1 -1 控制两条带，i 3 或 o 2 发单，p 查实测，q 结束。')
        print('带指令 1 正转，0 停止，-1 反转。自动发单前先停两带并缩叉。')
        while True:
            fut=asyncio.create_task(asyncio.to_thread(input,'> '))
            while not fut.done():await self.delay(.12)
            try:
                cmd,*args=(await fut).strip().lower().split()
                if cmd=='q':break
                if cmd=='p':print(await self.readback());continue
                if cmd in ('x','y','z'):
                    i='xyz'.index(cmd);v=float(args[0]);pos=list(self.s.xyz)
                    if not 0<=v<=(835.,5.,560.)[i]:raise ValueError('超出本机示例范围')
                    if (i!=1 and pos[1]!=0):raise ValueError('手动示例先缩叉')
                    self.s.enable=(True,True,True)
                    pos[i]=v;await self.move('点动示例',tuple(pos))
                elif cmd=='b':
                    q,r=map(int,args)
                    if max(abs(q),abs(r))>1:raise ValueError('方向不正确')
                    await self.conveyor(q,r,.3)
                elif cmd in ('i','o'):
                    if self.s.xyz[1]!=0. or self.s.belts!=(0,0):raise ValueError('先将演示带停止并缩叉')
                    n=int(args[0])
                    if not 1<=n<=16:raise ValueError('库位只允许 1 至 16')
                    await self.job(1 if cmd=='i' else 2,n)
                else:print('输入 p 查看关节读数或 q 结束')
            except (ValueError,IndexError) as e:print(e)
async def demo(nodes,args,audit):
    p=Loop(nodes,args,audit)
    print('Stage40 仅本机 OPC UA  127.0.0.1:4842  等待 PS16 外控连接',flush=True)
    print('速度倍率',args.factor,'。倍率仅适用于回环输入，不会修改 PLC。',flush=True)
    try:
        await p.send()
        if args.mode=='serve':
            while not (args.out/'finish').exists():await p.delay(.12)
            return
        await p.reached('等待 PS16 初始位置',args.wait)
        await p.delay(.55);print('PS 三轴已到起点。',flush=True)
        if args.mode in ('show','all','manual','quick'):await p.manual()
        plans={'show':[(2,2),(1,2),(2,15),(1,15),(2,15),(1,15)],'all':routes(),'manual':[],'quick':[(2,2),(1,2)],
               'pair':[(k,args.slot) for k in ((2,1) if args.slot in (2,6,15) else (1,2))],'hand':[]}
        if args.mode=='hand':await p.keyboard()
        if args.mode=='pace':await p.free_run()
        for i,(k,n) in enumerate(plans.get(args.mode,[])):
            await p.job(k,n)
            if i==0 and k==2:
                await p.conveyor(1,0,1.45);await p.conveyor(0,0,.56)
                await p.conveyor(-1,0,1.95);await p.conveyor(0,0,.62)
        p.s.enable=(False,False,False);p.s.belts=(0,0)
        await p.delay(.7)
        audit('complete',jobs=p.s.job,final=await p.readback(),mode=args.mode)
        (args.out/'complete').write_text('end of loopback sequence\n',encoding='ascii')
        print('本机输入序列已完成。物料交接结果请查看 PS 运行日志。',flush=True)
        await p.delay(1.5)
    except Exception as e:
        audit('failed',reason=str(e));(args.out/'stop').touch(exist_ok=True);raise
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--mode',choices=['show','all','manual','quick','pair','hand','pace','serve'],default='quick')
    parser.add_argument('--slot',type=int,choices=range(1,17),default=2)
    parser.add_argument('--factor',type=float,default=6.0)
    parser.add_argument('--wait',type=int,default=600)
    parser.add_argument('--out',type=Path,default=HERE.parent/'evidence'/datetime.now().strftime('manual_%Y%m%d_%H%M%S_%f'))
    args=parser.parse_args()
    if args.mode=='pace':args.factor=1.0
    if not 0.25<=args.factor<=100:parser.error('倍率 0.25 至 100')
    args.out=args.out.resolve();args.out.mkdir(exist_ok=True,parents=True)
    logging.basicConfig(level=logging.ERROR)
    if any((args.out/n).exists() for n in ('complete','stop','finish')):raise FileExistsError('请选择新的运行目录')
    with TemporaryDirectory(prefix='warehouse40_') as pki,(args.out/'ua.jsonl').open('x',encoding='utf-8') as stream:
        asyncio.run(serve(args,stream,Path(pki),demo))
if __name__=='__main__':main()

