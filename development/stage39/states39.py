"""Exhaustive reachability for the actual exported FC7 SCL. No CPU, no IO driver and no simulated sensor feedback."""
from panel39 import *
from itertools import product
from types import SimpleNamespace
from collections import deque,Counter
from operator import itemgetter
import time
sys.path.append(str(B))
from audit_scl38 import Scl,lex
H=DB+'.'
EST='急停按钮';LEAVE=H+'LeaveReq'
def state(d):
    b=obj(d/'plc'/f'{DB}.xml')
    assert at(b,'DBAccessibleFromOPCUA')=='false' and at(b,'Number')=='14'
    p={};wr=set()
    for m in b.find('.//{*}Section[@Name="Static"]').findall('{*}Member'):
        k=m.get('Name');ty=m.get('Datatype');val=m.findtext('{*}StartValue')
        assert m.get('Remanence')=='NonRetain'
        attrs={e.get('Name'):e.text for e in m.findall('{*}AttributeList/{*}BooleanAttribute')}
        if attrs['ExternalWritable']=='true':wr.add(k)
        if k.startswith('PS_'):assert attrs['ExternalAccessible']==attrs['ExternalVisible']==attrs['ExternalWritable']=='false'
        if ty=='Bool':
            assert val=='false'
            p[H+k]=False
        else:
            assert ty=='WString[16]' and k in texts and val in (None,'',"WSTRING#''")
            p[H+k]=''
    assert len(p)==35 and wr==set(keys+['LeaveReq'])
    return p
def model(d,logic):
    f=Scl(logic/(FC+'.scl'))
    source=read(E/'15-plc/S39_Peripheral.scl').split('\nBEGIN\n')[1].split('END_FUNCTION')[0]
    assert f.tokens==list(lex(source)), 'decoded logic does not match the native input'
    assert {s for s in f.reads if not s.startswith(H)}=={EST}
    assert {s for s in f.writes if not s.startswith(H)}==set(CIRCUITS)
    assert not any('PS_' in k for k in f.reads|f.writes)
    return f
def vars_side(n):
    F=H+f'FF0{n}';S=H+f'ST0{n}'
    memory=(F+'Fwd',F+'Rev',F+'Released',H+f'Stop{n}Up',H+f'STOP{n}Open',S+'Released')
    view=(f'FF0{n}正转',f'FF0{n}反转',F+'start',F+'Text',S+'Text')
    inputs=(F+'FwdKey',F+'RevKey',F+'StopKey',S+'UpKey',S+'DownKey')
    return memory,view,inputs
A1,V1,K1=vars_side(1)
A5,V5,K5=vars_side(5)
mem=A1+A5;outputs=V1+V5;commands=K1+K5+(EST,LEAVE)
def spec(m,buttons):
    """Requirements expressed as states, independently of the PLC Boolean equations."""
    f,r,ready,up,down,gready=m
    kf,kr,stop,ku,kd,ok,leave=buttons
    old=int(f)-int(r);new=int(kf)-int(kr)
    if leave or not ok or stop or (kf and kr) or (f and r):belt=0
    elif old!=0:belt=old if new in (0,old) else 0
    elif ready:belt=new
    else:belt=0
    if leave or not ok or (ku and kd):gate=0
    elif gready and (ku or kd):gate=1 if ku else -1
    else:gate=int(up)-int(down)
    on=ok and not leave
    after=(belt==1,belt==-1,on and not any([kf,kr,stop]),gate==1,gate==-1,on and not any([ku,kd]))
    vis=(belt==1,belt==-1,belt!=0,['停止','正转','反转'][belt],['无命令','升起','下降'][gate])
    return after,vis
def exhaustive(data,logic,out):
    d=E/data;lg=E/logic;dst=fresh(out);init=state(d);f=model(d,lg)
    assert f.reads==set(mem+commands) and f.writes==set(mem+outputs+(LEAVE,))
    start=itemgetter(*mem)(init)
    assert start==(False,)*12
    values=[False,True]
    lookup={(m,k):spec(m,k) for m in product(values,repeat=6) for k in product(values,repeat=7)}
    samples=[(dict(zip(commands,k)),k[:5]+k[-2:],k[5:10]+k[-2:]) for k in product(values,repeat=len(commands))]
    # A held key, including at first scan or on restoration of I0.1, is included in each pattern.
    # Prior Q/text/summary values do not occur in the FC7 RHS set. Only mem can affect the next cycle.
    mget=itemgetter(*mem);get1=itemgetter(*A1);get5=itemgetter(*A5)
    view1=itemgetter(*V1);view5=itemgetter(*V5)
    x=SimpleNamespace(d=init.copy());env=x.d;run=f.run
    seen={start:0};q=deque([start]);total=0;begin=time.monotonic()
    reach=[]
    while q:
        m=q.popleft();old=dict(zip(mem,m));l,r=m[:6],m[6:]
        reach.append([''.join('1' if v else '0' for v in m),seen[m]])
        # Try all ten button levels AND both values of emergency input AND both levels of leave request.
        for updates,k1,k5 in samples:
            env.update(old);env.update(updates)
            run(x)
            a,v=lookup[l,k1];b,w=lookup[r,k5]
            assert env[LEAVE] is False
            assert get1(env)==a and view1(env)==v,(l,k1,get1(env),a,view1(env),v)
            assert get5(env)==b and view5(env)==w,(r,k5,get5(env),b,view5(env),w)
            t=a+b
            if t not in seen:seen[t]=seen[m]+1;q.append(t)
            total+=1
        if len(reach)%200==0:print(len(reach),'states,',total,'transitions',round(time.monotonic()-begin,1),'s',flush=True)
    assert not any(env[k] for k in init if 'PS_' in k)
    # Supplement the reachable-state proof with illegal old direction pairs for each side.
    fault_states=0
    for m,k in lookup:
        if (m[0] and m[1]) or (m[3] and m[4]):
            env.update(zip(mem,m+m));env.update(zip(commands,k[:5]+k[:5]+k[-2:]));run(x)
            a,v=lookup[m,k]
            assert get1(env)==get5(env)==a and view1(env)==view5(env)==v
            fault_states+=1
    csvout(dst/'reachable.csv',[['FF01正反松_ST01上下松_FF05正反松_ST05上下松','最短扫描数']]+reach)
    detail=dict(dataset=data,logic=logic,block=FC,sourceSHA=sig(d/'plc'/(FC+'.xml')),dbSHA=sig(d/'plc'/(DB+'.xml')),interpreter=str(B/'audit_scl38.py'),interpreterSHA=sig(B/'audit_scl38.py'),sclLexemes=len(f.tokens)-1,DBInit=init,keys=commands,reads=sorted(f.reads),writes=sorted(f.writes),memoryOrder=mem,depths=dict(Counter(seen.values())),reachable=len(seen),perState=len(samples),transitions=total,illegalSideCombinations=fault_states,differentFromSpec=0,elapsed=round(time.monotonic()-begin,2),evidence='Offline SCL evaluation. No PLC, PLCSIM, WinCC RT, PS or sensor data.')
    assert total==len(seen)*4096 and len(seen)>100
    dump(dst/'proof.json',detail);print({k:detail[k] for k in ['reachable','perState','transitions','illegalSideCombinations','elapsed','differentFromSpec']})
if __name__=='__main__':exhaustive(*sys.argv[1:])
