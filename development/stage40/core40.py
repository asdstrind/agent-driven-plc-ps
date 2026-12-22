from pathlib import Path
import json,hashlib,shutil,sys,re,zipfile,csv,os,stat,subprocess,time,math
from copy import deepcopy
from lxml import etree as et
E=Path(__file__).resolve().parent
W=E.parents[1]
T=W/'test_projects'
D=T/'Stage40_Twin'
G=T/'Stage40_Twin_交付'
P=Path(r'D:\Technomatic\warehouse_digital_twin\FinalDevelopment')
S=P/'Stage40'
FD=P/'FinalDelivery'
BK=E/'backup'
A=W/'docs/stage39-conveyor-20261220'
B=W/'docs/stage38-auto-20261219'
L=E/'08-stage39-live'
R=A/'49-read'
sys.path[:0]=[str(A),str(B)]
import core39 as c39,verify39 as v39
from core39 import read,write,dump,sig,hashes,csvout,load,extract
from canonical38 import catalog,canon
from panel39 import obj,at
from protect36 import hardware,delta
def fresh(n):
    out=E/n
    assert out.parent==E and re.fullmatch('[0-9]+[a-zA-Z0-9_-]+',n),n
    out.mkdir()
    return out
def plan(n,ops):
    d=fresh(n)
    for folder in ('plc','hmi','idb'):(d/folder).mkdir()
    write(d/'plan.ops','\n'.join(ops)+'\n')
    print(n,len(ops))
def cmp(a,b,n):
    d=fresh(n)
    x,y=catalog(E/a),catalog(E/b)
    diff=delta(x,y)
    print('XML',len(x),len(y),diff)
    dump(d/'objects.json',dict(left=a,right=b,diff=diff,before=x,after=y))
    r,s=map(hardware,[E/a,E/b])
    for h in [r,s]:
        for k in list(h):
            if 'keep:pl/BlockGroup/Blocks/Find(' in k or 'keep:pl/TagTableGroup/' in k or ('[dump]' in k and 'keep:hmi' in k) or 'keep:bk' in k or 'keep:cm' in k: del h[k]
    for dd,h in ((E/a,r),(E/b,s)):
        log=read(dd/'console.txt')
        for target in ['PLC_1/PLC_1','PLC_1/PLC_1/OPC UA_1']:
            z=[p.split('---- [')[0] for p in log.split('---- [attrs]  '+target+'\n')[1:]]
            x=[[l for l in p.splitlines() if l.startswith('  A ')] for p in z]
            assert len(x)>0 and all(i==x[0] for i in x) and len(x[0])>=24
            h['attrs '+target]=x[0]
        for i in range(3,7):
            part=f'keep:rack/DeviceItems[{i}]/DeviceItems[0]'
            for target in [part,part+'/Addresses[0]']:
                k='[attrnames]  '+target
                h[k]=[x for x in v39.section(log,'attrnames',target).splitlines() if x.startswith('  A ')]
    hd=delta(r,s)
    params={k.split('| ')[-1]:sum(x.startswith('    P[') for x in v) for k,v in s.items() if k.startswith('[toparams]')}
    assert sum(params.values())==911
    print('groups',len(r),len(s),params,hd[:10])
    hdiff={k:[r.get(k),s.get(k)] for k in hd}
    dump(d/'hardware.json',dict(groups=len(r),totalLines=sum(map(len,r.values())),tocounts=params,changed=hdiff))
    csvout(d/'hw.csv',[['组','行数','基线 SHA256','复核 SHA256','一致']]+[[k,len(r.get(k,[])),v39.hashtext('\n'.join(r.get(k,[]))),v39.hashtext('\n'.join(s.get(k,[]))),r.get(k)==s.get(k)] for k in sorted(set(r)|set(s))])
    return diff,hd
def snap():
    roots=[T/'Stage39_Conveyor_交付',W/'skills/tia-portal-v16',P/'Stage34/src',FD/'04_PS虚实同步工程',FD/'05_本机通信测试',FD/'01_PLC现场工程/OPC_UA']
    files=[T/(k+'.zap16') for k in ['Stage38_Auto','Stage39_Conveyor']]+[T/(k+'/'+k+'.ap16') for k in ['Stage38_Auto','Stage39_Conveyor']]+[P/'Stage34'/x for x in ('Warehouse34.psz','Warehouse34_PLC.psz')]+[Path('D:/Technomatic')/s for s in ['Set-OldTime.txt','Restore-CurrentTime.txt']]
    return {str(k):(dict(size=k.stat().st_size,modified_ns=k.stat().st_mtime_ns) if k.suffix=='.ap16' else sig(k)) for k in files}|{str(k):hashes(k) for k in roots}
def clone(n):
    d=fresh(n)
    assert not any(f.exists() for f in [D,G,S,D.with_suffix('.zap16')])
    paths=snap();dump(d/'hashes.json',paths)
    assert catalog(L)==catalog(R) and 'FINAL: IsModified=True borrowed=True' in read(L/'console.txt')
    BK.mkdir()
    arc=T/'Stage39_Conveyor.zap16'
    dest=BK/arc.name
    shutil.copy2(arc,dest)
    assert sig(arc)==sig(dest)
    info=extract(dest,D,'Stage39_Conveyor.ap16')
    dump(d/'clone.json',info)
    print({k:v for k,v in info.items() if k!='files'})
def base(n):
    ls=read(R/'plan.ops').replace(str(R),str(E/n)).splitlines()
    ls+=['attrget|PLC_1/PLC_1|OpcUaPurchasedLicense','keep|cpu|item:PLC_1:PLC_1','keepservice|cm|keep:cpu|LocalCertificateManager','dump|keep:cm/LocalCertificateStore/Certificates[0]','get|project/IsModified']
    plan(n,ls)
def decode(n,out):
    c39.E=E
    c39.decode(n,out)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])

