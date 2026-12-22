"""Compare complete native objects and normalize no program content. Logs are immutable."""
from panel39 import *
from collections import Counter,defaultdict
sys.path.extend([str(B),str(W/'docs/stage36-manual-auto-20261218')])
import protect36 as old
from canonical38 import canon,catalog
from audit_net38 import Ladder,graph,num
from readref import xml as refxml
def section(log,op,key):
    part=log.split('---- ['+op+']  '+key+'\n')
    assert len(part)==2,(op,key,len(part))
    return part[-1].split('---- [')[0]
def vals(log):
    return dict(re.findall(r"^RESULT: get '([^']+)' -> \[(.*)\](?: \(\w+\))?$",log,re.M))
def hashtext(s):return hashlib.sha256(s.encode()).hexdigest()
def hwgroup(p):
    k=old.hardware(p);log=read(p/'console.txt')
    for key in list(k):
        if key.startswith('[get]  keep:pl/TagTableGroup/') or key in ('[dump]  keep:hmi/ScreenFolder','[dump]  keep:hmi/TagFolder','[get]  '+PB+'/Find('+FC+')/Number','[get]  '+PB+'/Find('+DB+')/Number'):
            k.pop(key)
    for target,numrows in [('PLC_1/PLC_1',55),('PLC_1/PLC_1/OPC UA_1',24)]:
        raw=section(log,'attrs',target)
        attrs=[x for x in raw.splitlines() if x.startswith('  A ')]
        assert len(attrs)==numrows
        k['attrs '+target]=attrs
    # Include direct image and module reads. These were collected separately, before any Stage39 import.
    aux=read(E/'14-image/console.txt') if p==BASE else log
    for i in range(3,7):
        part=f'keep:rack/DeviceItems[{i}]/DeviceItems[0]'
        for target in [part,part+'/Addresses[0]']:
            k['[attrnames]  '+target]=[x for x in section(aux,'attrnames',target).splitlines() if x.startswith('  A ')]
        key='[get]  '+part+'/Addresses/Count'
        k[key]=[x for x in section(aux,'get',part+'/Addresses/Count').splitlines() if x.startswith('RESULT: get')]
        assert len(k[key])==1
    return k
def hw(d,lg,out):
    log=read(d/'console.txt');vv=vals(log)
    assert 'BORROWED: False' in log and 'ERROR:' not in log and 'FATAL:' not in log
    assert vv['project/IsSimulationDuringBlockCompilationEnabled']=='True'
    xx,yy=map(hwgroup,[BASE,d])
    diff=old.delta(xx,yy)
    assert not diff,diff[:10]
    rows=[['原生属性或组','行数','Stage38 SHA256','Stage39 SHA256','结果']]
    for k in sorted(xx):rows.append([k,len(xx[k]),hashtext('\n'.join(xx[k])),hashtext('\n'.join(yy[k])),'相同'])
    csvout(out/'groups.csv',rows)
    params=re.findall(r"^    P\[\d+\] '(.+?)' = (\[.*?\]|<null>)",log,re.M)
    perobj={k.split('| ')[-1]:sum(t.startswith('    P[') for t in v) for k,v in yy.items() if k.startswith('[toparams]')}
    assert len(params)==sum(perobj.values())==911 and len(perobj)==4,perobj
    feedback=re.findall(r"^RESULT: invoke .*Interface.*\.Equals\(.*\).*",log,re.M)
    assert len(feedback)==6 and all('True' in k for k in feedback)
    tags={s[0]:s[1:] for s in (z.split('\t') for z in read(lg/'tags-plc.tsv').splitlines())}
    for a,no,inv,minus,neg,plus,pos,i,q in [('x',1,'True','x左限位','%I2.3','x右限位','%I2.5',8,4),('y',25,'True','y后限位','%I3.0','y前限位','%I2.6',28,24),('z',2,'False','z下限位','%I3.3','z上限位','%I3.1',48,44)]:
        assert vv[f'to:PLC_1:{a}axis/Number']==str(no) and vv[f'to:PLC_1:{a}axis/IsConsistent']=='True'
        par='\n'.join(yy['[toparams]  PLC_1 | '+a+'axis'])
        assert f"name='{a}axis' sysLibElement='TO_PositioningAxis' sysLibVersion='4.0' params=186" in log
        for key,v in [('PositionLimits_HW.Active','True'),('PositionLimits_HW.MinSwitchLevel','False'),('PositionLimits_HW.MaxSwitchLevel','False'),('Actor.InverseDirection',inv),('Sensor[1].InverseDirection',inv),('Sensor[1].Type',2),('Mechanics.LeadScrew',10)]:
            assert f"'{key}' = [{v}]" in par,(a,key,v)
        for side,sym,addr in [('Max',plus,pos),('Min',minus,neg)]:
            assert tags[sym][:2]==[addr,'Bool']
            key=f"to:PLC_1:{a}axis/Parameters/Find(_PositionLimits_HW.{side}SwitchAddress)/Value/"
            assert vv[key+"Name"]==sym and vv[key+"LogicalAddress"]==addr
        assert tags[f'{a}axis_Actor_Interface_AddressIn'][:2]==[f'%I{i}.0','"PD_TEL105_IN"']
        assert tags[f'{a}axis_Actor_Interface_AddressOut'][:2]==[f'%Q{q}.0','"PD_TEL105_OUT"']
    assert vv["to:PLC_1:Kinematics_1/Number"]=='19' and vv["to:PLC_1:Kinematics_1/IsConsistent"]=='True'
    return dict(identicalGroups=len(xx),comparedLogLines=sum(map(len,xx.values())),parameters=perobj,total=len(params),actorSensorLinks=feedback,simulationCompileEnabled=True)
def io(d,lg,out):
    log=read(d/'console.txt');v=vals(log)
    intervals=[];raw=[];tags={};cover={}
    assert v[TG+'/Count']=='4'
    def add(name,target,area,start,length,pi,iso,hwid,slot,source):
        proptext=section(log,'dump',target)
        assert 'AddressControllers = [1 items]' in proptext
        assert f'IoType = [{"Input" if area=="I" else "Output"}]' in proptext
        for k,t in [('Length',length),('StartAddress',start)]:assert f'{k} {{set}} = [{t}]' in proptext
        for i in range(start*8,start*8+length):
            assert (area,i) not in cover,(area,i)
            cover[area,i]=[name,i-start*8]
        intervals.append([name,slot,hwid,area,start,length,area+str(start)+'.0',area+str(start+length//8-1)+'.7',pi,iso,'无重叠',source])
    for i in range(3,7):
        base=f'keep:rack/DeviceItems[{i}]';name=v[base+'/Name'];part=base+'/DeviceItems[0]'
        assert v[part+'/Addresses/Count']=='1'
        assert f"ITEM '{name}' pos={i-1} plugged=True type='OrderNumber:" in log
        target=part+'/Addresses[0]'
        attr=dict(re.findall(r'^  A (\w+) = \[(.*?)\]$',section(log,'attrnames',target),re.M))
        hwid=re.search(r'Identifier = \[(\d+)\]',section(log,'dump',part+'/HwIdentifiers[0]'))[1]
        area='I' if i<=4 else 'Q';start=2*((i-3)%2)
        assert attr['IoType']==('Input' if area=='I' else 'Output') and attr['IsochronousMode']=='False'
        assert (int(attr['StartAddress']),attr['Length'],attr['ProcessImage'])==(start,'16','0')
        add(name,target,area,start,16,0,'否',hwid,i-1,'机架模块子项 '+str(i)+' 的 Addresses[0]')
    for a,ib,qb in [('x',8,4),('y',28,24),('z',48,44)]:
        for j,(area,start) in enumerate([('I',ib),('Q',qb)]):
            target=f'item:{a}axis:{a}axis:驱动对象:报文/Addresses[{j}]'
            info=[v[f'{target}/GetAttribute({k})'] for k in ['StartAddress','Length','ProcessImage','IsochronousMode']]
            assert info==[str(start),'160','32768','True']
            add(a+'axis TEL105',target,area,start,160,32768,'是','','','V90 轴报文 Addresses['+str(j)+']')
    assert len(cover)==1024
    csvout(out/'ranges.csv',[['模块或报文','机架槽','HW ID','区','起始字节','位数','首位','末位','过程映像原值','等时','区间比较','原生读取位置']]+intervals)
    owners={};source={}
    for file in sorted((d/'plc').glob('tags-*.xml')):
        t=obj(file);table=at(t,'Name');idx=int(file.stem[-1])
        assert v[f'{TG}[{idx}]/Name']==table
        base=TG+'/Find('+table+')';assert v[base+'/Name']==table
        tt=list(t.iter('SW.Tags.PlcTag'));assert int(v[base+'/Tags/Count'])==len(tt)
        for j,c in enumerate(tt):
            nm,ty,addr=tuple(at(c,k) for k in ('Name','DataTypeName','LogicalAddress'))
            assert [v[f'{base}/Tags[{j}]/'+k] for k in ('Name','DataTypeName','LogicalAddress')]==[nm,ty,addr]
            area,bi,bit=re.fullmatch(r'%([IQM])(\d+)\.([0-7])',addr).groups();ofs=int(bi)*8+int(bit)
            width=1 if ty=='Bool' else 160
            assert width==1 or ty in ['"PD_TEL105_IN"','"PD_TEL105_OUT"']
            for i in range(ofs,ofs+width):
                assert (area,i) not in owners
                owners[area,i]=nm
                if area!='M':assert (area,i) in cover and cover[area,i][0]==cover[area,ofs][0]
            module,channel=cover.get((area,ofs),('M 区',''))
            assert nm not in tags;tags[nm]=addr
            wr=at(c,'ExternalWritable')
            raw.append([table,nm,ty,addr,width,module,channel if width==1 else '',wr,'3 项属性与 XML 相同'])
            if nm in CIRCUITS:
                assert area=='Q' and addr==CIRCUITS[nm] and channel==int(bit) and module=='DQ 16x24VDC/0.5A HF_2' and wr=='false'
                assert table==TNEW and at(c,'ExternalVisible')==at(c,'ExternalAccessible')=='false'
                assert 'FC7 唯一写入' in c.findtext('.//MultilingualTextItem/AttributeList/Text')
                source[nm]=[addr,module,channel]
    assert len(raw)==57 and len(source)==4 and len(set(tags.values()))==57
    assert tags['急停按钮']=='%I0.1' and tags['使能按钮']=='%M63.0'
    csvout(out/'tags.csv',[['变量表','符号','类型','逻辑地址','占用位数','模块','通道','可由外部写入','直接读取']]+raw)
    areaRows=[]
    for area in 'IQ':
        for i in range(32):
            nm=owners.get((area,i),'');m,c=cover[area,i];a=f'%{area}{i//8}.{i%8}'
            desc='仅 FC7 采样急停' if a=='%I0.1' else 'FC7 唯一方向输出' if nm in CIRCUITS else '有候选声明，未绑定' if a=='%Q2.3' else '外围不使用'
            areaRows.append([a,m,c,nm or '本工程未声明',desc])
    csvout(out/'rack.csv',[['地址','硬件模块','通道','原生 PLC 符号','Stage39 外围用途']]+areaRows)
    return dict(tags=len(tags),attributes=3*len(raw),ranges=len(intervals),mappedBits=len(cover),collisions=0,outputs=source)

