from plc38 import *
from itertools import count
manual=obj(C/'hmi/screen-0.xml')
home=obj(C/'hmi/screen-1.xml')
t0=obj(C/'hmi/tags-0.xml')
assert at(manual,'Name')=='手动控制' and at(home,'Name')=='进入系统'
def number_ids(b,dec=False):
    itr=count(0)
    for e in b.iter():
        if 'ID' in e.attrib:e.set('ID',format(next(itr),'d' if dec else 'X'))
def item(b,n):
    (e,)=b.xpath('.//*[@CompositionName="ScreenItems"][AttributeList/ObjectName=$n]',n=n)
    return deepcopy(e)
def txt(e,k,v):
    (t,)=e.xpath('ObjectList/MultilingualText[@CompositionName=$k]/ObjectList/MultilingualTextItem/AttributeList/Text',k=k)
    for ch in list(t):t.remove(ch)
    t.text=None
    if v:et.SubElement(et.SubElement(t,'body'),'p').text=v
def color(h):return ', '.join(str(int(h[i:i+2],16)) for i in (0,2,4))
def tags(d,coding='Unicode',ht='WString',style='bytes',pt='WString'):
    base={at(v,'Name'):v for v in t0.iter('Hmi.Tag.Tag')}
    table=deepcopy(t0);prop(table,Name='自动作业')
    ol=table.find('ObjectList')
    for e in list(ol):ol.remove(e)
    maps={}
    def tag(key,ty,period='100 ms',db='自动任务',size=0):
        name='Auto_'+key
        pick={'Bool':'使能按钮','DInt':'XCode','LReal':'xPosition','WString':'XCode'}[ty]
        v=deepcopy(base[pick]);ol.append(v);prop(v,Name=name)
        for fld,val in [('ControllerTag',db+'.'+key),('Connection','HMI_连接_1'),('AcquisitionCycle',period)]:
            v.find('LinkList/'+fld+'/Name').text=val
        if ty=='WString':
            length=dict(bytes=4+2*size,chars=size,plain=2*size)[style]
            prop(v,Coding=coding,Length=str(length))
            v.find('LinkList/DataType/Name').text=pt
            v.find('LinkList/HmiDataType/Name').text=ht
        for e in v.findall('.//MultilingualTextItem/AttributeList/Text'):e.text=None
        maps[name]=[db+'.'+key,ty,period,at(v,'Coding'),at(v,'Length')]
    for k in ('InSlot','OutSlot'):tag(k,'DInt')
    for k in ('InReq','OutReq','StopReq','ClearReq','Running','Stopping','Done','Homed','ForkBack'):tag(k,'Bool')
    for k in ('Slot','StepNo','Code','ErrorID','ErrorAxis'):tag(k,'DInt')
    for k in ('XPos','YPos','ZPos'):tag(k,'LReal')
    for k in ('YFront','Lift'):tag(k,'LReal','1 s','自动参数')
    tag('ActionText','WString',size=16)
    tag('HintText','WString',size=20)
    number_ids(table,True)
    xml(d/'tags.xml',table);dump(d/'tags.json',maps)
    print(len(maps),'auto tags',maps['Auto_HintText'])
def makefolder(n):
    d=E/n;d.mkdir();return d
if __name__=='__main__' and sys.argv[1]=='tags':tags(makefolder(sys.argv[2]),*sys.argv[3:])

