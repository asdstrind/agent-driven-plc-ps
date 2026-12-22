"""Assemble traceable interface rows. Keep device evidence separate from the PS point names."""
from handover39 import *
teacher=E/'13-teacher';refdata=E/'09-reference';oldprogram=W/'docs/manual-enable-20261218'
def reference(out):
    tags={s[0]:s[1] for s in (z.split('\t') for z in read(E/'09a-logic/tags-plc.tsv').splitlines())}
    htags={s[0]:s[1] for s in (z.split('\t') for z in read(E/'09a-logic/tags-hmi.tsv').splitlines())}
    assert htags['FF01正转']=='FF01start' and htags['STOP1Open']=='STOP1Open' and htags['FF05start']=='FF05start'
    assert tags['STOP1Open']=='%Q2.3' and 'STOP5Open' not in tags
    q=[z for z in (refdata/'plc').glob('*.xml') if not z.name.startswith('tags-')]
    pagesRef=list((refdata/'hmi').glob('screen-*.xml'))
    assert len(q)==15 and len(pagesRef)==4
    look=['FF01start','FF05start','STOP1Open','STOP5Open','FF01正转','FF01反转','FF05正转','FF05反转','ST01打开按钮','FF01正转按钮','FF05正转按钮','FF01反转按钮','FF05反转按钮']
    counters=[['参考工程原生导出','对象名','类别']+look]
    for z in q+pagesRef:
        counts=[read(z).count(k) for k in look];assert not any(counts),(z.name,counts)
        counters.append([z.name,at(obj(z),'Name'),obj(z).tag,*counts])
    csvout(out/'ref-uses.csv',counters)
    assert 'Inputs or outputs are used that do not exist in the configured hardware.' in read(refdata/'console.txt')
    def rows(k):return {r[0]:(i,r[3]) for i,r in enumerate(load(teacher/f'PLCTags-{k}变量表.json')[0]['rows'],1)}
    default,m,extra=map(rows,['默认','M','M2'])
    assert not any(re.match(r'FF0|STOP[15]|ST0[15]',k) for k in extra)
    assert m['ST01打开按钮']==(35,'%M66.7') and m['FF01占位']==(16,'%M64.0') and m['FF05占位']==(24,'%M65.0')
    oldt={at(t,'Name'):at(t,'LogicalAddress') for t in obj(oldprogram/'12-ref-blocks/tags0.xml').iter('SW.Tags.PlcTag')}
    oldb=read(teacher/'Main.scl');oldf=read(teacher/'FB_输送线控制.scl');oldr=read(teacher/'FB_RFID读写.scl')
    assert '开门请求 := "ST01打开按钮"' in oldb and '"FF01_ExeOpen" :=' in oldr
    assert '禁止 := "DB_状态".急停有效 OR "DB_状态".报警' in oldb
    rows1=[['设备与动作','Stage39 地址','类型','模块与通道','FC7 作用或内部命令','教师来源','其他组原生导出','历史资料','证据结论','未完成的现场核实']]
    for i,(key,adr) in enumerate(CIRCUITS.items()):
        refsym=key.replace('正转','start')
        assert (28+i,adr)==default[key] and tags[refsym]==oldt[key]==plcTags[key]==adr
        assert m[key+'按钮']==(36+i,'%M67.'+str(i))
        assert key+' => "'+key+'"' in oldb and '#'+key+' :=' in oldf
        rows1.append([key,adr,'Bool','槽 5 DQ_2 通道 '+adr[-1],H+LINK[key]+' → '+key,'默认表第 '+str(28+i)+' 行。M 表第 '+str(36+i)+' 行是按钮 '+m[key+'按钮'][1],refsym+' '+adr+'。无程序或画面使用','历史 12-ref-blocks/tags0.xml 和 13-ref-logic/Main.xml 第 8 节','有工程地址和方向命令依据。TRUE 为程序置位','追线核实端子、驱动回路、方向、互锁、供电和停稳要求'])
    for j in [1,5]:
        for lab,leaf in [('升起',f'Stop{j}Up'),('下降',f'STOP{j}Open')]:
            evidence='STOP1Open 声明在 %Q2.3，无动作逻辑。仅作线索' if j==1 else '没有 STOP5Open 的 PLC 声明，不推定 %Q2.7'
            rows1.append([f'ST0{j}'+lab,'无 Q 绑定','Bool','未定',H+leaf,'M 表第 35 行是 ST01 打开请求 %M66.7，不是线圈' if j==1 else '没有明确的 ST05 线圈表',evidence,'Stage34 表达升降意图。现场清单列为待核实','只保持排他请求，双零表示无命令','机构类型、阀型与线圈数、持续或脉冲、得失电姿态、气路、行程和极性均待核'])
    for k,desc in [('急停按钮','FC7 每拍采样，0 撤销命令。解除后须松键再按'),('自动手动','FC7 不用。仅原三轴手自动切换'),('启动按钮','FC7 不用，不添加启动许可'),('停止按钮','FC7 不用，不能充当已验证的实体停带条件'),('复位按钮','FC7 不用，不作外围启动或恢复条件')]:
        index,addr=default[k];assert addr==plcTags[k]
        rows1.append([k,addr,'Bool','槽 2 DI_1 通道 '+addr[-1],desc,'默认表第 '+str(index)+' 行','不套用他组接线','沿用当前 Stage38 变量及逻辑','只有 I0.1 是外围共用现场输入','急停链及起停回路实际接法、作用范围和极性待核实'])
    for j in [1,5]:
        idx,maddr=m[f'FF0{j}占位']
        rows1.append([f'FF0{j}托盘光电','未确认 DI','未知','未定','不采样、不显示、不参与动作','指导书文件第 4 页提及平台底部光电。M 表第 '+str(idx)+' 行 '+maddr+' 为占位标记','占位为 M 位，非 DI 证据','PS 的 AtFF0'+str(j)+' 为模型信号','有用途说明，无实体地址','实物、端子、遮挡电平、范围与滤波'])
        rows1.append([f'FF0{j}实转或许可','未确认 DI/DQ','未知','未定','未接入','默认表无独立实转或使能端子','没有经调用验证的独立许可','现场接口清单为待核实','使用命令状态，未增加使能位','硬接线允许、接触器辅助触点、防反接与停稳检测'])
        rows1.append([f'ST0{j}上位及下位','未确认 DI','未知','未定','不采样、不显示、不参与动作','未提供可绑定的上、下限位表','无经核实的到位 DI','PS 有两个模型量，现场清单待核实','不得将请求当成已到位','是否有开关、各地址、触发电平和有效行程'])
    csvout(out/'io.csv',rows1)
    inputs=csvread(SIM);rs=[['名称','地址','常态值','用途','专项变化','Stage39 是否新增','教师默认表行号']]
    for r in inputs:
        k=r['Name'];ad=r['Address'];i,a=default[k];assert ad==a==plcTags[k]
        v='FALSE' if ad=='%I0.4' else 'TRUE'
        assert v==r['Role'].split()[-1]
        o,variation={'%I0.0':('手动起步，外围两档通用','独立性检查时仅此项改 FALSE，结束恢复 TRUE'),'%I0.1':('释放急停。唯一直接影响 FC7 的实体输入','仅虚拟急停测试改 FALSE，核对撤销后恢复 TRUE'),'%I0.4':('原复位按钮常态松开','无需改动')}.get(ad,('保留原三轴限位未触发常态。FC7 不读取','无需改动'))
        rs.append([k,ad,v,o,variation,'否',i])
    csvout(out/'sim.csv',rs)
    return dict(refBlocks=len(q),refScreens=len(pagesRef),declaredControllerTags={k:tags.get(k) for k in look},declaredScreenTags={k:htags[k] for k in htags if k in look},uses=0,ioLines=len(rows1)-1)
def ps(out):
    source=csvread(CSV);x=csvread(teacher/'PS10.csv')
    actual={r['DB92符号']:r for r in csvread(PS/'FinalDelivery/06_使用说明及现场调试清单/现场接口清单.csv')}
    info={r['PLC 符号']:r for r in source};assert len(info)==21 and len(x)==10
    db=dbs();allrows=[['旧 PLC 符号','旧 M 位，仅历史','方向','类型','Stage39 预留或命令','当前意义','实体地址','Stage40 注意事项','现状']]
    names=['FF01start','FF05start','STOP1Open','STOP5Open','ST01_AtUp','ST01_AtDown','ST05_AtUp','ST05_AtDown','AtFF01','AtFF05']
    assert [r['PLC 符号'] for r in x]==names
    for j,k in enumerate(names):
        s=info[k];assert x[j]==s and s['PLC M 地址']==f'%M{625+j//8}.{j%8}'
        assert s['PLC 类型']=='Bool' and s['PS 方向']==('Q' if j<4 else 'I')
        assert s['PLC M 地址'] not in plcTags.values() and actual[k]['实际地址或协议']=='待核实'
        target=H+('' if j<4 else 'PS_')+k
        assert target in db[1] and db[1][target]=='Bool' and not db[0][target] and target not in db[2]
        assert (target in fc.writes)==(j<4) and (target in fc.reads)==(j in (2,3))
        addr='未绑定'
        if j<2:
            f=k[:4];note='等于 '+f+'Fwd OR '+f+'Rev。汇总命令，不是实转反馈'
            addr='来自 '+plcTags[f+'正转']+' 和 '+plcTags[f+'反转']+' 的同源命令，无独立 Q'
            nxt='旧单比特无法表示正反转。应另传方向，或仅以经核实的允许方向适配单向模型'
        elif j<4:
            up='Stop'+k[4]+'Up'
            assert H+up in fc.writes
            note='下降意图，配对升起命令 '+up
            nxt='与 '+up+' 一起解释。两位都为 0 表示无命令，不能推算已升起'
        else:
            note='未采集的模型'+('光电' if j>=8 else '上位' if k.endswith('Up') else '下位')+'。初值 FALSE 无现场含义'
            nxt='另建受控映射，区分来源和有效性。不得伪装实体 DI'
        allrows.append([k,s['PLC M 地址'],'PLC → PS' if j<4 else 'PS → PLC','Bool',target,note,addr,nxt,'仅保留语义，未绑定 UA，未接 PS'])
    csvout(out/'ps.csv',allrows)
    return dict(historical=21,selected=10,commandCount=4,modelInputs=6,uaEnabledForDB=False)
def run(n):
    out=fresh(n);a=reference(out);b=ps(out);print(a,b);dump(out/'evidence.json',dict(reference=a,ps=b))
if __name__=='__main__':run(*sys.argv[1:])

