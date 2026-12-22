"""One-off evidence generation. Calls only explicitly chosen plans using desktop.ps1."""
from pathlib import Path
import os, csv, sys, re, json, zipfile, stat, shutil, hashlib
from xml.etree import ElementTree as ET
E=Path(__file__).resolve().parent
W=E.parents[1]
T=W/'test_projects'
S=T/'Stage38_Auto'
D=T/'Stage39_Conveyor'
G=T/'Stage39_Conveyor_交付'
A=W/'docs/stage37-manual-20261219'
B=W/'docs/stage38-auto-20261219'
R=W/'智能仓储单元系统集成1'/'智能仓储单元系统集成1'
M=W/'docs/resources/发给学生资料'
PS=Path(r'D:\Technomatic\warehouse_digital_twin\FinalDevelopment')
CSV=PS/'FinalDelivery/01_PLC现场工程/OPC_UA/PLC_PS_21点.csv'
C=E/'refcopy/S39_Ref'
orig=E/'backup/07-original/Stage38_Auto.zap16'
def read(p): return p.read_text(encoding='utf-8-sig')
def load(p): return json.loads(read(p))
def write(p,v,encoding='utf-8'):
    with p.open('x',encoding=encoding) as f:f.write(v)
def dump(p,v): write(p,json.dumps(v,ensure_ascii=False,indent=2,default=str))
def sig(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def hashes(p):
    assert p.is_dir()
    return {str(f.relative_to(p)):sig(f) for f in sorted(p.rglob('*')) if f.is_file()}
def csvout(p,rows,delim=','):
    with p.open('x',encoding='utf-8-sig',newline='') as f:csv.writer(f,delimiter=delim).writerows(rows)
def fresh(n):
    d=E/n
    assert d.parent==E and re.fullmatch('[0-9]+[a-zA-Z0-9_-]+',n)
    d.mkdir()
    return d
def snap():
    return {str(k):hashes(k) for k in (R,M,W/'skills/tia-portal-v16',T/'Stage38_Auto_交付')}|{str(k):sig(k) for k in [orig,CSV,T/'Stage38_Auto.zap16',PS/'Stage34/Warehouse34_PLC.psz',PS/'Stage34/Warehouse34.psz']}
def extract(zfile,dest,oldmain):
    assert not dest.exists()
    with zipfile.ZipFile(zfile) as z:
        assert z.testzip() is None
        (main,)=[p for p in z.namelist() if p.lower().endswith('.ap16')]
        assert Path(main).name==oldmain
        files={}
        for f in z.infolist():
            rel=Path(f.filename).relative_to(Path(main).parent)
            assert '..' not in rel.parts and ':' not in str(rel) and not rel.is_absolute() and not stat.S_ISLNK(f.external_attr>>16)
            if not rel.parts:continue
            rel=Path(dest.name+'.ap16') if f.filename==main else rel
            op=(dest/rel).resolve()
            assert op.is_relative_to(dest.resolve())
            if f.is_dir():op.mkdir(exist_ok=True,parents=True);continue
            op.parent.mkdir(exist_ok=True,parents=True)
            data=z.read(f)
            with op.open('xb') as w:w.write(data)
            files[str(rel)]=hashlib.sha256(data).hexdigest()
    assert hashes(dest)==files
    return dict(archive=str(zfile),sha256=sig(zfile),crc='pass',oldmain=main,destination=str(dest),count=len(files),plf=files[r'System\PEData.plf'],files=files)
def start(n):
    assert not any(f.exists() for f in [D,G,C,D.with_suffix('.zap16')])
    assert 'FINAL: IsModified=False borrowed=True' in read(orig.parent/'console.txt')
    assert read(orig.parent/'before.csv')==read(orig.parent/'after.csv')
    assert not any(f.is_junction() or f.is_symlink() for f in R.rglob('*'))
    d=fresh(n)
    h=snap()
    dump(d/'hashes.json',h)
    info=extract(orig,D,'Stage38_Auto.zap16.ap16')
    dump(d/'clone.json',info)
    print({k:v for k,v in info.items() if k!='files'})
    shutil.copytree(R,C)
    assert hashes(C)==h[str(R)]==hashes(R)
    (C/(R.name+'.ap16')).rename(C/(C.name+'.ap16'))
    sh=hashes(C)
    sh[R.name+'.ap16']=sh.pop(C.name+'.ap16')
    assert sh==h[str(R)]
    dump(d/'reference.json',dict(original=R,copy=C,count=len(sh),identical_except_name=True,plf=sh[r'System\PEData.plf']))
    print('Reference project copy',C,len(sh))
def check(n):
    d=fresh(n)
    h=load(E/'08-clone/hashes.json')
    z=snap()
    result={k:v==z[k] for k,v in h.items()}
    print(result);dump(d/'protection.json',result)
    assert all(result.values())
def plan(n,ops):
    d=fresh(n)
    for folder in ('plc','hmi','idb'):(d/folder).mkdir()
    write(d/'plan.ops','\n'.join(ops)+'\n')
    print(n,len(ops))
def ref(n):
    old=A/'07-sample-export'
    ls=read(old/'plan.ops').replace(str(old),str(E/n)).splitlines()
    ls[6:6]=['inspect','plcs','list|keep:pl/BlockGroup/Groups','list|keep:pl/BlockGroup/Blocks','list|keep:pl/TagTableGroup/TagTables','list|keep:pl/TagTableGroup/Groups','list|keep:hmi/ScreenFolder/Screens','list|keep:hmi/TagFolder/TagTables','list|keep:pl/ExternalSourceGroup/ExternalSources']
    plan(n,ls)
def baseline(n):
    old=B/'66-final'
    ls=read(old/'plan.ops').replace(str(old),str(E/n)).splitlines()
    ls=ls[:ls.index('save')]+['get|project/IsModified']
    assert all(l.startswith(('get|','dump|','plcs','tos|','blocks|','toparams|','list|','keep|','keepservice|','compilehw|','compilesw|','attrs|','inspect')) or l.startswith('invoke|') and ('|Equals|' in l or '|Export|'+str(E/n) in l) for l in ls)
    plan(n,ls)
def decode(n,out):
    sys.path.insert(0,str(A))
    import decode as dec
    dec.E=E;dec.decode(n,out)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
