from make40 import *
from types import SimpleNamespace
from itertools import product
from collections import defaultdict
import ctypes
import integrity39 as ig, audit_scl38 as au
from integrity39 import pages,controls,actions,taglink
from panel39 import HOME
from build39 import prop
from collections import Counter
KEYS=['FF0'+n+k+'Key' for n in '15' for k in ['Fwd','Rev','Stop']]
TEXT=['FF01Text','FF05Text']
SUF='外围接口.'
DEV=[q['name'] for q in POINTS if not q['writable']]
FB=[q['name'] for q in POINTS if q['writable']]
LOCAL='http://www.siemens.com/simatic-s7-opcua'
class Code(au.Scl):
    def atom(self):
        if self.take('-'):
            f=self.atom()
            return lambda x,v:-f(x,v)
        if self.take('MAX'):
            self.pop('(');self.pop('IN1');self.pop(':=');a=self.expr()
            self.pop(',');self.pop('IN2');self.pop(':=');b=self.expr();self.pop(')')
            return lambda x,v:max(a(x,v),b(x,v))
        return super().atom()
au.CASTS['LREAL_TO_REAL']=lambda x:ctypes.c_float(x).value
def dbs(d):
    ig.p=d/'plc';ig.state=lambda _: {}
    return ig.dbs()
def address(lg):
    return {z[0]:z[1:] for z in (r.split('\t') for r in read(lg/'tags-plc.tsv').splitlines())}
def hmitest(out,d,lg):
    import links39 as h
    h.d,h.lg,h.FC,h.BASE,h.keys,h.texts=d,lg,FC,BASE,KEYS,TEXT
    init,types,wr,nos,meta=dbs(d)
    tr=h.tablemap()
    assert len(tr)==72==sum(len(list(obj(f).iter('Hmi.Tag.Tag'))) for f in (d/'hmi').glob('tags-*.xml'))
    trplc=address(lg);assert len(trplc)==83
    tags={};allowed=set()
    rows=[['HMI 变量表','HMI 变量','PLC 符号','位置','数据类型','长度','编码','寻址','采集周期','连接','外部可写']]
    for nm,(tbl,t) in tr.items():
        ty=h.link(t,'DataType');target=h.link(t,'ControllerTag');tags[nm]=target
        assert ty==h.link(t,'HmiDataType')
        assert h.link(t,'Connection')=='HMI_连接_1' and at(t,'AddressAccessMode')=='Symbolic'
        assert at(t,'Coding')==('IEEE754Float' if ty in ('Real','LReal') else 'Binary')
        if ty!='WString':assert int(at(t,'Length'))=={'Real':4,'Bool':1,'DInt':4,'LReal':8}[ty]
        writable=False
        if target in types:
            assert types[target]==(ty+'['+at(t,'Length')+']' if ty=='WString' else ty),(target,ty,types[target])
            loc=nos[target.split('.')[0]];writable=target in wr
            assert meta[target][0]['ExternalAccessible']=='true'
        elif target in trplc:
            loc,pt,tab,w=trplc[target];assert ty==pt
            assert not loc.startswith('%Q') and tab!=TBL
            writable=w=='true'
        else:
            assert ty=='LReal' and target in [a+'axis.ActualPosition' for a in 'xyz']
            loc={'x':'DB1','y':'DB25','z':'DB2'}[target[0]]
        if writable:allowed.add(target)
        if tbl==TAGS or nm.startswith('CV_'):
            assert nm=='CV_'+target.split('.')[1] and target.startswith(SUF) and tbl==TAGS
            assert writable==(target[5:] in KEYS+['LeaveReq']) and loc=='DB14'
        rows.append([tbl,nm,target,loc,ty,at(t,'Length'),at(t,'Coding'),at(t,'AddressAccessMode'),h.link(t,'AcquisitionCycle'),h.link(t,'Connection'),'是' if writable else '否'])
    assert {k for k in tr if k.startswith('CV_')}=={'CV_'+k for k in KEYS+['LeaveReq']+TEXT}
    csvout(out/'tags.csv',rows)
    main=h.allpages(out,tags,allowed)
    old=controls(pages(BASE)[HOME]);home=controls(pages(d)[HOME])
    assert {k for k in home if canon(old[k])!=canon(home[k])}=={'Edition','ToConveyor','Route3'}
    assert set(home)==set(old)
    assert sorted(actions(home['ToConveyor']))==sorted([('Click','ActivateScreen',[FC,'0'])]+[('Press','ResetBit',['CV_'+k]) for k in KEYS])
    cv=controls(pages(d)[FC]);assert len(cv)==18
    for k in KEYS:assert actions(cv[k])==[('Press','SetBit',['CV_'+k]),('Release','ResetBit',['CV_'+k])]
    assert sorted(actions(cv['ToHome']))==sorted([('Click','ActivateScreen',[HOME,'0']),('Press','SetBit',['CV_LeaveReq'])])
    assert all(taglink(cv[k])=='CV_'+k for k in TEXT)
    assert taglink(cv['Estop'])=='急停按钮' and taglink(cv['AutoState'])=='Auto_Running'
    assert {k for k in cv if at(cv[k],'Enabled')=='true' and actions(cv[k])}==set(KEYS+['ToHome'])
    return main
def verifyua(out,d,lg):
    log=read(d/'console.txt')
    a=address(lg)
    assert len(a)==83 and len(POINTS)==26
    root=et.parse(str(d/'NodeSet.xml')).getroot()
    assert root.findall('{*}NamespaceUris/{*}Uri')[2].text==LOCAL
    ua={z.get('NodeId'):z for z in root.findall('{*}UAVariable')}
    assert len(ua)==len(root.findall('{*}UAVariable'))
    rows=[['变量名','PLC 地址','PLC 类型','PS 信号类型','PS Signal Name','方向','NodeId（导出）','命名空间 URI','AccessLevel','用途']]
    uaOut=[];reserved=set()
    for name,(adr,ty,tbl,wr) in a.items():
        if not adr.startswith('%M'):continue
        x=re.fullmatch(r'%M([BDW]?)([0-9]+)(?:\.(\d+))?',adr)
        assert x,adr
        b,l,i=x.groups();off=8*int(l)+int(i or 0)
        bits=set(range(off,off+{'B':8,'D':32,'W':16,'':1}[b]))
        if tbl==TBL:
            assert min(bits)>=600*8 and max(bits)<660*8 and not bits&reserved
            reserved|=bits
        else:assert not bits&set(range(600*8,660*8)),(name,adr)
    for i,p in enumerate(POINTS):
        name=p['name'];node='ns=3;s="'+name+'"';u=ua[node];n=int(u.get('AccessLevel','1'))
        assert u.get('DataType')==p['type'].upper() and n==(3 if p['writable'] else 1)
        assert u.get('BrowseName')=='3:'+name and u.get('ParentNodeId')=='ns=3;s=Memory'
        assert a[name]==[p['address'],p['type'],TBL,str(p['writable']).lower()]
        for k,val in zip(('Name','DataTypeName','LogicalAddress','ExternalAccessible','ExternalVisible','ExternalWritable'),(name,p['type'],p['address'],True,True,p['writable'])):
            assert f"/Find({TBL})/Tags[{i}]/{k}' -> [{val}]" in log,(k,val)
        rows.append([name,p['address'],p['type'],'Input (I)' if n==3 else 'Output (Q)','"'+name+'"','PS → PLC 诊断' if n==3 else 'PLC → PS',node,LOCAL,n,p['comment']])
        uaOut.append({**p,'nodeId':node,'uri':LOCAL,'access':n})
    csvout(out/'PLC_PS_26点.csv',rows)
    dump(out/'nodes.json',uaOut)
    assert set(FB)=={'ActualPosX','ActualPosY','ActualPosZ','PS_Y5'}
    return dict(publish=DEV,feedback=FB,allocatedBits=len(reserved),accessChecked=26,UAAllVariables=len(ua),nativeCertificateSha256=sig(d/'PLC_1.cer'),otherWritable=sum((int(e.get('AccessLevel','1'))&2)>0 for e in ua.values())-4)
def protect(out,d,lg):
    raw=catalog(BASE);cur=catalog(d);assert len(raw)==50 and len(cur)==52
    same=sorted(k for k in raw if raw[k]==cur.get(k))
    assert {k.split('/')[-1] for k in set(raw)-set(same)}=={OLD,DB,'传送带与挡块','Main',HOME} and len(same)==44
    assert {k.split('/')[-1] for k in set(cur)-set(same)}=={FC,DB,TAGS,'Main',HOME,TBL,PSFC}
    rows=[['Stage39 对象','Stage40 对象','变化','原始规范化 SHA256','交付规范化 SHA256']]
    for name in sorted(raw):
        n=name.replace('与挡块','')
        rows.append([name,n,'相同' if name in same else '只更改第八网络并追加第九网络' if n.endswith('Main') else '首页版本与传送带导航' if n.endswith(HOME) else '删除挡块并整理双带控制',raw[name],cur[n]])
    for name in sorted(set(cur)-{r[1] for r in rows[1:]}):rows.append(['',name,'新增',None,cur[name]])
    csvout(out/'objects.csv',rows)
    p=d/'plc';ob=obj(p/'Main.xml');orig=obj(BASE/'plc/Main.xml')
    nets=ob.findall('ObjectList/SW.Blocks.CompileUnit');assert len(nets)==9
    for z in nets[7:]:z.getparent().remove(z)
    orig.find('ObjectList').remove(orig.findall('ObjectList/SW.Blocks.CompileUnit')[-1])
    assert canon(ob)==canon(orig)
    calls=[ig.Ladder(net).block() for net in ig.refxml(p/'Main.xml').iter('FlgNet')]
    assert [r[0] for r in calls]==['三轴使能','按键与反馈','手动控制','自动任务管理','三轴自动定位','出库控制','入库控制',FC,PSFC]
    assert calls[-2:]==[(FC,None,{'en':'@rail'}),(PSFC,None,{'en':'@rail'})]
    assert at(obj(p/(FC+'.xml')),'Number')=='7' and at(obj(p/(PSFC+'.xml')),'Number')=='9'
    assert all(not re.search(r'挡块|ST0[15]|STOP[15]Open|Stop[15]Up|FF0[15]start',read(f)) for q in [p,d/'hmi',d/'idb'] for f in q.glob('*.xml'))
    fq=Code(lg/(PSFC+'.scl'));cb=Code(lg/(FC+'.scl'))
    assert fq.writes==set(DEV) and not set(FB)&fq.reads,(fq.writes,fq.reads)
    assert cb.reads<=({SUF+k for k in KEYS+['LeaveReq']}|{SUF+'FF0'+n+x for n in '15' for x in ('Fwd','Rev','Released')}|{'急停按钮'})
    assert {x for x in cb.writes if not x.startswith(SUF)}==set(ig.CIRCUITS)
    assert {k for k in fq.reads if k.startswith(SUF)}=={SUF+'FF0'+n+x for n in '15' for x in ('Fwd','Rev')}
    for fn,src in [(fq,'S40_Twin.scl'),(cb,'S40_Belts.scl')]:
        assert fn.tokens==list(au.lex(read(E/'14-build'/src).split('\nBEGIN\n')[1].split('\nEND_FUNCTION')[0]))
    owned=defaultdict(set)
    for f in p.glob('*.xml'):
        o=obj(f);nm=at(o,'Name')
        if not o.tag.startswith('SW.Blocks.'):continue
        assert not list(o.iter('{*}Address'))
        for z in o.iter('{*}Access'):
            c=z.find('.//{*}Component')
            if c is not None:owned[c.get('Name')].add(nm)
    assert owned[DB]=={FC,PSFC}
    for k in ig.CIRCUITS:assert owned[k]=={FC}
    for k in DEV:assert owned[k]=={PSFC},(k,owned[k])
    for k in FB:assert not owned[k]
    mem,types,wr,nos,meta=dbs(d)
    per={k:v for k,v in meta.items() if k.startswith(SUF)}
    assert len(per)==15 and nos[DB]=='DB14'
    assert all(v[1]=='NonRetain' and (k in wr)==(k[5:] in KEYS+['LeaveReq']) and (k in cb.writes|cb.reads) for k,v in per.items())
    assert [mem['自动参数.'+k] for k in ['YBack','YFront','Lift','Vx','Vy','Vz']]==[0,5,15,10,5,10]
    assert [mem['自动参数.Rack'+a+'['+str(i)+']'] for a in 'XZ' for i in range(1,5)]==[0,265,568,835,545,415.9,285,154]
    return dict(identical=44,protectedOB1Networks=7,calls=calls,DB14keys=len(per),FC7Reads=sorted(cb.reads),FC7Writes=sorted(cb.writes),FC9Reads=sorted(fq.reads),FC9Writes=sorted(fq.writes),feedbackConsumers=[])
def run(n,x,y):
    out=fresh(n);d=E/x;lg=E/y
    for f in [verifyua,protect,hmitest]:
        q=f(out,d,lg);dump(out/(f.__name__+'.json'),q)
        print(f.__name__,'OK',str(q)[:285])
if __name__=='__main__':run(*sys.argv[1:])

