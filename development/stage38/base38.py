from pathlib import Path
import sys,hashlib,shutil,json,re
E=Path(__file__).resolve().parent
W=E.parents[1]
T=W/'test_projects'
S=T/'Stage37_Manual'
D=T/'Stage38_Auto'
R=W/'智能仓储单元系统集成1'/'智能仓储单元系统集成1'
A=W/'docs/stage37-manual-20261219'
M=W/'docs/resources/发给学生资料'
def sig(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def hashes(p):return {str(f.relative_to(p)):sig(f) for f in sorted(p.rglob('*')) if f.is_file()}
def write(p,t):
    with p.open('x',encoding='utf-8') as f:f.write(t)
def dump(p,x):write(p,json.dumps(x,indent=2,ensure_ascii=False))
def read(p):return p.read_text(encoding='utf-8-sig')
def load(p):return json.loads(read(p))
def snap():
    return {str(x):hashes(x) for x in (S,R,W/'skills/tia-portal-v16',A/'07-sample-export',A/'07b-sample-logic')}|{'materials':{str(f):sig(f) for f in [M/'位置数据块.pdf',M/'装备产线应用实验指导书-智能仓储单元现场调试.pdf',M/'主要程序文档.docx',T/'Stage37_Manual.zap16']}}
def start():
    d=E/'05-origin'
    assert not any(x.exists() for x in (D,D.with_suffix('.zap16'),d,E/'backup'))
    d.mkdir()
    assert all(not f.is_symlink() and not f.is_junction() for f in S.rglob('*'))
    o=snap()
    dump(d/'hashes.json',o)
    bp=E/'backup'/S.name
    shutil.copytree(S,bp)
    assert hashes(bp)==o[str(S)]==hashes(S)
    shutil.copytree(bp,D)
    assert hashes(D)==o[str(S)]
    (D/(S.name+'.ap16')).rename(D/(D.name+'.ap16'))
    actual=hashes(D)
    actual[S.name+'.ap16']=actual.pop(D.name+'.ap16')
    assert actual==o[str(S)]
    prev=load(A/'03-baselines/originals.json')['sample']['files']
    report=dict(source=str(S),destination=str(D),fileCount=len(actual),backup=str(bp),identicalExceptFilename=True,PEData=actual[r'System\PEData.plf'],samplePEData=prev[r'System\PEData.plf'],sampleSame=prev==o[str(R)],sampleSamePLF=prev[r'System\PEData.plf']==o[str(R)][r'System\PEData.plf'])
    dump(d/'cloning.json',report)
    print(report)
def check(n):
    d=E/n;d.mkdir()
    x=snap();o=load(E/'05-origin/hashes.json')
    r={k:{'count':len(a),'diff':[f for f in set(a)|set(o[k]) if a.get(f)!=o[k].get(f)]} for k,a in x.items()}
    r['backup']=hashes(E/'backup'/S.name)==o[str(S)]
    dump(d/'check.json',r);print(r)
    assert x==o and r['backup']
def plan(n,ops):
    d=E/n
    assert d.parent==E
    d.mkdir()
    for k in ('plc','hmi','idb'):(d/k).mkdir()
    write(d/'plan.ops','\n'.join(ops)+'\n')
    print(n,len(ops))
def baseline(n):
    ls=read(A/'78-final-reopen/plan.ops').replace(str(A/'78-final-reopen'),str(E/n)).splitlines()
    assert all(l.startswith(('get|','dump|','plcs','tos|','blocks|','toparams|','list|','keep|','keepservice|','compilehw|','compilesw|','attrs|','inspect')) or l.startswith('invoke|') and ('|Equals|' in l or '|Export|'+str(E/n) in l) for l in ls)
    plan(n,ls)
def decode(n,out):
    sys.path.insert(0,str(A))
    import decode as old
    old.E=E
    old.decode(n,out)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])

