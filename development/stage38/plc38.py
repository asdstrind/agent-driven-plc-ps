"""Stage38 native build. All project-specific inputs come from the fresh Stage37 snapshot."""
from base38 import *
from copy import deepcopy
from lxml import etree as et
import subprocess
sys.path.insert(0,str(W/'tools/tia-v16/examples/graph-auto-outbound'))
import gen_auto_outbound as g
from gen_auto_outbound import lad_wire as wire,lad_access as access,lad_literal as lit,add
C=E/'06-current'
I='{'+g.INTERFACE_NS+'}'
NS='{'+g.GRAPH_NS+'}'
def obj(p):return et.parse(str(p)).getroot()[-1]
def at(b,key):return b.findtext('AttributeList/'+key)
def prop(b,**kw):
    for k,v in kw.items():
        e=b.find('AttributeList/'+k);assert e is not None,k
        e.text=str(v)
def xml(p,b):
    r=et.Element('Document');et.SubElement(r,'Engineering',version='V16');r.append(b)
    et.indent(r,space='  ')
    with p.open('xb') as f:f.write(et.tostring(r,encoding='UTF-8',xml_declaration=True))
def db(d,num,name,title,items):
    b=obj(C/'plc/轴速度.xml');prop(b,Name=name,Number=num,AutoNumber='false',DBAccessibleFromOPCUA='false')
    for x in b.findall('.//MultilingualTextItem/AttributeList/Text'):x.text=title
    sec=b.find('.//{*}Section[@Name="Static"]')
    for child in list(sec):sec.remove(child)
    assert len(set(r[0] for r in items))==len(items)
    for key,t,value,txt,mode in items:
        m=et.SubElement(sec,I+'Member',Name=key,Datatype=t,Remanence='NonRetain',Accessibility='Public')
        a=et.SubElement(m,I+'AttributeList')
        for k,v in dict(ExternalAccessible=mode!='-',ExternalVisible=mode!='-',ExternalWritable=mode=='w',SetPoint=False).items():
            et.SubElement(a,I+'BooleanAttribute',Name=k,SystemDefined='true').text=str(v).lower()
        et.SubElement(et.SubElement(m,I+'Comment'),I+'MultiLanguageText',Lang='zh-CN').text=txt
        if isinstance(value,list):
            for i,v in enumerate(value,1):
                e=et.SubElement(m,I+'Subelement',Path=str(i))
                et.SubElement(e,I+'StartValue').text=str(v)
        elif value is not None:et.SubElement(m,I+'StartValue').text=str(value)
    xml(d/f'DB{num}.xml',b)
def globals_db(d):
    par=[('RackX','Array[1..4] of LReal',[0.0,265.0,568.0,835.0],'从左至右，第 1 至 4 列，mm','r'),
         ('RackZ','Array[1..4] of LReal',[545.0,415.9,285.0,154.0],'从顶至底，第 1 至 4 行的低位，mm','r')]
    for name,value,desc in [('InX',835.,'右侧入库带 X'),('InZ',0.,'入库带低位 Z'),('OutX',0.,'左侧出库带 X'),('OutZ',0.,'出库带低位 Z'),('HomeX',0.,'收尾 X'),('HomeZ',0.,'收尾 Z'),('YBack',0.,'缩叉 Y'),('YFront',5.,'空载演示伸叉 Y，未标定完整行程'),('Lift',15.,'托举与放置高低差，只加一次'),('ForkTol',0.5,'伸缩位置互锁容差'),('Vx',10.,'X 自动速度'),('Vy',5.,'Y 自动速度'),('Vz',10.,'Z 自动速度')]:
        par.append((name,'LReal',value,desc+('，mm/s' if name.startswith('V') else '，mm'),'r'))
    db(d,12,'自动参数','空载演示。停机标定，入库与出库共用同一货架坐标',par)
    j=[]
    def f(n,c,t='Bool',m='-'):
        j.append((n,t,None,c,m))
    for k,txt in [('In','入库'),('Out','出库')]:
        f(k+'Slot',txt+'待发库位，1 至 16','DInt','w')
        f(k+'Req',txt+'新请求，按下置位，松开复位','Bool','w')
    f('StopReq','停止当前工单，优先于发单','Bool','w')
    f('ClearReq','清除结束或故障提示，不运动','Bool','w')
    for n,c in [('Armed','两发单键已释放且上拍在自动档'),('Running','自动任务占用'),('Stopping','制动中，尚未释放'),('Done','完整走完本张工单'),('Homed','三轴 TO 均有参考'),('ForkBack','Y 实际位置在缩回容差内')]:
        f(n,c,'Bool','r' if n!='Armed' else '-')
    for n,c in [('Kind','工单方向，1 入库、2 出库'),('Slot','当前或最近受理库位'),('StepNo','当前或停止时的步号，1 至 12'),('Code','任务状态及拒绝原因，见随附说明'),('ErrorID','最近自动指令 ErrorID，十进制'),('ErrorAxis','出错轴，1 X、2 Y、3 Z')]:
        f(n,c,'DInt','r')
    f('ActionText','当前动作','WString[16]','r');f('HintText','状态或下一步提示','WString[20]','r')
    for n,c in [('ShelfX','库位 X'),('ShelfZ','库位低位'),('ShelfHigh','库位高位'),('BeltX','本单平台 X'),('BeltZ','平台低位'),('BeltHigh','平台高位'),('BackY','缩回 Y'),('FrontY','伸出 Y'),('RestX','收尾 X'),('RestZ','收尾 Z'),('Tol','伸缩互锁容差')]:
        f(n,'受理快照，'+c,'LReal','r')
    for k,txt in [('Out','出库'),('In','入库')]:
        for suffix,desc,ty in [('Run','执行权','Bool'),('Init','新工单初始化脉冲','Bool'),('Off','停链','Bool'),('No','原生 S_NO','Int'),('Active','S_ACTIVE','Bool'),('Err','ERR_FLT','Bool'),('Target','本步目标，进入步时由 GRAPH 写入','LReal')]:
            f(k+suffix,txt+desc,ty)
    for a in 'XYZ':
        for suffix,desc,ty in [('Pos','最近一次目标 mm','LReal'),('Vel','本单速度 mm/s','LReal'),('Exec','本步绝对定位 Execute','Bool'),('Done','定位完成','Bool'),('Busy','定位运行中','Bool'),('Abort','定位被中止','Bool'),('Error','定位故障','Bool'),('ID','定位 ErrorID','Word'),('Halt','中止当前定位的停止沿','Bool'),('HaltDone','停止完成','Bool'),('HaltBusy','停止进行中','Bool'),('HaltAbort','停止被中止','Bool'),('HaltError','停止错误','Bool'),('HaltID','停止 ErrorID','Word')]:
            f(a+suffix,a+' 轴 '+desc,ty,'r' if suffix in ['Pos','Busy','Done','Error','ID'] else '-')
    db(d,13,'自动任务','非保持。HMI 仅写两组库位与请求、当前停止和任务复位',j)
    dump(d/'variables.json',{'自动参数':par,'自动任务':j})
def fc1(d):
    b=obj(C/'plc/三轴使能.xml')
    n=b.find('.//{*}FlgNet')
    assert n.find('.//{*}Access[@UId="21"]/{*}Symbol/{*}Component').get('Name')=='自动手动'
    assert n.find('.//{*}Access[@UId="22"]/{*}Symbol/{*}Component').get('Name')=='急停按钮'
    for tag,i in [('Access','21'),('Part','27'),('Wire','34'),('Wire','38')]:
        e=n.find('.//{*}'+tag+'[@UId="'+i+'"]');e.getparent().remove(e)
    n.find('.//{*}Wire[@UId="37"]/{*}NameCon').set('UId','28')
    texts=b.findall('.//MultilingualTextItem/AttributeList/Text')
    texts[0].text='手动和自动共用使能。实体启停保留硬件处理，旋钮只选择运动方式。'
    texts[1].text='急停或上电后旧 ON 不自行恢复。使能只取决于急停、M63.0 和关再开记忆。'
    xml(d/'FC1.xml',b)
def sclfile(d,name,s):
    with (d/name).open('x',encoding='utf-8-sig') as f:f.write(s.rstrip()+'\n')
def fc3(d):
    s=read(E/'09-current-logic/按键与反馈.scl')
    assert s.count('#ready := "手动状态".EnableCmd')==3
    assert '"手动状态".XPlusClear := "x右限位";' in s and '"手动状态".XMinusClear := "x左限位";' in s
    s=s.replace('#ready := "手动状态".EnableCmd','#ready := #manualOK AND "手动状态".EnableCmd')
    s=s.replace('AND "自动手动" AND (#countKeys = 0);','AND #manualOK AND (#countKeys = 0);')
    s=s.replace('#resetKey :=','''// 切回手动时，先完成自动停轴，再等所有按键松开。
#manualOK := "自动手动" AND NOT "自动任务".Running AND NOT "自动任务".Stopping
 AND NOT ("自动任务".XBusy OR "自动任务".YBusy OR "自动任务".ZBusy
 OR "自动任务".XHaltBusy OR "自动任务".YHaltBusy OR "自动任务".ZHaltBusy);
#resetKey :=''')
    sclfile(d,'S38_Keys.scl','''FUNCTION "按键与反馈" : Void
{ S7_Optimized_Access := 'TRUE' }
VERSION : 1.1
VAR_TEMP
    xF,xB,xH,yF,yB,yH,zF,zB,zH : Bool;
    countKeys : Int;
    resetKey,noJob,oneKey,ready,life,expired,manualOK : Bool;
END_VAR
BEGIN
'''+s+'\nEND_FUNCTION')
def fc4(d):
    ids={}
    lines=[]
    blk=g.LadBuilder('FC','三轴自动定位',4,[('Input',[]),('Output',[]),('InOut',[]),('Temp',[]),('Constant',[]),('Return',[('Ret_Val','Void')])],title='三轴自动定位和中止',comment='指令始终扫描。目标由 GRAPH 给出，FC5 按步分配并处理新沿。切换方式或中止后不得续单。')
    for halt in [False,True]:
        for i,a in enumerate('XYZ'):
            inst=a+('_Halt' if halt else '_Absolute')
            typ='MC_HALT' if halt else 'MC_MOVEABSOLUTE'
            ids[inst]=[50+i+(3 if halt else 0),typ]
            lines.extend([f'DATA_BLOCK "{inst}"',"{ InstructionName := '"+typ+"'; LibVersion := '4.0'; S7_Optimized_Access := 'TRUE' }",'VERSION : 0.1','NON_RETAIN',typ,'BEGIN','END_DATA_BLOCK',''])
            p,w,u=blk.add_network(a+(' 轴停止' if halt else ' 轴绝对定位'),inst+'  独立实例，循环读取真实反馈。')
            pin={'Axis':a.lower()+'axis','Execute':'自动任务.'+a+('Halt' if halt else 'Exec')}
            if not halt:pin.update(Position='自动任务.'+a+'Pos',Velocity='自动任务.'+a+'Vel',Acceleration=('LReal','80.0' if a=='Y' else '-1.0'))
            pin.update(Deceleration=('LReal','80.0' if a=='Y' else '-1.0'),Jerk=('LReal','800.0' if a=='Y' else '-1.0'))
            if halt:pin['AbortAcceleration']=('Bool','false')
            else:pin['Direction']=('Int','1')
            inputs={k:access(p,u,v) if isinstance(v,str) else lit(p,u,*v) for k,v in pin.items()}
            outputs={k:access(p,u,'自动任务.'+a+('Halt' if halt else '')+v) for k,v in [('Done','Done'),('Busy','Busy'),('CommandAborted','Abort'),('Error','Error'),('ErrorId','ID')]}
            mc=next(u);part=add(p,'Part',Name=typ,Version='4.0',UId=mc)
            add(add(part,'Instance',Scope='GlobalVariable',UId=next(u)),'Component',Name=inst)
            wire(w,u,'rail',(mc,'en'))
            for k,v in inputs.items():wire(w,u,v,(mc,k))
            for k,v in outputs.items():wire(w,u,(mc,k),v)
    blk.finalize(d/'FC4.xml')
    write(d/'S38_MC.db','\n'.join(lines))
    dump(d/'instances.json',ids)

