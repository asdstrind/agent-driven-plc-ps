from core40 import *
from collections import defaultdict,Counter
sys.path.insert(0,str(E/'ps40'))
from Check import frames,digest,vec,shelf_world,xyz,save_csv
def objects(path):
    result={}
    for row in read(path).splitlines():
        z=row.split('\t')
        if z[0]=='OBJ':
            assert z[1] not in result
            result[z[1]]=z[1:]
    return result
def compare(path,name,ref,out):
    a=objects(path)
    issues=[];counters=Counter()
    table=[['对象ID','对象名','类型','父对象','绝对平移 mm','RPY rad','下界 mm','上界 mm','最大坐标误差','标识及父子关系一致']]
    maxerr=0
    for k in sorted(ref.keys()|a.keys()):
        if k not in ref or k not in a:
            issues.append(('id',k))
            continue
        x,y=ref[k],a[k]
        if len(x)!=11 or len(y)!=11:
            issues.append(('column',k,x,y));continue
        if x[:7]!=y[:7]:issues.append(('identity',k,x[:7],y[:7]))
        err=0
        for col in range(7,11):
            if bool(x[col])!=bool(y[col]):issues.append(('missing',k,col));continue
            if x[col]:
                z=math.dist(vec(x[col]),vec(y[col]))
                if z>(.0002 if col==8 else .02):issues.append(('distance',k,col,z,x[col],y[col]))
                err=max(err,z)
        maxerr=max(maxerr,err)
        counters['boxes']+=bool(y[9] and y[10]);counters['items']+=1
        table.append([*y[:3],y[6],*y[7:11],err,x[:7]==y[:7]])
    save_csv(out/(name+'.csv'),table)
    print(name,dict(counters),len(a),len(issues),maxerr,issues[:2])
    return dict(items=len(a),boxes=counters['boxes'],max_delta=maxerr,diff=issues)
def audit(n,local,ls,field,fs):
    out=fresh(n)
    R=S/'evidence';b=R/local;f=R/field
    std=objects(b/'ps.tsv')
    assert len(std)==534
    h={};geo={}
    geo['Stage34']=compare(P/'Stage34/evidence/bind01.tsv','Stage34',std,out)
    geo['field_before']=compare(f/'ps.tsv','field_before',std,out)
    for mode,d,r in (('local',b,ls),('field',f,fs)):
        t=frames(R/r)
        study=d/('Warehouse40.psz' if mode=='local' else 'Warehouse40_PLC.psz')
        logs=frames(d)
        assert all(x['DONE'] and not x['FAIL'] for x in [logs,t])
        assert Path(t['STUDY'][0][0]).name==study.name
        assert int(t['COMMAND'][0][0])!=int(logs['COMMAND'][0][0])
        geom=compare(R/r/'ps.tsv',mode,std,out)
        geo[mode]=geom
        assert len(t['INITIAL'])==4 and len(t['CHIP'])==9 and all(x[2]=='2,18,1' for x in t['CHIP'])
        assert all(math.dist(vec(x[1]),shelf_world(int(x[0])))<.00001 for x in t['SLOT']) and len(t['SLOT'])==16
        assert all(x[-1]=='True' for x in t['DISABLED']) and len(t['DISABLED'])==7
        assert len(t['AXIS'])==len(t['SENSOR'])==3 and all('S40_FrameId' in x[1] for x in t['AXIS'])
        assert sorted(x[:2] for x in t['SENSOR'])==[['jds_parameterX','j1'],['jds_parameterY','j3'],['jds_parameterZ','j2']]
        pins={x['name']:x for x in load(E/'24c-check/nodes.json')}
        conn='WarehouseStage191UacLab' if mode=='local' else 'Warehouse40_PLC'
        for k in t['SIGNAL']:
            pin=pins[k[0].strip('"')]
            assert k==['"'+pin['name']+'"',pin['type'],'True',conn,'-1','-1',str(pin['writable']),'True'],k
        assert len(t['SIGNAL'])==len(pins)==26
        with zipfile.ZipFile(study) as z,zipfile.ZipFile(S/'Base.psz') as basezip:
            assert z.testzip() is None
            a={i.filename for i in z.infolist() if i.filename.startswith('EngData/') and not i.is_dir()}
            base={i.filename for i in basezip.infolist() if i.filename.startswith('EngData/') and not i.is_dir()}
            assert a==base
            changes=sorted(p for p in a if z.read(p)!=basezip.read(p))
            xml=et.fromstring(z.read('StandaloneStudy_PsState.xml'))
            names=Counter((p.findtext('SigExternalConnectionName') or '') for p in xml.findall('.//Signals/item/Signal'))
            assert names[conn]==26
            assert sum(1 for p in a if p.endswith('.jt'))==sum(1 for p in base if p.endswith('.jt'))
            h[mode]=dict(name=study.name,sha256=sig(study),bytes=study.stat().st_size,savePID=logs['COMMAND'][0][0],inspectPID=t['COMMAND'][0][0],channels=names,active=len(t['SIGNAL']),calibration=t['SLOT'],legacy_disabled=t['DISABLED'],native_axes=t['AXIS'],joint_sensors=t['SENSOR'],crc=True,entries=len(z.namelist()),engdata=len(a),models=len([p for p in a if p.endswith('.jt')]),reserialized=changes,jtk_messages=read(d/'ps.stderr').count('Failed to initialize JtkPart.'),inspect_jtk_messages=read(R/r/'ps.stderr').count('Failed to initialize JtkPart.'))
        print(mode,h[mode]['channels'],h[mode]['jtk_messages'],h[mode]['inspect_jtk_messages'])
    dump(out/'studies.json',h);dump(out/'geometry.json',geo)
    assert not any(x['diff'] for x in geo.values())
if __name__=='__main__':audit(*sys.argv[1:])

