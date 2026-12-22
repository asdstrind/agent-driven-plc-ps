from handover38 import *
from audit_net38 import Artifacts
from collections import Counter
def savecsv(f,h,rows):
    assert not f.exists() and f.parent.is_dir()
    with f.open('x',encoding='utf-8-sig',newline='') as w:
        wr=csv.writer(w);wr.writerow(h)
        for r in rows:
            assert len(r)==len(h),(h,r)
            wr.writerow(r)
def rc(f):
    with f.open(encoding='utf-8-sig',newline='') as r:return list(csv.reader(r))
def cp(src,dest):
    assert src.is_file() and not dest.exists(),(src,dest)
    dest.parent.mkdir(exist_ok=True,parents=True)
    with src.open('rb') as f,dest.open('xb') as g:shutil.copyfileobj(f,g)
    assert sig(src)==sig(dest)
short={'In':'入库','Out':'出库'}
def fmt(v):return f'{v:g}' if isinstance(v,(int,float)) else str(v)
def cnaxis(a):return a+' 轴'
def panel(dst):
    tagrows=rc(HMI/'tags.csv')
    tags={r[1]:r for r in tagrows[1:]}
    assert len(tags)==63
    res=[]
    for page,k,label,event,fn,tag,arg,plc in rc(HMI/'buttons.csv')[1:]:
        if fn=='ActivateScreen':action='切换画面，任务不变';ad=ty=''
        else:
            _,_,sym,ad,ty,*_=tags[tag];assert plc==sym
            if fn=='SetTag':action='选择待发库位，不改变本单'
            elif fn=='InOutput':label=k[0].upper()+' 点动速度';action='只调整手动速度'
            elif fn=='Switch':action='总使能请求，实际以三路反馈为准'
            elif event=='Press' and fn=='ResetBit':action='切页前清除残留按键'
            elif fn=='SetBit':action='按下置 1'
            elif fn=='ResetBit':action='松开清 0'
            else:raise ValueError((k,fn))
        res.append([page,k,label,event,fn,tag,arg,plc,ad,ty,action])
    assert len(res)==130
    savecsv(dst/'02_HMI按钮与PLC变量.csv',['画面','控件名','按钮或操作','事件','系统函数或控件','HMI 变量或目标页','参数','PLC 符号或操作','地址或数据块','类型','含义'],res)
    cp(HMI/'tags.csv',dst/'03_HMI变量表.csv')
    cp(HMI/'fields.csv',dst/'04_HMI显示与输入域.csv')
    cp(HMI/'grid.csv',dst/'04a_两页选位键.csv')
def blocks(dst,a):
    purposes={'Main':'每周期依次调用 FC1、FC3、FC2、FC5、FC4、FB1、FB2，全部实时刷新',
       'MC-Servo':'原伺服周期组织块','MC-Interpolator':'原插补周期组织块',
       '三轴使能':'公共请求、急停和关后再开逻辑，分别读取三轴实际使能',
       '按键与反馈':'点动、设零与复位的互锁，原方向限位及错误信息。自动占用期间撤销手动命令',
       '手动控制':'依次调用各轴 Reset、Home、Jog。置零 Mode 7，原块不变',
       '三轴自动定位':'三路绝对定位和三路停轴，每拍执行，分别反馈 Done、Busy、Abort、Error、ErrorID',
       '自动任务管理':'新按压受理、调用 FC6、锁定本单、互锁、清沿、停轴、完成与 HMI 提示',
       '库位计算':'由 FC5 调用，1 至 16 映射至货架、平台、货叉、返回位置和任务速度快照',
       '入库控制':'原生 GRAPH，从右平台取件，再到货架放件，返回初始位置',
       '出库控制':'原生 GRAPH，从货架取件，再到左平台放件，返回初始位置',
       '轴速度':'保留点动速度 vx、vy、vz，手动页可调',
       '手动状态':'保留公共使能、三轴状态、方向许可、复位与面板协调字',
       '自动参数':'货架、平台、缩伸及抬升、返回位置、容差、三轴自动速度和 Y 动态参数',
       '自动任务':'非保持命令、受理快照、顺控接口、定位和停轴握手、状态与诊断',
       '入库控制_DB':'FB2 的 GRAPH 实例，每个新入库任务初始化一次',
       '出库控制_DB':'FB1 的 GRAPH 实例，每个新出库任务初始化一次'}
    hw=load(HW/'hardware.json')
    change={k.split('/')[-1] for k in hw['changes'] if k.startswith('plc/')}
    new={k.split('/')[-1] for k in hw['added']}
    rows=[]
    for k,num,lang,kind in re.findall(r"^  BLOCK '([^']+)' number=(\d+) lang=(\w+) type=(\w+)",read(P/'console.txt'),re.M):
        id=('DB' if kind in ('GlobalDB','InstanceDB') else kind)+num
        note='新增' if k in new else '修改' if k in change else '原样保留'
        rows.append(['程序区',id,k,'实例 DB' if kind=='InstanceDB' else lang,purposes[k],note])
    assert len(rows)==17 and {r[2] for r in rows}==set(purposes)
    types=load(DIRE/'result.json')['systemFB'];ids=load(L/'instances.json')
    assert set(a.mc)==set(ids)
    pins=[];calls={'Power':('FC1',3),'Reset':('FC2',1),'Home':('FC2',2),'Jog':('FC2',3),'Absolute':('FC4',1),'Halt':('FC4',4)}
    for ins,(num,typ,_) in sorted(ids.items(),key=lambda x:x[1][0]):
        kind,net,wire=a.mc[ins];assert kind==typ
        axis,role=ins.split('_');fc,offset=calls[role]
        nw=offset+'XYZ'.index(axis)*(3 if fc=='FC2' else 1)
        use=f'{fc} NW{nw}   '+wire['Axis']
        rows.append(['轴指令实例',f'DB{num}',ins,typ+' V4.0',use,'新增' if ins in new else '原样保留'])
        for pin,v in wire.items():
            if pin in ['en','eno']:continue
            if v=='@line':
                # Read each contact in upstream order, including negated contacts.
                (uid,)=[u for u,p in net.parts.items() if p.get('Name')==kind]
                name=pin;terms=[]
                while net.symbol(uid,name)=='@line':
                    (con,)=net.wires[uid,name].findall('NameCon[@Name="out"]')
                    uid=con.get('UId');name='in';part=net.parts[uid]
                    assert part.get('Name')=='Contact'
                    terms.insert(0,('非 ' if part.find('Negated') is not None else '')+net.symbol(uid,'operand'))
                assert net.symbol(uid,name)=='@rail' and len(terms)==4
                v=' 且 '.join(terms)
            elif v is None:
                v='引脚未外接。实例成员 '+ins+'.'+pin if pin in ('Busy','Done','Error','ErrorId','Status','CommandAborted') else '引脚未外接'
            elif pin in ('Restart','AbortAcceleration','PositionControlled'):v=bool(v)
            pins.append([fc,nw,typ,'DB'+str(num),ins,wire['Axis'],pin,fmt(v) if not isinstance(v,bool) else str(v).upper()])
    for typ,desc in [('MC_POWER','伺服使能，StartMode 1、StopMode 0'),('MC_RESET','故障确认，Restart 为 FALSE'),('MC_HOME','Mode 7 设当前位置为 0'),('MC_MOVEJOG','连续点动，位置控制'),('MC_MOVEABSOLUTE','绝对定位，由 Execute 上升沿启动'),('MC_HALT','受控中止，独立停止实例')]:
        rows.append(['系统指令','FB'+str(types[typ]),typ,'V4.0',desc,'系统管理'])
    for axis,i,neg,nad,pos,pad,inv,ia,qa in hw['axes']:
        rows.append(['工艺对象','DB'+str(i),axis+'axis','TO_PositioningAxis V4.0',f'报文 105 从 I{ia} / Q{qa} 起。正 {pos} {pad}，负 {neg} {nad}。驱动与编码器反向均为 {inv}','原样保留'])
    rows.append(['工艺对象','DB19','Kinematics_1','TO_Kinematics V4.0','仅保留现有组态。应用层使用三只单轴指令，无组合轴命令','原样保留'])
    assert len(rows)==len(set(r[1] for r in rows))==45
    savecsv(dst/'01_PLC程序块与用途.csv',['类别','编号','名称','语言或类型','用途或调用位置','相对当前 Stage37'],rows)
    savecsv(dst/'11_运动指令引脚.csv',['调用方','网络号','指令','实例 DB','实例名','工艺对象','引脚','连接或常量'],pins)
    return rows
def routes(dst,a):
    def param(k):return a.defaults['自动参数.'+k]
    pos=[];slots={}
    for i in range(16):
        row,col=divmod(i,4)
        x=param(f'RackX[{col+1}]');z=param(f'RackZ[{row+1}]');z1=z+param('Lift')
        pos.append([f'S{i+1:02}',row+1,4-row,col+1,fmt(x),fmt(z),fmt(z1),fmt(param('YBack')),fmt(param('YFront'))])
        slots[i+1]=[x,z,z1]
    savecsv(dst/'05_16库位坐标.csv',['库位','从上数行','从下数层','从左数列','X mm','Z 低位 mm','Z 高位 mm','Y 缩回 mm','Y 伸出 mm（空载）'],pos)
    series=load(TEST/'routes.json')
    route=[];steps=[];ds={};rd={}
    for r in series:
        k=r['direction'];cn=short[k];slot=r['slot'];s=f'S{slot:02}'
        assert r['pass'] and r['count']==12
        p0=[0.,0.,0.];sumsec=0.;codes=[];seq=[]
        for _,i,axis,tgt,vel,title in r['steps']:
            ref,base,src=a.graph[k][0][i]
            assert axis==ref[4] and vel==param('V'+axis.lower())
            ds[k,i]=[cn,'FB2' if k=='In' else 'FB1',ref,title,'自动任务.'+src,'自动任务.'+base,'自动任务.'+axis+'Pos',axis,'缩回' if i in [1,2,6,7,11,12] else '伸出' if i in [4,9] else '从缩回开始' if i in [3,8] else '从伸出开始',f'{k}Run 且 {axis}Exec 和 {axis}Done，{axis}Busy、{axis}Error、{axis}Abort 均为 0']
            ai='XYZ'.index(axis)
            sec=abs(tgt-p0[ai])/vel;sumsec+=sec
            if i in [1,2,6,7,11,12]:assert p0[1]==param('YBack')
            if i in [4,9]:assert p0[1]==param('YFront') and abs(abs(p0[2]-tgt)-param('Lift'))<1e-6
            p0[ai]=tgt
            codes.append(axis+fmt(tgt))
            seq.append([axis,tgt,vel,title,list(p0),round(sec,2)])
            steps.append([cn,s,i,title,axis,fmt(tgt),fmt(vel),*map(fmt,p0),src,'通过'])
        assert p0==[0.,0.,0.]
        rd[k+str(slot)]={'seq':seq,'duration':round(sumsec,2),'slot':slot,'dir':cn}
        route.append([cn,s,*map(fmt,slots[slot]),*codes,'13 完成','通过','未运行'])
    assert len(rd)==32 and len(steps)==384 and len(ds)==24
    assert rd['In14']['duration']==204.8 and rd['Out14']['duration']==90.8,rd['In14']['duration']
    g=[]
    for k in ('In','Out'):
        g += [ds[k,i] for i in range(1,13)]
        g.append([short[k],'FB2' if k=='In' else 'FB1','S13_完成','FC5 确认完成并停链','无新增运动','','','无','已缩回','FC5 从第 12 步确认到达、货叉缩回且无定位 Busy。Run 撤销后 OFF_SQ 关链，新单 INIT_SQ'])
    savecsv(dst/'06_GRAPH步骤与转移.csv',['方向','功能块','原生步名','HMI 动作','快照来源','GRAPH 写入','FC5 目标','指令轴','Y 互锁','转移条件或收尾'],g)
    savecsv(dst/'07_32条路线静态检查.csv',['方向','库位','货架 X','货架 Z 低','货架 Z 高']+[f'步{i:02} 轴及绝对值 mm' for i in range(1,13)]+['末步','离线静态检查','联合仿真'],route)
    savecsv(dst/'08_384个定位动作.csv',['方向','库位','步号','动作','轴','绝对目标 mm','速度 mm/s','步末 X mm','步末 Y mm','步末 Z mm','DB13 来源','静态检查'],steps)
    pars=[]
    for name,num in [('自动参数',12),('轴速度',10)]:
        for sym,ty,wr,note,val in members(name):pars.append(['DB'+str(num),name+'.'+sym,ty,val,note,'手动页可调' if wr else '离线标定'])
    savecsv(dst/'09_参数与速度.csv',['块','符号','类型','起始值或下标顺序','含义','维护'],pars)
    return dict(slots=slots,rd=rd)
if __name__=='__main__':
    d=E/sys.argv[1];d.mkdir()
    out=d/'明细';out.mkdir()
    a=Artifacts(P,L);panel(out);rr=blocks(out,a);dd=routes(out,a)
    dump(d/'lookup.json',dd)
    print('OK',len(rr),len(dd['rd']),len(dd['slots']))
