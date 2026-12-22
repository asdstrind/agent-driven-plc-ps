"""Stage40 loopback input model. No TIA, PS or physical IO access."""
import math
from dataclasses import dataclass
from pathlib import Path
import json
NODES=json.loads((Path(__file__).parent/'nodes.json').read_text(encoding='utf-8-sig'))
TO_PS={p['name']:p for p in NODES if not p['writable']}
FROM_PS={p['name']:p for p in NODES if p['writable']}
X=(0.,265.,568.,835.)
Z=(545.,415.9,285.,154.)
FF01=(0.,0.)
FF05=(835.,0.)
CYCLE=2000000000
def plus(n):
    return n+1 if 0<=n<CYCLE else 1
def interpolate(x,marks):
    for (a,m),(b,n) in zip(marks,marks[1:]):
        if x<=b:
            return m+(x-a)*(n-m)/(b-a)
    return n+(x-b)*(n-m)/(b-a)
def fit(x,y,z):
    # Each vertical pick / place window is an unscaled 15 mm rise.
    end=interpolate(z,[(0,846),(15,846),(154,844.61),(169,844.61),(285,845.61),(300,845.61),(415.9,844.61),(430.9,844.61)])
    j1=interpolate(x, list(zip(X,[10,274.18,579.85,end])))
    low=interpolate(x,list(zip(X+(840,),[162.4622,162.4622,164.63945,162.4622,162.4622])))
    lifts=[(0,10.502),(154,low),(285,292.4622),(415.9,422.91215),(545,555.1022)]
    j2=interpolate(z,[(l+h,m+h) for l,m in lifts for h in (0,15)])
    return (j1,y,j2)
def shelf(n):
    if not 1<=n<=16:raise ValueError('库位范围 1 至 16')
    return X[(n-1)%4],Z[(n-1)//4]
def stations(kind,n):
    if kind==1:return FF05,shelf(n)
    if kind==2:return shelf(n),FF01
    raise ValueError('方向 1 入库或 2 出库')
def waypoints(kind,n,initial=(0.,0.,0.)):
    (x1,z1),(x2,z2)=stations(kind,n)
    assert abs(initial[1])<.001
    return [initial,(x1,0.,initial[2]),(x1,0.,z1),(x1,5.,z1),(x1,5.,z1+15.),(x1,0.,z1+15.),
        (x2,0.,z1+15.),(x2,0.,z2+15.),(x2,5.,z2+15.),(x2,5.,z2),(x2,0.,z2),(0.,0.,z2),(0.,0.,0.),(0.,0.,0.)]
def routes():
    # The three original shelf loads each leave before returning.
    return [(k,n) for n in [2,15,6,1,3,4,5,7,8,9,10,11,12,13,14,16] for k in ((2,1) if n in (2,6,15) else (1,2))]
@dataclass
class Input:
    xyz:tuple=(0.,0.,0.)
    enable:tuple=(False,False,False)
    kind:int=0
    slot:int=0
    step:int=0
    job:int=0
    running:bool=False
    stopping:bool=False
    belts:tuple=(0,0)
    frame:int=0
    def publish(self):
        x,y,z=self.xyz
        vals=dict(JobKind=self.kind,JobSlot=self.slot,JobId=self.job,StepNo=self.step,FrameId=self.frame,
                 AutoRunning=self.running,AutoStopping=self.stopping,duiduoji_ToGrip=False,duiduoji_ToRelease=False)
        for a,raw,pos,en in zip('XYZ',self.xyz,fit(x,y,z),self.enable):
            if not all(map(math.isfinite,[raw,pos])):raise ValueError('invalid position')
            vals['TargetPos'+a]=float(pos);vals['PlcPos'+a]=float(raw);vals['Enable'+a]=bool(en)
        if self.running and not self.stopping and 1<=self.slot<=16 and self.kind in (1,2):
            (sx,sz),(ex,ez)=stations(self.kind,self.slot)
            ext=abs(y-5)<=.20
            vals["duiduoji_ToGrip"]=ext and abs(x-sx)<=.5 and ((self.step==3 and abs(z-sz)<=.5) or (self.step==4 and sz-.5<=z<=sz+15.5))
            vals["duiduoji_ToRelease"]=abs(x-ex)<=.5 and abs(z-ez)<=.2 and ((self.step==9 and ext) or (self.step==10 and -.2<=y<=5.2))
        for a,v in zip(('FF01','FF05'),self.belts):
            if v not in (-1,0,1):raise ValueError('invalid direction')
            vals[a+'Fwd']=v==1;vals[a+'Rev']=v==-1
        assert vals.keys()==TO_PS.keys()
        return vals

