from plc38 import *
# The GRAPH steps own target selection, the FC drives only the currently active axis.
def route(k):
    src,lower,upper,pick,dest,hi,low,put=('BeltX','BeltZ','BeltHigh','入库台','ShelfX','ShelfHigh','ShelfZ','货架') if k=='In' else ('ShelfX','ShelfZ','ShelfHigh','货架','BeltX','BeltHigh','BeltZ','出库台')
    return [('X',src,'X 到'+pick),('Z',lower,'Z 到'+pick+'低位'),
            ('Y','FrontY','Y 伸出取盘'),('Z',upper,'Z 抬升取盘'),('Y','BackY','Y 取盘后缩回'),
            ('X',dest,'X 到'+put),('Z',hi,'Z 到'+put+'高位'),
            ('Y','FrontY','Y 伸出放盘'),('Z',low,'Z 下降放盘'),('Y','BackY','Y 放盘后缩回'),
            ('X','RestX','X 返回初始位'),('Z','RestZ','Z 返回初始位')]
def graph(d,k,idx,cn):
    b=obj(W/'tools/tia-v16/examples/graph-auto-outbound/graph_minimal_template.xml')
    prop(b,Name=cn,Number=idx,AutoNumber='false')
    stat=b.find('.//{*}Section[@Name="Static"]')
    for m in list(stat):
        if m.get('Name')!='RT_DATA':stat.remove(m)
    for mt in b.findall('ObjectList/MultilingualText'):
        text=mt.find('ObjectList/MultilingualTextItem/AttributeList/Text')
        if text is not None:text.text=cn+('，S1 至 S12 逐轴定位，S13 完成。中止关链，新单再初始化。' if mt.get('CompositionName')=='Comment' else '  空载演示')
    el=b.find('.//{*}Graph')
    seq=el.find(NS+'Sequence')
    for child,txt in [('Title',cn),('Comment','按步进入时写入本链目标，校验本轴 Execute、Done、Busy、错误与中止。每张新工单从首步开始。')]:
        sub=seq.find(NS+child);sub.clear();et.SubElement(sub,NS+'MultiLanguageText',Lang='zh-CN').text=txt
    st,tr,br,con=[seq.find(NS+j) for j in ('Steps','Transitions','Branches','Connections')]
    for part in [st,tr,br,con]:part.clear()
    for i,(a,field,desc) in enumerate(route(k),1):
        step=g.make_graph_step(i,('S%02d_'%i)+desc.replace(' ',''),desc,cn+'  '+desc+'，目标取本次受理值 '+field,init=i==1,actions_spec=[('S1','N',['"自动任务".'+k+'Target',' ',':=',' ','"自动任务".'+field])])
        st.append(step)
        condition=[('自动任务.'+name,neg) for name,neg in [(k+'Run',False),(a+'Exec',False),(a+'Done',False),(a+'Busy',True),(a+'Error',True),(a+'Abort',True)]]
        tr.append(g.make_graph_transition(i,'T%02d_'%i+a+'定位完成',a+' 轴定位完成',g.make_series_contacts_trcoil(condition)))
        g.conn_step_to_trans(con,i,i)
        g.conn_trans_to_step(con,i,i+1)
    st.append(g.make_graph_step(13,'S13_完成','完成','工单完成。FC5 接收本链完成步，关闭该链。',actions_spec=[('S1','N',['"自动任务".'+k+'Target',' ',':=',' ','"自动任务".RestZ'])]))
    tr.append(g.make_graph_transition(13,'T13_结束','已释放',g.make_series_contacts_trcoil([('自动任务.'+k+'Run',True)])))
    g.conn_step_to_trans(con,13,13);g.conn_trans_to_step(con,13,1,'Jump')
    tmp=et.fromstring(et.tostring(el))
    for e in tmp.iter():e.tag=et.QName(e).localname
    et.cleanup_namespaces(tmp)
    et.XMLSchema(et.parse(str(g.GRAPH_XSD))).assertValid(tmp)
    f=d/f'FB{idx}.xml';xml(f,b)
    temp=d/f'graph-interface{idx}.xml'
    g.build_instance_db_xml(temp,cn+'_DB',59+idx,cn,f,cn+' 原生 GRAPH 实例')
    inst=obj(temp);prop(inst,DBAccessibleFromOPCUA='false')
    xml(d/f'DB{59+idx}.xml',inst)
    print('FB',idx,cn,'13 steps and 13 transitions, native Graph/v5 XSD valid')
def main(d):
    ob=g.LadBuilder('OB','Main',1,[('Input',[('Initial_Call','Bool',True,''),('Remanence','Bool',True,'')]),('Temp',[]),('Constant',[])],ob_secondary='ProgramCycle',title='手动与自动循环',comment='顺控读本拍运动反馈，FC5 在下拍按活动步派发。所有 MC 指令循环调用。')
    for i,(fn,msg) in enumerate([('三轴使能','请求和三路实际状态，硬件急停优先。'),('按键与反馈','仅手动档且自动已退出才受理点动和设参考。'),('手动控制','复位、置零、点动。自动档命令均为零。'),('自动任务管理','新请求、停止、实际使能与参考、收叉联锁、逐步运动握手。'),('三轴自动定位','三轴各自定位和停止，反馈供本拍 GRAPH 判定。')],1):
        p,w,u=ob.add_network(str(i)+'  '+fn,msg)
        call=next(u);add(add(p,'Call',UId=call),'CallInfo',Name=fn,BlockType='FC')
        wire(w,u,'rail',(call,'en'))
    for i,(k,cn) in enumerate([('Out','出库控制'),('In','入库控制')],6):
        p,w,u=ob.add_network(str(i)+'  '+cn,'新单给 INIT_SQ、SW_AUTO、ACK_EF 同拍脉冲，结束或退出即 OFF_SQ。')
        pins=[]
        for sec,keys in [('Input','OFF_SQ INIT_SQ ACK_EF S_PREV S_NEXT SW_AUTO SW_TAP SW_TOP SW_MAN S_SEL S_ON S_OFF T_PUSH'),('Output','S_NO S_MORE S_ACTIVE ERR_FLT AUTO_ON TAP_ON TOP_ON MAN_ON')]:
            for key in keys.split():
                fld=dict(OFF_SQ='Off',INIT_SQ='Init',SW_AUTO='Init',ACK_EF='Init',S_NO='No',S_ACTIVE='Active',ERR_FLT='Err').get(key)
                pins.append((key,sec,'Int' if key in ('S_NO','S_SEL') else 'Bool',access(p,u,'自动任务.'+k+fld) if fld else None))
        call=next(u);ci=add(add(p,'Call',UId=call),'CallInfo',Name=cn,BlockType='FB')
        add(add(ci,'Instance',Scope='GlobalVariable',UId=next(u)),'Component',Name=cn+'_DB')
        for pn,sec,t,v in pins:add(ci,'Parameter',Name=pn,Section=sec,Type=t)
        wire(w,u,'rail',(call,'en'))
        for pn,sec,t,v in pins:
            if sec=='Input':wire(w,u,v,(call,pn))
            else:wire(w,u,(call,pn),v)
    ob.finalize(d/'OB1.xml')
if __name__=='__main__':
    d=E/sys.argv[1];d.mkdir()
    graph(d,'Out',1,'出库控制');graph(d,'In',2,'入库控制')
    main(d);dump(d/'routes.json',{k:route(k) for k in ['In','Out']})

