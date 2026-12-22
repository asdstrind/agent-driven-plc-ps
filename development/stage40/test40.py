from verify40 import *
import states39 as old, random
sys.path.insert(0,str(E/'ps40/lab'))
from protocol import *
lg=E/'24b-logic'
def conveyors(out):
    f=Code(lg/(FC+'.scl'));g=old.model(BASE,E/'13a-logic')
    b=old.state(BASE);old_fields=set(b)
    common={k for k in b if not any(a in k for a in ['Stop1','Stop5','STOP1','STOP5','ST01','ST05','PS_','start'])}
    assert len(common)==15,common
    expected=common|set(ig.CIRCUITS)
    names=old.A1[:3]+old.A5[:3]+old.K1[:3]+old.K5[:3]+(old.EST,old.LEAVE)
    assert len(names)==14
    counts=Counter()
    for i,flags in enumerate(product([False,True],repeat=14),1):
        r=dict(zip(names,flags));a=SimpleNamespace(d=b|r)
        c=SimpleNamespace(d={k:False for k in common}|r)
        g.run(a);f.run(c)
        assert all(a.d[n]==c.d[n] for n in expected),(r,c,a)
        assert not c.d[old.LEAVE]
        for sid,mem,keys,view in [(1,old.A1,old.K1,old.V1),(5,old.A5,old.K5,old.V5)]:
            def vals(seq):return tuple(r[name] for name in seq[:3])
            ok,leave=r[old.EST],r[old.LEAVE];wasF,wasR,ready=vals(mem)
            fwd,rev,stop=vals(keys)
            if leave or not ok or stop or (fwd and rev) or (wasF and wasR):v=0
            elif wasF or wasR:v=0 if (rev if wasF else fwd) else 1 if wasF else -1
            elif ready:v=int(fwd)-int(rev)
            else:v=0
            assert [c.d[n] for n in mem[:3]]==[v>0,v<0,ok and not leave and not(fwd or rev or stop)]
            assert [c.d[view[k]] for k in (0,1,3)]==[v>0,v<0,('停止','正转','反转')[v]]
            counts[f'{sid}/{v}']+=1
    assert i==16384
    return dict(allCombinations=i,fieldsChecked=len(expected),commands=counts,sameAsStage39=i,parser='native exported SCL / offline')
def live(out):
    f=Code(lg/(PSFC+'.scl'));calc=Code(lg/'库位计算.scl')
    data=dbs(E/'24-reopen')[0]
    from collections import Counter
    state=SimpleNamespace(d=data|{'FrameId':0,'JobId':0})
    s=Input()
    counts=Counter();diff=0
    def evaluate(xyz,step,init=False):
        nonlocal diff
        d=state.d;s.xyz=xyz;s.step=step
        for axis,r,en in zip('XYZ',s.xyz,s.enable):
            d[axis.lower()+'axis.ActualPosition']=r;d['手动状态.'+axis+'Enabled']=en
        for k,b in zip(['FF01','FF05'],s.belts):
            d[SUF+k+'Fwd']=b>0;d[SUF+k+'Rev']=b<0
        for k,r in dict(Running=s.running,Stopping=s.stopping,StepNo=step,Slot=s.slot,Kind=s.kind,InInit=init and s.kind==1,OutInit=init and s.kind==2).items():
            d['自动任务.'+k]=r
        s.frame=plus(s.frame)
        if init:s.job=plus(s.job)
        f.run(state)
        for k,v in s.publish().items():
            if TO_PS[k]['type']=='Real':
                delta=abs(d[k]-v);assert delta<.0001,(k,v,d[k]);diff=max(diff,delta)
            else:assert d[k]==v,(k,v,d[k],s)
        assert d['PlcPosY']==d['TargetPosY']
        counts['evaluations']+=1
        return (d['duiduoji_ToGrip'],d['duiduoji_ToRelease'])
    s.running=True;s.enable=(True,True,True)
    rows=[['方向','站点','步骤','PLC 位置 X','Y','Z','PS 目标 j1','j3','j2','取盘窗口','释放窗口']]
    for kind,n in routes()*2:
        assert calc.run(state,{'#slot':n,'#inbound':kind==1})['#库位计算']
        s.kind=kind;s.slot=n
        for no,v in enumerate(waypoints(kind,n)):
            grab,drop=evaluate(v,no,no==0)
            assert grab==(no in (3,4)) and drop==(no in (9,10))
            val=[state.d['TargetPos'+x] for x in 'XYZ']
            if s.job<=32:rows.append([kind,n,no,*v,*[round(x,5) for x in val],int(grab),int(drop)])
            if no in [3,4,8,9]:
                shelf_side=(kind==2)==(no<6);high=no in (4,8)
                mx=(10.,274.18,579.85,845.61 if n==12 else 844.61)[(n-1)%4] if shelf_side else 846. if kind==1 else 10.
                mz=(1072.13745 if n==15 else [1462.6002,1330.41015,1199.9602,1069.9602][(n-1)//4]) if shelf_side else 918.
                assert abs(val[0]-mx)<1e-4 and abs(val[2]-(mz-918+10.502+15*high))<1e-4 and val[1]==5
                counts['stationEndpoints']+=1
            if no in (3,4,9,10):
                for mod in ('x','z','y','abort','stop','wrongSlot','wrongKind','off'):
                    s.stopping=mod=='abort';s.running=mod!='stop'
                    s.slot=17 if mod=='wrongSlot' else n;s.kind=0 if mod=='wrongKind' else kind
                    args=tuple(t+(10 if mod==a else 0) for a,t in zip('xyz',v))
                    assert evaluate(args,8 if mod=='off' else no)==(False,False)
                    s.stopping=False;s.running=True;s.slot=n;s.kind=kind
                    counts['rejected']+=1
        counts['jobs']+=1
    csvout(out/'steps.csv',rows)
    random.seed(4001)
    for i in range(9000):
        s.running=False;s.enable=tuple(bool(i&(1<<j)) for j in range(3));s.belts=((i%3)-1,(i//3%3)-1)
        assert evaluate(tuple(random.uniform(a,b) for a,b in ((-15,855),(-2,10),(-10,590))),i%14)==(False,False)
    for k in [-1,2000000000]:
        state.d.update(FrameId=k,JobId=k);s.job=s.frame=k
        evaluate((0,0,0),0,True)
        assert s.job==s.frame==1
    return dict(counts=counts,maxFloatDiff=diff,manualRandom=9000,identicalY=True,wrap=True,method='decoded FC9+FC3/slot computation vs independent OPC UA generator, offline')
if __name__=='__main__':
    d=fresh(sys.argv[1])
    for fn in [conveyors,live]:
        z=fn(d);print(z);dump(d/(fn.__name__+'.json'),z)

