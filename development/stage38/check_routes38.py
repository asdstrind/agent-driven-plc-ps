"""E3 checks from offline exports only. Feedback cases are hypothetical premises, not measured axis results."""
from audit_net38 import *
import copy,itertools,csv,random
J='自动任务.';M='手动状态.'
LIMITS=['x右限位','x左限位','y前限位','y后限位','z上限位','z下限位']
def expected(k,n):
    """Independent of project generator. Dimensional millimetre reference from the design review."""
    x=[0.,265.,568.,835.][(n-1)%4];z=[545.,415.9,285.,154.][(n-1)//4]
    if k=='In':return [835.,0.,5.,15.,0.,x,z+15.,5.,z,0.,0.,0.]
    return [x,z,5.,z+15.,0.,0.,15.,5.,0.,0.,0.,0.]
AXES='XZYZYXZYZYXZ'
class Scan:
    def __init__(self,b):
        self.b=b;self.keys=b.f3;self.slot=b.f6;self.task=b.f5
        self.key_timer_q=False;self.events=[]
        self.d=d=b.defaults.copy()
        self.reject=set();self.step={'In':0,'Out':0}
        for name in LIMITS+['急停按钮','自动手动']:d[name]=True
        for name in ['使能按钮','面板复位','复位按钮',M+'HmiCoord.%X2']:d[name]=False
        for a in 'XYZ':
            x=a.lower()
            for btn in ('Forward','Backward','SetHome'):d[x+btn]=False
            for key,val in [('StatusWord.%X1',False),('StatusWord.%X7',True),('StatusWord.%X5',False),('ErrorDetail.Number',0),('StatusDrive.CommunicationOK',True),('StatusSensor[1].CommunicationOK',True),('StatusSensor[1].State',2),('ActualPosition',0.)]:
                d[x+'axis.'+key]=val
            for instr in ('Jog','Home','Power','Reset'):
                for pin in ('Error','ErrorId','Busy','Done'):d[a+'_'+instr+'.'+pin]=False
        self.last={a:False for a in 'XYZ'}
        self.pending={};self.haltTime={};self.haltCount=0;self.t=0;self.crossed=0;self.blank=0
        self.block={};self.delay=2;self.manual={};self.stallDone=0
    def fork(self):
        x=copy.copy(self)
        for k in ['d','step','last','pending','haltTime','events','block','manual','reject']:setattr(x,k,copy.deepcopy(getattr(self,k)))
        return x
    def scan(self):
        d=self.d;self.t+=1
        for nw in self.b.nets['三轴使能'][:2]:nw.run(d)
        for a in 'XYZ':
            _,nw,w=self.b.mc[a+'_Power']
            d[w['Status']]=nw.run(d)['Enable'] and a not in self.reject
        self.keys.run(self)
        self.manual={a+'_'+i:self.b.mc[a+'_'+i][1].run(d) for a in 'XYZ' for i in ('Reset','Home','Jog')}
        self.task.run(self)
        assert not(d[J+'InRun'] and d[J+'OutRun'])
        assert bool(d[J+'InRun'] or d[J+'OutRun'])==bool(d[J+'Running'])
        assert not (d[J+'Running'] and (d[J+'Stopping'] or d[J+'Done']))
        assert sum(bool(d[J+a+'Exec']) for a in 'XYZ')<=1
        if not d['自动手动'] or d[J+'Running'] or d[J+'Stopping']:
            assert not any(self.motion_keys()),self.manual
        for a in 'XYZ':
            ins=a+'_Absolute';typ,net,w=self.b.mc[ins];mv=net.run(d)
            halt=self.b.mc[a+'_Halt'][1].run(d)['Execute'];go=bool(mv['Execute'])
            assert not (go and halt)
            if go:
                assert d[J+'Running'] and not d['自动手动'] and d['急停按钮'] and all(d[q] for q in LIMITS)
                assert all(d[M+b+'Enabled'] and d[b.lower()+'axis.StatusWord.%X5'] for b in 'XYZ')
            if go and not self.last[a]:
                assert not self.pending and not self.haltTime
                assert all(not d[J+b+'Done'] and not d[J+b+'Busy'] for b in 'XYZ')
                assert self.t-self.blank<=1
                n=d[J+'StepNo'];assert n in range(1,13) and a==AXES[n-1]
                if n in (4,9):assert abs(d['yaxis.ActualPosition']-5.)<=0.5
                elif a!='Y':assert abs(d['yaxis.ActualPosition'])<=0.5
                assert mv['Velocity']==dict(X=10.,Y=5.,Z=10.)[a]
                assert mv['Position']==d[J+('In' if d[J+'Kind']==1 else 'Out')+'Target']
                self.events.append((self.t,n,a,mv['Position'],mv['Velocity'],d[J+'ActionText']))
                self.pending[a]=(mv['Position'],self.delay)
            self.last[a]=go
            busy=done=False
            if halt:
                self.haltCount+=1;self.haltTime[a]=2;self.pending.pop(a,None)
            if not d[M+a+'Enabled']:self.pending.pop(a,None)
            if a in self.pending:
                pos,hold=self.pending[a]
                if hold>0:
                    busy=True;self.pending[a]=(pos,hold-1)
                else:
                    done=True;d[a.lower()+'axis.ActualPosition']=pos;self.pending.pop(a)
            elif go and d[J+a+'Done']:done=True
            elif not go and self.stallDone>0 and d[J+a+'Done']:done=True
            d[w['Done']]=done;d[w['Busy']]=busy
            d[w['Error']]=False;d[w['CommandAborted']]=False;d[w['ErrorId']]=0
            d[J+a+'HaltBusy']=a in self.haltTime;d[J+a+'HaltDone']=False
            if a in self.haltTime:
                self.haltTime[a]-=1
                if self.haltTime[a]<=0:
                    self.haltTime.pop(a);d[J+a+'HaltDone']=True;d[J+a+'HaltBusy']=False
            d[a.lower()+'axis.StatusWord.%X7']=not(busy or d[J+a+'HaltBusy'])
        if not any(self.last.values()):self.blank=self.t
        if self.stallDone:self.stallDone-=1
        for key,val in self.block.items():d[J+key]=val
        # Abstract one active GRAPH step, using the actual contacts and S1 token assignments.
        for k,(steps,trans) in self.b.graph.items():
            p=self.b.graphpins[k]
            i=self.step[k]
            if d[p['OFF_SQ']]:i=0
            elif d[p['INIT_SQ']]:
                assert d[p['SW_AUTO']] and not i
                i=1
            elif i and trans[i].run(d):
                self.crossed+=1;i+=1
                if i==14:i=1
            if i and i!=self.step[k]:
                title,l,r=steps[i]
                d[J+l]=d[J+r]
            self.step[k]=i
            d[p['S_NO']]=i;d[p['S_ACTIVE']]=bool(i);d[p['ERR_FLT']]=False
    def motion_keys(self):
        for k,v in self.manual.items():
            if k.endswith('_Jog'):yield v['JogForward'] or v['JogBackward']
            else:yield v['Execute']
    def repeat(self,n):
        for _ in range(n):self.scan()
    def enabled(self,mode=True,refs=True):
        self.d['自动手动']=mode
        self.scan()
        self.d['使能按钮']=True
        self.repeat(2)
        assert all(self.d[M+a+'Enabled'] for a in 'XYZ')
        for a in 'xyz':self.d[a+'axis.StatusWord.%X5']=refs
        self.scan()
        return self
    def auto(self):
        self.enabled()
        self.d['自动手动']=False;self.repeat(2)
        assert self.d[J+'Armed'] and all(self.d[M+a+'Enabled'] for a in 'XYZ')
        return self
    def order(self,k,n,release=True):
        self.d[J+k+'Slot']=n;self.d[J+k+'Req']=True
        self.scan()
        if release:self.d[J+k+'Req']=False
    def until(self,f,count=250):
        for _ in range(count):
            if f():return
            self.scan()
        raise AssertionError((self.t,self.events[-3:],{k:self.d[J+k] for k in ['Running','StepNo','Code','HintText','InNo','OutNo']}))
    def finish(self):
        self.until(lambda:self.d[J+'Done'])
        assert not self.pending and not self.haltTime and not any(self.step.values()) and not any(self.last.values())
        assert all(self.d[x+'axis.ActualPosition']==0 for x in 'xyz')
        self.repeat(2)
def run32(b):
    x=Scan(b).auto()
    for k in ['In','Out']:
        for n in range(1,17):
            start=x.t;before=len(x.events)
            x.order(k,n)
            assert x.d[J+'Running']
            x.finish()
            events=x.events[before:]
            assert [r[1] for r in events]==list(range(1,13))
            assert [r[3] for r in events]==expected(k,n)
            assert x.d[J+'Slot']==n and x.d[J+'StepNo']==13
            assert x.d[J+'Done'] and not x.d[J+'Code']
            yield {'direction':k,'slot':n,'count':len(events),'scans':x.t-start,'steps':events,'pass':True}
if __name__=='__main__':
    b=Artifacts(E/sys.argv[1],E/sys.argv[2])
    rows=list(run32(b))
    print('E3',len(rows),sum(r['count'] for r in rows))
    print(rows[0]);print(rows[-1])

