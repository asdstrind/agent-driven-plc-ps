"""Stage37 native PLC definitions. Apply only to an isolated, cleared source with intact motion configuration."""
from clean import *
from itertools import count
sys.path.insert(0,str(W/'tools/tia-v16/examples/manual-control'))
import gen_manual_lad as gl
import subprocess
argsAxis={'X':('x左限位','x右限位',10,20),'Y':('y前限位','y后限位',5,10),'Z':('z上限位','z下限位',10,20)}
kinds={'Power':'MC_POWER','Reset':'MC_RESET','Home':'MC_HOME','Jog':'MC_MOVEJOG'}
names={a:{k:a+'_'+k for k in kinds} for a in argsAxis}
ids={names[a][k]: (20+10*i+j,t) for i,a in enumerate(argsAxis) for j,(k,t) in enumerate(kinds.items())}
assert len(set(x[0] for x in ids.values()))==12 and all(x[0] not in (1,2,19,25) for x in ids.values())
def instances(d):
    lines=[]
    for name,(num,typ) in ids.items():
        lines.extend([f'DATA_BLOCK "{name}"',"{ InstructionName := '"+typ+"'; LibVersion := '4.0'; S7_Optimized_Access := 'TRUE' }",'VERSION : 0.1','NON_RETAIN',typ,'BEGIN','END_DATA_BLOCK',''])
    (d/'S37_MC.db').write_text('\n'.join(lines),encoding='ascii')
def xml_at(b,n,v):
    e=b.find('AttributeList/'+n);assert e is not None,n
    e.text=str(v)
def tagfile(d):
    root=obj(A/'plc/tags-1.xml')
    xml_at(root,'Name','手动指令')
    ol=root.find('ObjectList')
    template=ol.find('SW.Tags.PlcTag')
    for child in list(ol):ol.remove(child)
    plan=[('使能按钮','%M63.0','HMI 三轴使能请求，唯一开关写入，PLC 只读'),('面板复位','%M63.2','HMI 故障确认，与 I0.4 合并取沿')]
    for i,a in enumerate(argsAxis):
        x=a.lower()
        plan.extend([(x+'Forward',f'%M61.{2*i}',a+' 轴正向点动，松开撤销'),(x+'Backward',f'%M61.{2*i+1}',a+' 轴负向点动，松开撤销'),(x+'SetHome',f'%M60.{i}',a+' 轴在静止时将当前位置设为零，改变绝对偏移')])
    assert len(set(t[1] for t in plan))==len(plan)
    for name,addr,detail in plan:
        tag=deepcopy(template); ol.append(tag)
        xml_at(tag,'Name',name);xml_at(tag,'LogicalAddress',addr)
        tag.find('.//Text').text=detail
    for i,e in enumerate(root.iter()):
        if e.get('ID') is not None:e.set('ID',str(i))
    wrxml(d/'Tags.xml',root)
    save(d/'commands.json',plan)
def newdb(name,num,title,variables):
    b=obj(A/'plc/轴速度.xml')
    xml_at(b,'Name',name);xml_at(b,'Number',num)
    xml_at(b,'DBAccessibleFromOPCUA','false')
    section=b.find('.//{*}Section[@Name="Static"]')
    for e in list(section):section.remove(e)
    for k in b.findall('.//MultilingualTextItem/AttributeList/Text'):k.text=title
    ns='{'+gl.INTERFACE_NS+'}'
    for key,typ,init,comment,access in variables:
        el=ET.SubElement(section,ns+'Member',Name=key,Datatype=typ,Remanence='NonRetain',Accessibility='Public')
        if typ=='IEC_TIMER':el.set('Version','1.0')
        props=ET.SubElement(el,ns+'AttributeList')
        for attr,flag in [('ExternalAccessible',access!='-'),('ExternalVisible',access!='-'),('ExternalWritable',access=='w'),('SetPoint',False)]:
            ET.SubElement(props,ns+'BooleanAttribute',Name=attr,SystemDefined='true').text=str(flag).lower()
        ET.SubElement(ET.SubElement(el,ns+'Comment'),ns+'MultiLanguageText',Lang='zh-CN').text=comment
        if init is not None:ET.SubElement(el,ns+'StartValue').text=init
    return b
def dbfiles(d):
    speed=[('v'+a.lower(),'Real',str(default)+'.0',a+' 轴点动速度，单位 mm/s，范围 0.1 至 '+str(mx),'w') for a,(_,__,default,mx) in argsAxis.items()]
    wrxml(d/'DB10.xml',newdb('轴速度',10,'点动速度 (mm/s)，停稳后修改',speed))
    v=[]
    def fld(key,txt,show=False,typ='Bool'):
        v.append((key,typ,dict(Bool='false',Word='16#0',Int='0',DInt='0',LReal='0.0',Real='0.0').get(typ),txt,'r' if show else '-'))
    fld('EnableCmd','FC1 送往三只 MC_POWER 的实际请求',True)
    fld('WasOff','上周期总开关处于关闭，防止上电或停止后沿用旧请求')
    fld('Reopen','有旧请求但未受理，先关后开',True)
    fld('LastReset','上一周期实体或 HMI 复位输入')
    fld('Ack','本周期确认报警脉冲，不执行工艺对象重启')
    v.append(('HmiCoord','Word','16#0','WinCC 协调区专用字。仅面板写，位 2 为生命位。PLC 不向此字写值。','w'))
    fld('LastLife','上一扫描面板生命位，仅用于长按中断保护')
    fld('HeldTooLong','触屏保持按键且生命位连续 3 秒不变，撤销操作至松键',True)
    fld('KeyTimer','仅在保持键且面板生命位未改变时计时',False,'IEC_TIMER')
    fld('Conflict','两个及以上动作键同时按下',True)
    for a in argsAxis:
        for key,txt in [('Enabled','MC_POWER.Status 实际使能'),('Error','指令错误或工艺对象有错'),('SpeedOK','速度在教学范围内'),('ZeroDone','最近置零成功，下一次置零或复位清除'),('PlusClear','正向硬限位未触发'),('MinusClear','负向硬限位未触发')]:fld(a+key,a+' 轴 '+txt, True)
        for key,txt in [('Free','已在使能状态下松键且无残余运动'),('JogF','本次正向按住命令'),('JogB','本次负向按住命令'),('Zero','设参考单扫描脉冲')]:fld(a+key,a+' 轴 '+txt)
        fld(a+'Code',a+' 最近的 MC ErrorID，十进制。复位成功后清除',True,'DInt')
        fld(a+'Alarm',a+' 工艺对象报警编号，当前值',True,'DInt')
    wrxml(d/'DB11.xml',newdb('手动状态',11,'三轴点动与反馈，非保持。仅 HmiCoord 为面板写入的协调字',v))
    save(d/'db11.json',v)
def newfc(title,n,detail):
    return gl.LadBlock('FC',title,n,[('Input',[]),('Output',[]),('InOut',[]),('Temp',[]),('Constant',[]),('Return',[('Ret_Val','Void')])],title=title,comment=detail)
def ob(d):
    f=gl.LadBlock('OB','Main',1,[('Input',[('Initial_Call','Bool',True,''),('Remanence','Bool',True,'')]),('Temp',[]),('Constant',[])],ob_secondary='ProgramCycle',title='三轴手动循环',comment='所有 FC 无条件调用。自动档无运动程序。')
    for k,name,txt in [('1','三轴使能','下发或撤销三轴使能，刷新各轴 Status。'),('2','按键与反馈','读取实体与触屏按键、限位和真实 MC 反馈，判定本拍操作。'),('3','手动控制','三轴分别执行复位、设置参考和点动。命令为 0 时也调用。')]:
        f.network(k+'  '+name,txt).call_fc(name)
    f.finalize_and_save(d/'OB1.xml')
def enable(d):
    f=newfc('三轴使能',1,'仅实体手动档、急停健康和触屏操作。I0.2 与 I0.3 为保留定义，实体启停由驱动硬件执行。')
    nw=f.network('1  三轴共同请求，急停优先','保持时依靠上拍有效请求。急停、自动档或上电后，旧 ON 不会自行恢复。M63.0 仅由 HMI 开关写。')
    m='手动状态.'
    _,last=nw.contact_chain(['自动手动','急停按钮','使能按钮'])
    p=nw.contact(m+'WasOff'); q=nw.contact(m+'EnableCmd')
    nw.wire((last,'out'),(p,'in'),(q,'in'))
    rid=next(nw.uids)
    part=gl.add(nw.parts,'Part',Name='O',UId=rid)
    gl.add(part,'TemplateValue','2',Name='Card',Type='Cardinality')
    nw.wire((p,'out'),(rid,'in1'));nw.wire((q,'out'),(rid,'in2'))
    out=next(nw.uids);gl.add(nw.parts,'Part',Name='Coil',UId=out)
    nw.wire((rid,'out'),(out,'in'));nw.wire(nw.access_symbol(m+'EnableCmd'),(out,'operand'))
    f.network('2  保存开关关闭状态','仅记录 HMI 开关，不改写 M63.0。').coil_rung(m+'WasOff',['!使能按钮'])
    for i,a in enumerate(argsAxis,3):
        nw=f.network(str(i)+'  '+a+' 轴使能','位置控制。Enable 断开按工艺对象的急停减速度制动后撤使能，不能替代硬件安全回路。')
        mid=nw.mc_part('MC_POWER',names[a]['Power'])
        nw.wire('rail',(mid,'en'))
        nw.wire_pin_symbol(mid,'Axis',a.lower()+'axis')
        nw.wire_pin_symbol(mid,'Enable',m+'EnableCmd')
        nw.wire_pin_literal(mid,'StartMode','DInt','1')
        nw.wire_pin_literal(mid,'StopMode','Int','0')
        nw.wire_pin_symbol(mid,'Status',m+a+'Enabled')
        for k in ('Busy','Error','ErrorId'):nw.wire_pin_symbol(mid,k,None)
    f.finalize_and_save(d/'FC1.xml')
def manual(d):
    f=newfc('手动控制',2,'三轴每拍运行。FC3 对同一按钮按压只受理一次，直接松键触点优先撤销点动。')
    m='手动状态.'
    for i,a in enumerate(argsAxis):
        x=a.lower()
        for j,(k,txt,cmt) in enumerate([('Reset','故障复位','I0.4 或触屏复位上升沿。Restart 为假，仅确认报警。'),('Home','当前位置设零','Mode 7，静止时调整绝对编码器偏移并保存在 CPU。无机械回零或退叉运动。'),('Jog','正负点动','按住有效，松开减速停止。速度取 DB10。'+('Y 使用原现场应用的 80 mm/s² 和 800 mm/s³。' if a=='Y' else '加减速度、加加速度沿用 TO 默认。'))]):
            nw=f.network(str(i*3+j+1)+'  '+a+' 轴'+txt,cmt)
            mid=nw.mc_part(kinds[k],names[a][k]);nw.wire('rail',(mid,'en'))
            nw.wire_pin_symbol(mid,'Axis',x+'axis')
            if k=='Reset':
                nw.wire_pin_symbol(mid,'Execute',m+'Ack')
                nw.wire_pin_literal(mid,'Restart','Bool','false')
            if k=='Home':
                nw.wire_pin_symbol(mid,'Execute',m+a+'Zero')
                nw.wire_pin_literal(mid,'Position','LReal','0.0')
                nw.wire_pin_literal(mid,'Mode','Int','7')
                nw.wire_pin_symbol(mid,'ReferenceMarkPosition',None)
            if k=='Jog':
                for direction,cmd,raw,opp in [('JogForward','JogF','Forward','Backward'),('JogBackward','JogB','Backward','Forward')]:
                    nw.wire_pin_contacts(mid,direction,[m+a+cmd,x+raw,'!'+x+opp,'使能按钮'])
                nw.wire_pin_symbol(mid,'Velocity','轴速度.v'+x)
                for key,setting in [('Acceleration','80.0'),('Deceleration','80.0'),('Jerk','800.0')]:
                    nw.wire_pin_literal(mid,key,'LReal',setting if a=='Y' else '-1.0')
                nw.wire_pin_literal(mid,'PositionControlled','Bool','true')
            for key in ('InVelocity' if k=='Jog' else 'Done','Busy','CommandAborted','Error','ErrorId'):nw.wire_pin_symbol(mid,key,None)
    f.finalize_and_save(d/'FC2.xml')
def validate(d):
    v=W/'skills/tia-portal-v16/scripts/validate_lad.py'
    r=subprocess.run([sys.executable,'-B',str(v),*[str(d/x) for x in ['OB1.xml','FC1.xml','FC2.xml']]],capture_output=True,encoding='utf8')
    (d/'validation.log').write_text(str(r.args)+'\n'+r.stdout+r.stderr,encoding='utf8')
    print(r.stdout,r.stderr)
    assert r.returncode==0
def obtain(n):
    d=E/n;d.mkdir()
    tagfile(d);dbfiles(d);instances(d);ob(d);enable(d);manual(d);validate(d)
    save(d/'idb.json',ids)
if __name__=='__main__':obtain(sys.argv[1])
