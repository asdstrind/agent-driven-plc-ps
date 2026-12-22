"""Validate SimaticML, exported HMI and live hardware evidence, without writing any PLC or HMI."""
from decode import *
import syntax36 as sy
import protect36 as cmp
from collections import defaultdict,Counter
import csv
at=decoder.at
def root(f):return decoder.tree(f).getroot()[-1]
def digest(b):return hashlib.sha256(b).hexdigest()
def csvsave(f,headers,rows):
    with f.open('x',encoding='utf-8-sig',newline='') as fp:
        w=csv.writer(fp);w.writerow(headers);w.writerows(rows)
def hash_obj(b):return digest(decoder.canon(b))
def objmap(d):
    res={}
    for group in ['plc','hmi','idb']:
        for f in (d/group).glob('*.xml'):
            b=root(f)
            k=group+'/'+b.tag+'/'+at(b,'Name')
            assert k not in res
            res[k]=hash_obj(b)
    if (d/'global.xml').is_file():res['global']=hash_obj(root(d/'global.xml'))
    return res
def objlines(s):return digest(('\n'.join(s)).encode())
def hardware(d,out):
    log=read(d);o=cmp.hardware(E/'14a-36-hardware');v=cmp.hardware(d)
    assert len(o)==191
    assert all(v[k]==i for k,i in o.items()),[k for k in o if o[k]!=v.get(k)]
    assert sum('P[' in ln for k,ls in o.items() if k.startswith('[toparams]') for ln in ls)==911
    eq=[line for line in log.splitlines() if line.startswith('RESULT: invoke') and '.Equals(@item:' in line and '/InputOutputModule' in line]
    assert len(eq)==6 and all('[True]' in line for line in eq),eq
    rows=[[k,len(o[k]),objlines(o[k]),objlines(v[k]),'相同'] for k in sorted(o)]
    for obj,count in [('PLC_1/PLC_1',55),('PLC_1/PLC_1/OPC UA_1',24)]:
        attrs=lambda st: [x for x in st.split('---- [attrs]  '+obj+'\n')[-1].split('---- [')[0].splitlines() if x.startswith('  A ')]
        a,b=attrs(read('17-36-opc')),attrs(log)
        assert a==b and len(a)==count
        rows.append([obj,len(a),objlines(a),objlines(b),'相同'])
    k='[dump]  item:PLC_1:PLC_1:OPC UA_1/GetAttribute(OpcUaServerCertificate)'
    c=cmp.hardware(E/'18-36-hmi')[k]
    assert c==v[k]
    rows.append([k,len(c),objlines(c),objlines(v[k]),'相同'])
    csvsave(out/'hardware.csv',['原生读回项目','行数','Stage36 SHA256','本次 SHA256','比较'],rows)
    for x,n,i,q in zip('xyz',(1,25,2),(8,28,48),(4,24,44)):
        assert f"to:PLC_1:{x}axis/Number' -> [{n}]" in log and f"to:PLC_1:{x}axis/IsConsistent' -> [True]" in log
        assert f"name='{x}axis' sysLibElement='TO_PositioningAxis' sysLibVersion='4.0' params=186" in log
        params='\n'.join(v['[toparams]  PLC_1 | '+x+'axis'])
        for a,b in [('Sensor[1].Type','2'),('Sensor[1].System','1'),('PositionLimits_HW.Active','True'),('PositionLimits_HW.MinSwitchLevel','False'),('PositionLimits_HW.MaxSwitchLevel','False'),('PositionLimits_SW.Active','False'),('Mechanics.LeadScrew','10')]:assert "'%s' = [%s]"%(a,b) in params
        for direct,addr in [('In','%I'+str(i)+'.0'),('Out','%Q'+str(q)+'.0')]:
            assert decoder.ptags(d)[x+'axis_Actor_Interface_Address'+direct][0]==addr
    assert "to:PLC_1:Kinematics_1/Number' -> [19]" in log and "to:PLC_1:Kinematics_1/IsConsistent' -> [True]" in log
    assert "get 'project/IsSimulationDuringBlockCompilationEnabled' -> [False]" in log
    return {'identical_native_groups':len(o),'native_lines':sum(map(len,o.values())),'technology_parameters':911,'drive_and_encoder_matches':6,'cpu':55,'opcua':24,'certificate_metadata_equal':True}
def compile_result(d):
    log=read(d)
    assert 'BORROWED: False' in log and 'borrowed=False' in log
    assert not re.search('^ERROR|MSG Error',log,re.M)
    c=re.findall(r"^RESULT: compile(sw|hw) device='(.*?)' State=([A-Za-z]+) Errors=(\d+) Warnings=(\d+)",log,re.M)
    assert [t[:2] for t in c]==[('sw','PLC_1'),('hw','PLC_1'),('hw','HMI_1')] and all(t[3]=='0' for t in c)
    assert c[0][-1]==c[-1][-1]=='0' and c[1][-1] in ('0','5')
    assert "Number of tags used: 40." in log
    return c
def compare_db(d,out,base='54-formal-reopen'):
    a=objmap(E/base);b=objmap(d)
    assert set(a)==set(b) and len(a)==28,(len(a),len(b))
    diff=sorted(k for k in a if a[k]!=b[k])
    assert len(diff)==12 and all(k.startswith('idb/') for k in diff),diff
    for pf in (d/'idb').glob('*.xml'):
        inst=root(pf);name=at(inst,'Name');key='idb/'+inst.tag+'/'+name
        assert at(inst,'DBAccessibleFromOPCUA')=='false'
        inst.find('AttributeList/DBAccessibleFromOPCUA').text='true'
        assert hash_obj(inst)==a[key],name
    out.mkdir()
    csvsave(out/'changes.csv',['名称',base,d.name,'变化'],[[k,a[k],b[k],'仅 DBAccessibleFromOPCUA 由真改为假' if k in diff else '相同'] for k in sorted(a)])
    save(out/'summary.json',{'old':base,'current':d.name,'checked':len(a),'changes_only_to_DBAccessibleFromOPCUA':diff,'hw':hardware(d,out)})
    print('Only DBAccessibleFromOPCUA changed for 12 instances. HW, TO, OPC and other XML unchanged.')
def xml_verify(d,out,ref):
    o=objmap(E/'15-36-export');cur=objmap(d)
    keep=sorted(k for k in cur if k.startswith(('plc/SW.Blocks.OB/MC-','plc/SW.Tags.PlcTagTable/')) and not k.endswith('/手动指令'))
    assert len(keep)==5 and all(o[k]==cur[k] for k in keep),keep
    vals=objmap(E/ref)
    assert cur==vals and len(cur)==28,cmp.delta(cur,vals)
    csvsave(out/'native-xml.csv',['对象','导出对象 C14N SHA256',ref+' 一致','现场基线保护对象'],[[k,cur[k],'是','是' if k in keep else ''] for k in sorted(cur)])
    return {'objects':len(vals),'equal_to':ref,'retained':keep}
if __name__=='__main__' and sys.argv[1]=='compare':
    compare_db(E/sys.argv[2],E/sys.argv[3])
    sys.exit(0)
axes='XYZ'
TOdb=dict(zip(axes,[1,25,2]))
to={a:a.lower()+'axis [DB'+str(n)+']' for a,n in TOdb.items()}
types={'Power':'MC_POWER','Reset':'MC_RESET','Home':'MC_HOME','Jog':'MC_MOVEJOG'}
ids={a+'_'+k:(20+10*i+j,t) for i,a in enumerate(axes) for j,(k,t) in enumerate(types.items())}
limits={'X':[('x左限位','%I2.3'),('x右限位','%I2.5')],'Y':[('y前限位','%I2.6'),('y后限位','%I3.0')],'Z':[('z上限位','%I3.1'),('z下限位','%I3.3')]}
def allPLC(d):
    log=read(d)
    checks={HS:2,HT:1,TAGS:4,P+'BlockGroup/SystemBlockGroups':1,P+'BlockGroup/Groups':0,P+'BlockGroup/SystemBlockGroups[0]/Groups':1,S:16,EXT:0,P+'TagTableGroup/Groups':0,P+'TypeGroup/Types':0,P+'WatchAndForceTableGroup/WatchTables':0}
    for obj,c in checks.items():assert "RESULT: list '%s' count=%d\n"%(obj,c) in log,(obj,c)
    for name in ('ScreenTemplates','ScreenPopups','ScreenSlideins','VBScripts','WatchTables','ExternalSources','Entries'):
        assert ' '+name+' = [0 items]' in log,name
    actual={at(root(f),'Name'):(root(f).tag.split('.')[-1],int(at(root(f),'Number')),at(root(f),'ProgrammingLanguage')) for f in (d/'plc').glob('*.xml') if not f.name.startswith('tags-')}
    blocks={'Main':('OB',1,'LAD'),'三轴使能':('FC',1,'LAD'),'手动控制':('FC',2,'LAD'),'按键与反馈':('FC',3,'SCL'),'轴速度':('GlobalDB',10,'DB'),'手动状态':('GlobalDB',11,'DB'),'MC-Servo':('OB',91,'LAD'),'MC-Interpolator':('OB',92,'LAD')}
    assert actual==blocks
    assert Counter(re.findall(r"^  BLOCK '([^']+)' number=",log,re.M))==Counter(blocks.keys())
    sysnames=re.findall(r"^RESULT: get '"+re.escape(S)+r"\[\d+\]/Name' -> \[([^\]]+)\]",log,re.M)
    assert Counter(sysnames)==Counter(list(ids)+list(types.values())),sysnames
    ins={}
    for f in (d/'idb').glob('*.xml'):
        b=root(f);name=at(b,'Name')
        assert b.tag=='SW.Blocks.InstanceDB' and name not in ins
        assert at(b,'OfSystemLibVersion')=='4.0' and at(b,'InstanceOfName')==at(b,'OfSystemLibElement')
        assert at(b,'DBAccessibleFromOPCUA')=='false' and at(b,'AutoNumber')=='false'
        assert b.find('.//{*}Section[@Name="Input"]/{*}Member[@Name="Axis"]').get('Version')=='4.0'
        ins[name]=(int(at(b,'Number')),at(b,'InstanceOfName'))
        outs={m.get('Name'):m.get('Datatype') for m in b.findall('.//{*}Section[@Name="Output"]/{*}Member')}
        for pin in ['Busy','Error','ErrorId','Status' if name.endswith('Power') else 'InVelocity' if name.endswith('Jog') else 'Done']:assert outs[pin]==('Word' if pin=='ErrorId' else 'Bool')
    assert ins==ids
    app={k:decoder.plc(d,k) for k in ('Main','三轴使能','手动控制','按键与反馈')}
    assert sy.nets(app['Main'])==[(i,n,'',{'en':['TRUE']}) for i,n in enumerate(['三轴使能','按键与反馈','手动控制'],1)]
    assert len(app['Main'].findall('.//{*}CallInfo'))==3 and not app['Main'].findall('.//{*}Part')
    assert [n.get('BlockType') for n in app['Main'].findall('.//{*}CallInfo')]==['FC']*3
    expected=Counter({'Contact':30,'Coil':2,'O':1,'MC_POWER':3,'MC_RESET':3,'MC_HOME':3,'MC_MOVEJOG':3})
    assert Counter(u.get('Name') for k in app.values() for u in k.findall('.//{*}Part'))==expected
    assert not any(app[k].findall('.//{*}Call') for k in ('三轴使能','手动控制'))
    assert all(t.get('Version')=='4.0' for k in app.values() for t in k.findall('.//{*}Part') if t.get('Name','').startswith('MC_'))
    pwr=sy.nets(app['三轴使能']);man=sy.nets(app['手动控制'])
    assert Counter((i,typ) for n,typ,i,m in pwr+man)==Counter((i,t) for i,(num,t) in ids.items())
    rows=[]
    for n,typ,i,m in pwr+man:
        a=i[0];x=a.lower();j=axes.index(a)
        assert m['Axis']==[x+'axis'] and m['en']==['TRUE']
        if typ=='MC_POWER':
            assert n==3+j and m['Enable']==['手动状态.EnableCmd'] and m['Status']==['手动状态.'+a+'Enabled'] and m['StartMode']==['1'] and m['StopMode']==['0']
        if typ=='MC_RESET':assert n==1+3*j and m['Execute']==['手动状态.Ack'] and m['Restart']==['false']
        if typ=='MC_HOME':assert n==2+3*j and m['Execute']==['手动状态.'+a+'Zero'] and m['Mode']==['7'] and m['Position']==['0.0']
        if typ=='MC_MOVEJOG':
            assert n==3+3*j and m['Velocity']==['轴速度.v'+x] and m['PositionControlled']==['true']
            assert m['JogForward']==['手动状态.'+a+'JogF',x+'Forward','!'+x+'Backward','使能按钮']
            assert m['JogBackward']==['手动状态.'+a+'JogB',x+'Backward','!'+x+'Forward','使能按钮']
            assert [m[k][0] for k in ('Acceleration','Deceleration','Jerk')]==(['80.0','80.0','800.0'] if a=='Y' else ['-1.0']*3)
        for pin,sig in m.items():rows.append(['FC1' if typ=='MC_POWER' else 'FC2',n,typ,'4.0',i,'DB'+str(ids[i][0]),to[a],pin,' AND '.join(sig)])
    return blocks,app,rows
mcmd={'使能按钮':'%M63.0','面板复位':'%M63.2'}
inputs={'自动手动':'%I0.0','急停按钮':'%I0.1','复位按钮':'%I0.4'}
for j,a in enumerate(axes):
    x=a.lower()
    mcmd.update({x+'Forward':f'%M61.{2*j}',x+'Backward':f'%M61.{2*j+1}',x+'SetHome':f'%M60.{j}'})
    inputs.update(limits[a])
def refs(d,app,pins,out):
    pt=decoder.ptags(d)
    assert len(pt)==57 and len(set(t[0] for t in pt.values()))==57
    assert {n:i[0] for n,i in pt.items() if i[0].startswith('%M')}==mcmd
    for k,adr in dict(**inputs,**mcmd,启动按钮='%I0.2',停止按钮='%I0.3').items():
        assert pt[k][:2]==(adr,'Bool') and pt[k][-1]==('true' if k in mcmd else 'false')
    log=read(d)
    for a in axes:
        for typ,(key,addr) in zip(('Max','Min'),limits[a]):
            needle='to:PLC_1:'+a.lower()+'axis/Parameters/Find(_PositionLimits_HW.'+typ+'SwitchAddress)/Value/'
            assert needle+"Name' -> ["+key+']' in log and needle+"LogicalAddress' -> ["+addr+']' in log
    # Derive reads and writes from parsed networks, not from comments or text searches.
    entries=[]
    def add(tag,way,unit,what):
        if tag.startswith('#'):return
        assert tag in pt or tag.startswith(('手动状态.','轴速度.')) or tag.split('.')[0] in ids or tag.split('.')[0] in ['xaxis','yaxis','zaxis'],tag
        entries.append((tag,pt[tag][0] if tag in pt else '',way,unit,what))
    for fc,title in [('FC1','三轴使能'),('FC2','手动控制')]:
        for nw,i,kind,links in decoder.lad(app[title]):
            if kind in ('!Contact','Contact','Coil'):
                add(links['operand'],'写' if kind=='Coil' else '读',fc+' NW'+str(nw),kind)
    for fc,nw,mc,version,db,num,axis,pin,tag in pins:
        if pin in ('Execute','Enable','Status','Velocity','Axis'):
            add(tag,'写' if pin=='Status' else ('轴引用' if pin=='Axis' else '读'),fc+' NW'+str(nw),db+'.'+pin)
    src=sy.full(d)['按键与反馈']
    for q in sy.walk(src):
        if q.k in ('var','put'):add(q.v,'读' if q.k=='var' else '写','FC3 L'+str(q.line),'按键与反馈')
        if q.k=='call' and q.v=='手动状态.KeyTimer.TON':add('手动状态.KeyTimer','计时','FC3 L'+str(q.line),'TON')
    assert set(t[0] for t in entries if t[0] in pt)==set(inputs)|set(mcmd)
    assert not any(t[0] in pt and t[2]!='读' for t in entries)
    assert all(t[0].startswith('手动状态.') for t in entries if t[2]=='写')
    count=Counter(t[0] for t in entries if t[2]=='写')
    required={'手动状态.'+m.get('Name') for m in decoder.plc(d,'手动状态').findall('.//{*}Section[@Name="Static"]/{*}Member') if m.get('Name') not in ('HmiCoord','KeyTimer')}
    assert set(count)==required and all(num==(5 if k.endswith('Code') else 1) for k,num in count.items())
    assert len([a for a in src if a.k=='if'])==3
    csvsave(out/'plc-cross.csv',['PLC 符号','地址','访问','位置（FC3 为导出源码行）','功能'],sorted(entries))
    csvsave(out/'mc-pins.csv',['程序块','网络','运动指令','版本','实例','编号','工艺对象','引脚','直接接线或触点链'],pins)
    return {'ref_rows':len(entries),'MC_pins':len(pins),'M':len(mcmd),'distinct_DI':len(inputs),'M_writes':0,'Q_writes':0,'I0.2_I0.3_reads':0,'enable_switch_read_locations':[t[3]for t in entries if t[0]=='使能按钮'],'DB11_assignments':count}
def permissions(d):
    data={}
    for f in (d/'plc').glob('tags-*.xml'):
        for m in root(f).iter('SW.Tags.PlcTag'):
            data[at(m,'Name')]=(at(m,'LogicalAddress'),at(m,'DataTypeName'),*[at(m,k)=='true' for k in ('ExternalAccessible','ExternalVisible','ExternalWritable')])
    for name in ('手动状态','轴速度'):
        b=decoder.plc(d,name)
        assert at(b,'DBAccessibleFromOPCUA')=='false' and at(b,'MemoryLayout')=='Optimized'
        for m in b.findall('.//{*}Section[@Name="Static"]/{*}Member'):
            fields={a.get('Name'):a.text=='true' for a in m.findall('{*}AttributeList/{*}BooleanAttribute')}
            k=m.get('Name')
            assert fields['ExternalWritable']==(name=='轴速度' or k=='HmiCoord')
            data[name+'.'+k]=('DB'+at(b,'Number')+'.'+k,m.get('Datatype'),*[fields[a] for a in ('ExternalAccessible','ExternalVisible','ExternalWritable')])
    assert data['手动状态.HmiCoord']==('DB11.HmiCoord','Word',True,True,True)
    return data
def hmi_spec():
    # Independent functional requirements, no references to builder files.
    spec={}
    def put(obj,tag,plc,typ,action,path,response,cycle=500):
        assert obj not in spec
        spec[obj]=(tag,plc,typ,action,path,response,str(cycle)+' ms')
    put('EnableRequest','使能按钮','使能按钮','Bool','开关过程值','FC1 NW1/2 → DB11.EnableCmd → NW3/4/5 → X/Y/Z_Power.Enable (DB20/30/40)','x/y/zaxis DB1/25/2 → 各自 Status → DB11.X/Y/ZEnabled',100)
    put('AlarmAck','面板复位','面板复位','Bool','瞬时','FC3 与 %I0.4 合并取沿 → DB11.Ack → FC2 NW1/4/7 → X/Y/Z_Reset.Execute (DB21/31/41)','x/y/zaxis DB1/25/2 → Done / Error / ErrorId，Restart=FALSE',100)
    for o in ('Mode','Dial'):put(o,'自动手动','自动手动','Bool','显示','实体旋钮 → FC1 NW1 与 FC3','0 自动、1 手动',100)
    for o in ('Estop','EstopInput'):put(o,'急停按钮','急停按钮','Bool','显示','急停反馈 → FC1 NW1 与 FC3','0 按下或回路不健康、1 释放',100)
    for o,tag,desc in [('RearmHint','Reopen','开关为 ON 且请求未受理'),('HeldHint','HeldTooLong','长按期间面板生命位超过 3 s 不变'),('OneKey','Conflict','多动作键同时为真')]:
        put(o,tag,'手动状态.'+tag,'Bool','显示','FC3 → DB11',desc)
    for j,a in enumerate(axes):
        x=a.lower();jog=f'FC2 NW{3+3*j} → {a}_Jog (DB{23+10*j})'
        for k,sig in [('Forward','F'),('Backward','B')]:
            nm=x+k
            put(nm,nm,nm,'Bool','瞬时',f'FC3 → DB11.{a}Jog{sig} → {jog}.Jog{k}',to[a]+' → ActualPosition、Busy、Error、ErrorId',100)
        nm=x+'SetHome'
        put(nm,nm,nm,'Bool','瞬时',f'FC3 → DB11.{a}Zero → FC2 NW{2+3*j} → {a}_Home (DB{22+10*j}).Execute，Mode 7',to[a]+' → Done、Error、ActualPosition',100)
        put(x+'Speed','v'+x,'轴速度.v'+x,'Real','数值输入','FC3 检查范围 → '+jog+'.Velocity',to[a]+'，单位 mm/s')
        put(x+'Actual',x+'Position',x+'axis.ActualPosition','LReal','坐标','TO 直接读取，不经中间副本',to[a]+'，单位 mm',100)
        for k,s,ty,source,desc in [
            ('State','Enabled','Bool',f'FC1 NW{j+3} → {a}_Power (DB{20+10*j}).Status','实际使能'),
            ('Fault','Error','Bool','FC3 ← StatusWord.%X1 或本轴 4 个 MC.Error','当前错误'),
            ('Valid','SpeedOK','Bool','FC3 ← 轴速度.v'+x,'速度是否在范围内'),
            ('Done','ZeroDone','Bool',f'FC3 ← {a}_Home.Done','最近一次置零完成提示'),
            ('LastID','Code','DInt','FC3 ← Power / Reset / Home / Jog.ErrorId','最近指令错误号（十进制）'),
            ('TOID','Alarm','DInt',f'FC3 ← {x}axis.ErrorDetail.Number','工艺报警号（十进制）')]:
            put(a+k,a+s,'手动状态.'+a+s,ty,'编号' if ty=='DInt' else '显示',source,to[a]+' · '+desc)
    return spec
def hmi(d,out):
    access=permissions(d)
    expected=hmi_spec(); seen=set()
    ht=decoder.htags(d)
    assert len(ht)==40 and set(ht)=={v[0] for v in expected.values()}
    ts=root(d/'hmi/tags-0.xml')
    assert not ts.findall('.//Hmi.Event.Event')
    for t in ts.iter('Hmi.Tag.Tag'):
        tag=at(t,'Name');plc,ty,conn,table,mode,cycle=ht[tag]
        assert (conn,table,mode)==('HMI_连接_1','默认变量表','Symbolic')
        assert ty==t.findtext('LinkList/HmiDataType/Name')
        assert (at(t,'Coding'),at(t,'Length'))=={'LReal':('IEEE754Float','8'),'Real':('IEEE754Float','4'),'Bool':('Binary','1'),'DInt':('Binary','4')}[ty]
        assert not at(t,'LogicalAddress') and not at(t,'SubstituteValue') and at(t,'SubstituteValueUsage')=='None'
        assert not at(t,'StartValue') and at(t,'LinearScaling')=='false' and at(t,'UseMultiplexing')=='false' and at(t,'Persistency')=='false'
    assert not root(d/'global.xml').findall('.//Hmi.Event.Event')
    buttons={k:v[0] for k,v in expected.items() if v[3]=='瞬时'}
    assert set(buttons.values())==set(mcmd)-{'使能按钮'}
    active=set();events=[];mapping=[];nobj={};ec=0
    for f in sorted((d/'hmi').glob('screen-*.xml')):
        b=root(f);screen=at(b,'Name')
        assert [at(b,'Width'),at(b,'Height')]==['800','480']
        assert at(b,'Number')=={'进入系统':'1','手动控制':'2'}[screen]
        geometry={};nc=0
        for w in b.findall('.//*[@CompositionName="ScreenItems"]'):
            v=decoder.widget(w);o=v['obj'];vis=v['enabled']=='true'
            assert o not in geometry
            x,y,width,height=v['box']
            assert 0<=x<=800-width and 0<=y<=480-height and width>0 and height>0
            for left,top,right,bot in geometry.values():assert max(x,left)>=min(x+width,right) or max(y,top)>=min(y+height,bot)
            geometry[o]=(x,y,x+width,y+height)
            assert not w.findtext('LinkList/Authorization/Name')
            if vis:active.add(o)
            for event in w.findall('.//Hmi.Event.Event'):
                assert at(event,'Name') and len(event.findall('.//Hmi.Event.FunctionListEntry'))>0
                ec+=1
            for ev,fn,param in v['events']:
                assert ev and fn and param and all(param)
                events.append([screen,o,ev,fn,','.join(param)]);nc+=1
            if o in ('ToHome','ToManual'):
                assert vis and v['ty']=='Button' and not v['tags']
                dest='手动控制' if screen=='进入系统' else '进入系统'
                assert o==('ToHome' if dest=='进入系统' else 'ToManual')
                assert Counter((e,n,tuple(z)) for e,n,z in v['events'])==Counter([('Click','ActivateScreen',(dest,'0'))]+[('Press','ResetBit',(t,)) for t in buttons.values()])
                continue
            if o not in expected:
                assert v['ty']=='TextField' and not v['events'] and not v['tags'] and not vis and v['text'],v
                continue
            assert o not in seen
            assert (screen=='进入系统')==(o in ['Mode','Estop'])
            seen.add(o)
            tag,plc,ty,what,path,feed,cycle=expected[o]
            assert (plc,ty,cycle)==(ht[tag][0],ht[tag][1],ht[tag][5])
            assert vis==(what in ['开关过程值','瞬时','数值输入'])
            if what=='瞬时':
                assert v['ty']=='Button' and not v['tags']
                assert v['events']==[('Press','SetBit',[tag]),('Release','ResetBit',[tag])]
                action='按下 SetBit，释放 ResetBit'
            else:
                assert v['tags']==[tag] and not v['events']
                assert v['mode']=={'开关过程值':'Switch','显示':'TextSwitchButton','数值输入':'InOutput','编号':'Output','坐标':'Output'}[what]
                if what in ['数值输入','编号','坐标']:
                    assert v['ty']=='IOField' and at(w,'FormatPattern')=={'数值输入':'99.9','坐标':'s9999.999','编号':'99999'}[what]
                else:assert v['ty']=='Switch'
                action=what
            if what=='坐标':
                assert plc==o[0]+'axis.ActualPosition' and not vis
                addr='DB'+str(TOdb[o[0].upper()])+'.ActualPosition';perm='TO 符号，画面只读'
            else:
                addr,dtype,accessible,visible,write=access[plc]
                assert dtype==ty and accessible and visible and write==vis,(o,access[plc])
                perm='可读写' if write else '只读'
            mapping.append([screen,o,v['text'] or action,tag,plc,addr,ty,perm,action,cycle,ht[tag][2],path,feed])
        assert nc==len(b.findall('.//Hmi.Event.FunctionListEntry'))
        nobj[screen]=len(geometry)
    assert seen==set(expected) and len(events)==42 and ec==24
    assert active==set(buttons)|{'ToHome','ToManual','EnableRequest','xSpeed','ySpeed','zSpeed'}
    assert nobj=={'进入系统':19,'手动控制':57}
    csvsave(out/'hmi-events.csv',['画面','控件','事件','函数','参数'],events)
    mapping+= [['进入系统','ToManual','进入手动控制','共用 10 个瞬时位','见事件明细','M60 / M61 / M63.2','Bool','仅清瞬时位','Press 清位，Click 跳转','事件','HMI_连接_1','切换到手动控制','保持 M63.0'],
               ['手动控制','ToHome','返回首页','共用 10 个瞬时位','见事件明细','M60 / M61 / M63.2','Bool','仅清瞬时位','Press 清位，Click 跳转','事件','HMI_连接_1','切换到进入系统','保持 M63.0'],
               ['连接','区域指针','协调','非画面变量','手动状态.HmiCoord','DB11.HmiCoord','Word','面板写','连续 1 字','固有周期','HMI_连接_1','FC3 → 位 2 → KeyTimer.TON','只监测按住期间失联']]
    csvsave(out/'hmi-binding.csv',['画面','控件','标题或显示','HMI 变量','PLC 符号','PLC 地址或优化成员','类型','权限','事件或功能','采集','连接','执行路径或数据源','工艺对象及反馈'],mapping)
    return {'tag_count':len(ht),'screen_controls':nobj,'touch_controls':sorted(active),'event_count':ec,'actions':len(events),'momentary':len(buttons),'non_tag_actions':'two navigation buttons and one coordination word (GUI only)','invalid_binding':0,'empty_event':0,'overlap':0}

def audit(d,out,ref):
    assert d.exists() and d.parent==out.parent==E
    out.mkdir()
    bc,app,pins=allPLC(d)
    v={'source':d.name,'compile':compile_result(d),'hardware':hardware(d,out),'xml':xml_verify(d,out,ref),'blocks':bc,'refs':refs(d,app,pins,out),'hmi':hmi(d,out)}
    save(out/'result.json',v)
    print(d.name,v['compile'],v['hardware'],v['xml'],v['refs']['ref_rows'],v['hmi'])
if __name__=='__main__':
    audit(E/sys.argv[1],E/sys.argv[2],sys.argv[3])

