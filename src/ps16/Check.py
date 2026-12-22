"""Check captured signals, transforms and OPC UA values offline. No writes to the study or server."""
from pathlib import Path
from collections import Counter,defaultdict
import math, json, csv, sys, argparse, hashlib, statistics
sys.path.insert(0,str(Path(__file__).resolve().parent/'lab'))
from protocol import TO_PS,FROM_PS,routes,fit,waypoints
def vec(x):return tuple(map(float,x.split(',')))
def txt(p):return Path(p).read_text(encoding='utf-8-sig')
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save_csv(path,rows):
    with path.open('x',encoding='utf-8-sig',newline='') as f:csv.writer(f).writerows(rows)
def save_json(path,data):
    with path.open('x',encoding='utf-8') as f:json.dump(data,f,ensure_ascii=False,indent=2)
def frames(d):
    by=defaultdict(list)
    for s in txt(d/'ps.tsv').splitlines():
        a=s.split('\t')
        by[a[0]].append(a[1:])
    return by
def xyz(s):return ','.join(f'{i:.5f}' for i in s)
def shelf_world(n):
    return -192-(10.0,274.18,579.85,845.61 if n==12 else 844.61)[(n-1)%4],-515.5,1072.13745 if n==15 else (1462.6002,1330.41015,1199.9602,1069.9602)[(n-1)//4]
def one(xs):
    x=list(xs)
    if len(x)!=1:raise ValueError(f'Expected exactly one value, got {len(x)}')
    return x[0]
def analyze(d,out,partial=False):
    d,out=map(Path,(d,out));out.mkdir(exist_ok=False,parents=True)
    bad=[]
    def ck(value,label):
        if not value:
            if len(bad)<100:bad.append(str(label))
        return bool(value)
    o=frames(d)
    hist=json.loads(txt(d/'start.json'))
    col=one(o['COLUMNS'])
    ps=[dict(zip(col,r,strict=True)) for r in o['LIVE']]
    for p in ps:
        for k in ['wall_ms','frame','job','kind','slot','step','FF01','FF05']:p[k]=int(p[k])
        for k in ['running','stopping','grip','release','enableX','enableY','enableZ','ps_y5']:p[k]=dict(True_=True,False_=False)[p[k]+'_']
        for k in ['plc_xyz','target_j1_j3_j2','read_j1_j3_j2','sensor_xyz','YL_2','YL_6','CP_15','CP_7','marker1','marker5','tcp']:p[k]=vec(p[k])
    trays={'YL_2':'parent2','YL_6':'parent6','CP_15':'parent15','CP_7':'parent7'}
    initial={x[0]:vec(x[2]) for x in o['INITIAL']}
    base,tool=o['STUDY'][-1][-2:]
    ev=o['EVENT'];tr=Counter(e[7] for e in ev)
    mode=hist['mode'];slot=hist['slot']
    ck(not o['FAIL'] and o['PLAYER']==[['True','True','0.05']],'PS16 player')
    ck(len(o['STUDY'])==2 and all(x[1]=='534' for x in o['STUDY']),'PS16 study open / Line Simulation')
    ck(len(set(r[1] for r in o['CHIP']))==9,'nine blocks')
    ck(tr['REJECT']==0 and tr['STALE']==0,'material reject or stale connection')
    pin={r[0].strip('"'):r for r in o['SIGNAL']}
    ck(set(pin)==set(TO_PS)|set(FROM_PS) and all(r[2:6]==['True','WarehouseStage191UacLab','-1','-1'] and r[-1]=='True' for r in pin.values()),'PS channel names and signal connections')
    ck(len(o['MARK'])==8,'two belts with four marks each')
    if not partial:
        opt=json.loads(txt(d/'options.json'))
        ck(opt['restored'] and opt['engine_before']==opt['engine_after'] and opt['mode_before']==opt['mode_after'],'original PS preferences restored')
        ck(len(o['FINISH'])==len(o['PAUSED'])==len(o['DONE'])==1 and o['PAUSED'][0][-1]=='True','PS16 clean finish')
        ck(txt(d/'server-exit.txt').strip()=='0','server exit')
    rw=Counter();counts=Counter();attrs=Counter();errors=Counter();feedback=defaultdict(list)
    jobs=[];sessions=[];ticks=[];reaches=[];foot=[];ids=set();segments=[];ioids=set()
    with (d/'ua.jsonl').open(encoding='utf8') as f:
        for line in f:
            try:m=json.loads(line)
            except ValueError:
                if partial and not line.endswith('\n'):break
                raise
            e=m['event'];counts[e]+=1;ids.add(m['run_id'])
            if e=='listening':ck(m['endpoint']=='opc.tcp://127.0.0.1:4842' and m['namespace_index']==3,'loopback endpoint')
            if e=='session_created':sessions.append({k:m[k] for k in ('application_name','session','peer','endpoint')})
            if e=='order':jobs.append((m['job'],m['kind'],m['slot']))
            if e=='segment':segments.append(m)
            if e=='reached':
                reaches.append(m)
                ret=[m['feedback']['ActualPos'+i] for i in 'XYZ']
                err=math.dist(m['expected'],ret)
                foot.append(err);ck(err<.07 and (m['feedback']['PS_Y5']==(m['expected'][1]==5) if m['expected'][1] in [0.,5.] else True),'PS feedback at '+m['label'])
            for q in m.get('samples',[]):
                if 'signal' not in q:
                    attrs[q.get('attribute','?'),q['status']]+=1
                    continue
                k=q['signal'];rw[e,k]+=1;ioids.add(m['session'])
                if q['status']!='Good':errors[k,q['status']]+=1
                if e=='client_write':feedback[k].append(q['value'])
                if k=='FrameId':ticks.append(m['monotonic_ns'])
    # PS16 may use a local hosts alias for discovery. Require 127.0.0.1 peer on
    # every connection and the exact numeric endpoint on the session doing IO.
    ck(len(ids)==1 and len(sessions)>0 and all(s['peer'].startswith("('127.0.0.1', ") for s in sessions),'loopback peer')
    ck(ioids=={s['session'] for s in sessions if s['session'] in ioids and s['endpoint'].rstrip('/')=='opc.tcp://127.0.0.1:4842'},'loopback value endpoint')
    read={k for e,k in rw if e=='client_read'};write={k for e,k in rw if e=='client_write'}
    ck(read==set(TO_PS) and write==set(FROM_PS) and not errors,'signal Value access')
    ck(len(ticks)>5 and len(ioids)==1,'single PS client for value traffic')
    if not partial:
        ck(not counts['failed'] and counts['listening']==counts['complete']==counts['stopping']==1,'loopback server completion')
        ck(len(jobs)==counts['job_end']==tr['GRIP']==tr['RELEASE']==tr['JOB'] and len(o['ATTACH'])==2*len(jobs),'one grip/drop pair per order')
        ck(len(reaches)==len(segments)+1,'all input segments acknowledged')
        if mode=='all':ck([(k,n) for _,k,n in jobs]==routes() and len(set((k,n) for _,k,n in jobs))==32,'coverage of 16 slots x 2')
        if mode=='show':ck([(k,n) for _,k,n in jobs]==[(2,2),(1,2),(2,15),(1,15),(2,15),(1,15)],'course demonstration sequence')
    runs=jobs[:-1] if partial else jobs
    err_chip=max(float(p['chip_error']) for p in ps)
    y_peak=max(p['read_j1_j3_j2'][1] for p in ps)
    one_to_one=max(abs(p['target_j1_j3_j2'][1]-p['plc_xyz'][1]) for p in ps)
    ck(err_chip<=.03 and y_peak<=5.002 and one_to_one<.001,'chip or Y drift')
    if mode not in ('hand',):ck(abs(y_peak-5.)<=.001 and max(feedback['ActualPosY'])<=5.002 and min(feedback['ActualPosY'])>=-.002 and set(feedback['PS_Y5'])=={False,True},'measured fork stroke and flag')
    table=[['工单','库位','方向','PS 托盘','抓取步','释放步','取盘世界坐标 mm','放盘世界坐标 mm','最大落点偏差 mm','Y 关节 mm','取料 Z 抬升 mm','放料 Z 下降 mm','随行采样数','最大随行差 mm','PS 关节/服务器最大到位差 mm','判定']]
    stages=[['工单','库位','方向','步号','PLC 侧模拟实位 XYZ mm','PS 目标 j1 j3 j2 mm','PS 实测 j1 j3 j2 mm','UA 反馈 XYZ mm','反馈时帧号','PS 相对时间 s','PS 状态','PS 挂载托盘']]
    for j,k,n in runs:
        before=len(bad);label=f'S{n:02d}';desc='入库' if k==1 else '出库'
        group=[p for p in ps if p['job']==j]
        a=[e for e in ev if int(e[3])==j and e[7]=='GRIP'];b=[e for e in ev if int(e[3])==j and e[7]=='RELEASE']
        if not ck(len(a)==len(b)==1 and group,f'{j}: events'):continue
        a,b=a[0],b[0];tray=a[8]
        src,dst=((-1038.,-515.5,918.),shelf_world(n)) if k==1 else (shelf_world(n),(-202.,-509.5,918.))
        drop_err=max(math.dist(vec(a[9]),src),math.dist(vec(b[9]),dst))
        ck(tray==b[8] and tray in trays and drop_err<.03 and a[6] in ('3','4') and b[6] in ('9','10'),f'{j}: selection or timing')
        if mode in ('all','show','quick','pair') and n in (2,6,15):ck(tray=={2:'YL_2',6:'YL_6',15:'CP_15'}[n],f'{j}: original tray')
        ck(all(p['slot']==n and p['kind']==k and not p['stopping'] for p in group),f'{j}: job metadata')
        ck(all(p[trays[tray]]==tool for p in group if p['held']==tray) and any(p[trays[tray]]==base and p['state']=='PLACED' and math.dist(p[tray],dst)<.03 for p in group),f'{j}: parent')
        follow=[]
        for p in group:
            if p['step'] not in (5,6,7):continue
            x,y,z=p['read_j1_j3_j2']
            follow.append(math.dist(p[tray],(-192-x,-331.5-y,907.498+z)))
            ck(p['held']==tray,f'{j}: tray lost')
        ck(len(follow)>0 and max(follow)<.03,f'{j}: carrying offset')
        if mode=='pace':
            # This stimulus has no between-step waits. Check the measured plateaux
            # while the other axes move, not an invented acknowledgement per step.
            peaks=[];positions={}
            for s in [3,4,5,8,9,10]:
                row=[p for p in group if p['step']==s]
                if not ck(len(row)>0,f'{j}: phase {s} not seen'):continue
                if s in (4,9):peaks.append(max(p['read_j1_j3_j2'][1] for p in row))
                if s in (3,5,8,10):
                    part=row[-min(4,len(row)):]
                    positions[s]=statistics.median(p['read_j1_j3_j2'][2] for p in part)
                    ck(max(abs(p['sensor_xyz'][2]-positions[s]) for p in part)<.05,f'{j}: JDS Z hold step {s}')
            if len(positions)!=4 or len(peaks)!=2:continue
            lift=positions[5]-positions[3];fall=positions[8]-positions[10]
            ck(abs(lift-15)<.05 and abs(fall-15)<.05 and all(abs(y-5)<.01 for y in peaks),f'{j}: free-run stroke')
            table.append([j,label,desc,tray,a[6],b[6],a[9],b[9],round(drop_err,6),round(min(peaks),5),round(lift,5),round(fall,5),len(follow),round(max(follow,default=999),6),'自由运行，无逐步等待','通过' if len(bad)==before else '复核'])
            continue
        end={};ack={}
        for step in range(14):
            data=[p for p in group if p['step']==step]
            rec=[r for r in reaches if r['job']==j and r['step']==step]
            if not ck(data and len(rec)==1,f'{j}: missing step {step}'):continue
            point=rec[0]
            r=tuple(point['feedback']['ActualPos'+axis] for axis in 'XYZ')
            best=min(data,key=lambda p:math.dist(p['read_j1_j3_j2'],point['expected'])+math.dist(p['sensor_xyz'],r))
            end[step]=best['read_j1_j3_j2'];ack[step]=math.dist(r,end[step])
            ck(ack[step]<.08 and math.dist(best['target_j1_j3_j2'],point['expected'])<.002 and math.dist(end[step],point['expected'])<.05 and math.dist(best['sensor_xyz'],r)<.08,f'{j}/{step}: endpoint')
            stages.append([j,label,desc,step,xyz(best['plc_xyz']),xyz(best['target_j1_j3_j2']),xyz(end[step]),xyz(r),point['frame'],best['PS_time'],best['state'],best['held']])
        if len(end)<14:continue
        peak=max(e[1] for e in end.values())
        lift=end[4][2]-end[3][2];fall=end[8][2]-end[9][2]
        ck(abs(lift-15)<.04 and abs(fall-15)<.04 and all(abs(end[s][1]-(5 if s in [3,4,8,9] else 0))<.04 for s in range(14)),f'{j}: 5/15 mm')
        table.append([j,label,desc,tray,a[6],b[6],a[9],b[9],round(drop_err,6),round(peak,5),round(lift,5),round(fall,5),len(follow),round(max(follow,default=999),6),round(max(ack.values()),6),'通过' if before==len(bad) else '复核'])

    belt=[['通道','方向命令','有效采样对','表面标线有向位移 mm','该带托盘有向位移 mm','三轴未使能采样对']]
    if mode in ('quick','all','manual','show'):
        for lane,item in [(1,'YL_2'),(5,'CP_7')]:
            name='FF0'+str(lane);marker='marker'+str(lane)
            for v in (1,-1,0):
                pairs=[(a,b) for a,b in zip(ps,ps[1:]) if not a['running'] and not b['running'] and a[name]==b[name]==v and a['job']==b['job'] and a['job']<=1 and b['wall_ms']-a['wall_ms']<400]
                distances=[(b[marker][1]-a[marker][1]+182)%364-182 for a,b in pairs]
                moves=[b[item][1]-a[item][1] for a,b in pairs]
                off=sum(all(not a['enable'+t] for t in 'XYZ') for a,b in pairs)
                sign=v*(1 if lane==5 else -1)
                if v:
                    ck(off>=2 and min((x*sign for x in distances),default=-1)>-.001 and sum(distances)*sign>10,name+' direction '+str(v))
                    if lane==5 or mode!='manual':ck(min((x*sign for x in moves),default=-1)>-.001 and sum(moves)*sign>10,name+' pallet '+str(v))
                else:
                    ck(len(pairs)>3 and max((abs(x) for x in distances+moves),default=100)<.001,name+' at rest')
                belt.append([name,v,len(pairs),round(sum(distances),4),round(sum(moves),4),off])
        ck(any(p['FF01']==1 and p['FF05']==-1 for p in ps),'simultaneous opposite belt commands')
        ck(all(any(p['FF01']==q and p['FF05']==r for p in ps) for q,r in [(0,1),(-1,0),(0,0)]),'independent belts')
        ck(any(p['job']==0 and not p['enableY'] and abs(p['read_j1_j3_j2'][1]-5)<.01 for p in ps),'manual hold')
        ck(all(any(r['label']=='手动 '+x for r in reaches) for x in ['X+','X-','Y+','Y-','Z+','Z-']),'manual movements')
        manual=[p for p in ps if p['job']==0]
        for i in range(3):
            stream=[p['read_j1_j3_j2'][i] for p in manual]
            ck(any(y-x>.1 for x,y in zip(stream,stream[1:])) and any(y-x<-.1 for x,y in zip(stream,stream[1:])),'manual signed travel '+str(i))
    med=statistics.median((b-a)/1e6 for a,b in zip(ticks,ticks[1:]))
    results=dict(verdict=('PARTIAL' if partial else 'PASS') if not bad else 'REVIEW',issues=bad,source=d.name,
                 mode=mode,factor=hist['factor'],run_ids=sorted(ids),sessions=sessions,
                 PSZ=hist['ps_sha256'],DLL=hist['extension_sha256'],PS_PID=o['COMMAND'][0][0],PS_time_s=float(ps[-1]['PS_time']),
                 wall_s=ps[-1]['wall_ms']/1000,PS_worker_exit=txt(d/'exit.txt').strip() if (d/'exit.txt').exists() else None,
                 forced_exit=(d/'worker-close.txt').exists(),samples=len(ps),frames=len(set(p['frame'] for p in ps)),events=dict(tr),
                 jobs=len(runs),rows=len(table)-1,stage_rows=len(stages)-1,max_chip_offset_change_mm=err_chip,max_Y_mm=y_peak,max_Y_scale_error_mm=one_to_one,
                 signals_read=len(read),signals_written=len(write),read_values=sum(n for (e,k),n in rw.items() if e=='client_read'),
                 written_values=sum(n for (e,k),n in rw.items() if e=='client_write'),interval_ms_median=round(med,2),
                 Value_errors={str(k):v for k,v in errors.items()},nonValue_status={str(k):v for k,v in attrs.items()},ua_events=counts,feedback_checks=len(foot),
                 feedback_max_at_ack_mm=max(foot,default=None),feedback_range={k:[min(v),max(v)] for k,v in feedback.items()})
    if not partial:results['files']={f:digest(d/f) for f in ('ps.tsv','ua.jsonl','start.json','options.json','ps.json')}
    save_csv(out/'routes.csv',table);save_csv(out/'positions.csv',stages)
    save_csv(out/'belts.csv',belt)
    save_csv(out/'events.csv',[['墙钟 ms','PS s','帧号','工单','方向','库位','步','事件','对象','备注或坐标','关节 j1 j3 j2','PLC 侧模拟实位 XYZ']]+ev)
    save_csv(out/'io.csv',[['操作','变量','采样数','Value 非 Good 数']]+[[e,k,rw[e,k],sum(v for (s,_),v in errors.items() if s==k)] for e,k in sorted(rw)])
    save_json(out/'result.json',results)
    print(d.name,results['verdict'],'routes',len(table)-1,'samples',len(ps),'errors',len(bad),bad[:10])
    return 1 if bad else 0
if __name__=='__main__':
    ap=argparse.ArgumentParser(description='Check a recorded Stage40 run. Source is read-only.')
    ap.add_argument('run',type=Path);ap.add_argument('new_report',type=Path);ap.add_argument('--partial',action='store_true')
    args=ap.parse_args()
    raise SystemExit(analyze(args.run,args.new_report,args.partial))

