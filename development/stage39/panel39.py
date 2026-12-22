"""Derive all KTP controls and tag templates from the actual 12-baseline export."""
from build39 import *
HOME='进入系统'
TABLE='传送带与挡块'
home=obj(BASE/'hmi/screen-2.xml')
auto=obj(BASE/'hmi/tags-1.xml')
assert at(home,'Name')==HOME and at(auto,'Name')=='自动作业'
keys=[k for k,ty,mode,desc in fields() if k.endswith('Key')]
texts=[k for k,ty,mode,desc in fields() if k.endswith('Text')]
hv='CV_'
navy='102F42';ink='133447';bg='EAF0F2';white='FFFFFF';slate='355870';line='C4D6DD'
teal='006D69';blue='145A89';ice='E1F0F6';mint='D4EEE7';dark='092738';cream='FFF0D3';brown='773B15';red='AC322E'
def color(h):return ', '.join(str(int(h[i:i+2],16)) for i in (0,2,4))
def controls(b):return {at(x,'ObjectName'):x for x in b.xpath('.//*[@CompositionName="ScreenItems"]')}
def item(key):return deepcopy(controls(home)[key])
def txt(e,k,v):
    (t,)=e.xpath('ObjectList/MultilingualText[@CompositionName=$k]/ObjectList/MultilingualTextItem/AttributeList/Text',k=k)
    for ch in list(t):t.remove(ch)
    t.text=None
    if v:et.SubElement(et.SubElement(t,'body'),'p').text=v
def cap(t,k='Text'):
    return ''.join(t.xpath('ObjectList/MultilingualText[@CompositionName=$k]/ObjectList/MultilingualTextItem/AttributeList/Text//p/text()',k=k)).strip()
def button(t,s):
    for k in ('TextOff','TextOn'):txt(t,k,s)
def fontsize(c,sz):
    for e in c.iter('FontSize'):e.text=str(sz)
def events(c):
    return {at(v,'Name'):v.find('.//Hmi.Event.FunctionListEventHandler/ObjectList') for v in c.findall('ObjectList/Hmi.Event.Event')}
def nav(c,s,dest,entry):
    button(c,s)
    ev=events(c)
    assert set(ev)=={'Click','Press'} and len(ev['Click'])==1 and at(ev['Click'][0],'Name')=='ActivateScreen'
    ev['Click'][0].find('.//LinkList/Value/Name').text=dest
    grp=ev['Press'];root=deepcopy(grp[0] if entry else events(item('Stop'))['Press'][0])
    assert at(root,'Name')==('ResetBit' if entry else 'SetBit')
    for child in list(grp):grp.remove(child)
    for name in (keys if entry else ['LeaveReq']):
        z=deepcopy(root);z.find('.//LinkList/Value/Name').text=hv+name;grp.append(z)
def htags(d):
    base={at(v,'Name'):v for v in auto.iter('Hmi.Tag.Tag')}
    table=deepcopy(auto);prop(table,Name=TABLE)
    ol=table.find('ObjectList')
    for el in list(ol):ol.remove(el)
    maps={}
    assert len(keys)==10 and len(texts)==4
    for key in keys+['LeaveReq']+texts:
        istext=key in texts
        v=deepcopy(base['Auto_ActionText' if istext else 'Auto_OutReq']);ol.append(v)
        name=hv+key;prop(v,Name=name)
        v.find('LinkList/ControllerTag/Name').text=DB+'.'+key
        for e in v.findall('.//MultilingualTextItem/AttributeList/Text'):e.text=None
        link=lambda k:v.findtext('LinkList/'+k+'/Name')
        assert link('DataType')==link('HmiDataType')==('WString' if istext else 'Bool')
        assert at(v,'Coding')=='Binary' and at(v,'Length')==('16' if istext else '1')
        assert link('Connection')=='HMI_连接_1' and link('AcquisitionCycle')=='100 ms' and at(v,'AddressAccessMode')=='Symbolic'
        maps[name]=[link(k) for k in ('ControllerTag','DataType','HmiDataType','Connection','AcquisitionCycle')]+[at(v,'Length'),at(v,'Coding')]
    reid(table,True);xml(d/'tags.xml',table);dump(d/'tagmap.json',maps)
    print(len(maps),'KTP tags')
def home_screen(d):
    b=deepcopy(home)
    pool=b.find('ObjectList/Hmi.Screen.ScreenLayer/ObjectList')
    c=controls(b)
    txt(c['Edition'],'Text','STAGE 39     空载演示')
    txt(c['Tip1'],'Text','自动前确认三轴参考位置和货叉缩回。切换画面不会停止自动任务。')
    for i,k in enumerate(('ToManual','ToIn','ToOut')):
        x=18+i*194
        for t,sz in ((c[k],21),(c['Route'+str(i)],16)):
            prop(t,Left=x,Width=182);fontsize(t,sz)
    n=item('ToManual')
    prop(n,ObjectName='ToConveyor',Left=600,Width=182,BackColor=color(navy),BorderColor=color(navy),TabIndex=3)
    nav(n,'传送带与挡块',FC,True);fontsize(n,20)
    z=item('Route0')
    prop(z,ObjectName='Route3',Left=600,Width=182,BackColor=color('DDE6ED'),ForeColor=color(navy))
    txt(z,'Text','两侧独立操作');fontsize(z,16)
    prop(c['Stop'],TabIndex=4)
    c['Route2'].addnext(n);n.addnext(z)
    assert len(controls(b))==25
    reid(b);xml(d/'home.xml',b)
class Screen:
    def __init__(self):
        self.root=deepcopy(home)
        prop(self.root,BackColor=color(bg),Name=FC,Number=5)
        self.pool=self.root.find('ObjectList/Hmi.Screen.ScreenLayer/ObjectList')
        for e in list(self.pool):self.pool.remove(e)
        self.tab=0
    def put(self,src,n,box,sz,back,fg,border=0,edge=None,active=False):
        t=item(src);l,y,w,h=box
        prop(t,ObjectName=n,Left=l,Top=y,Width=w,Height=h,BackColor=color(back),ForeColor=color(fg),BorderWidth=border,BorderColor=color(edge or back),TabIndex=self.tab if active else -1)
        if active:self.tab+=1
        fontsize(t,sz);self.pool.append(t);return t
    def label(self,n,box,s,sz,fg,back,align='Center',pad=0):
        t=self.put('Route0',n,box,sz,back,fg)
        prop(t,HorizontalAlignment=align,LeftMargin=pad)
        txt(t,'Text',s)
    def field(self,key,box,col,shade):
        t=self.put('LiveAction',key,box,22,shade,col,1,line)
        assert at(t,'Mode')=='Output' and at(t,'DataFormat')=='String' and at(t,'Enabled')=='false'
        t.find('.//Tag/Name').text=hv+key
        prop(t,FieldLength=4)
        a=t.find('AttributeList');a.remove(a.find('FormatPattern'))
    def btn(self,key,box,s,fill):
        t=self.put('Stop',key,box,21,fill,white,1,fill,True)
        button(t,s)
        assert set(events(t))=={'Press','Release'}
        for fld in t.findall('.//LinkList/Value/Name'):fld.text=hv+key
    def end(self,d):
        reid(self.root);xml(d/'screen.xml',self.root)
def new_screen(d):
    b=Screen()
    b.label('Title',(0,0,302,54),FC,23,white,navy)
    b.put('Running','AutoState',(302,0,136,54),16,ice,ink)
    b.put('Estop','Estop',(438,0,126,54),16,cream,brown)
    t=b.put('ToManual','ToHome',(568,0,232,54),18,slate,white,1,slate,True)
    nav(t,'清除外围命令并返回',HOME,False)
    for n,x,side,accent,shade in [(1,12,'出库',blue,ice),(5,406,'入库',teal,mint)]:
        F=f'FF0{n}';S=f'ST0{n}'
        b.label('Station'+str(n),(x,66,382,43),side+'平台',20,white,accent)
        b.label(F+'Label',(x,109,234,53),F+'  传送带命令',19,ink,white,'Left',15)
        b.field(F+'Text',(x+234,109,148,53),accent,shade)
        b.btn(F+'FwdKey',(x,170,122,66),'正转',accent)
        b.btn(F+'RevKey',(x+130,170,122,66),'反转',slate)
        b.btn(F+'StopKey',(x+260,170,122,66),'停止',red)
        b.label(S+'Label',(x,250,234,53),S+'  挡块命令',19,ink,white,'Left',15)
        b.field(S+'Text',(x+234,250,148,53),accent,shade)
        b.btn(S+'UpKey',(x,311,187,62),'升起',accent)
        b.btn(S+'DownKey',(x+195,311,187,62),'下降',slate)
    b.label('ReverseHint',(12,383,776,40),'换向先停带，确认停稳后松键再按。返回首页清除两侧命令，不停止三轴。',17,ink,white)
    b.label('Unbound',(0,432,800,48),'仅显示命令。挡块未接实体输出，电机运行、光电及到位反馈均未接入。',17,brown,cream)
    b.end(d)
def check(b):
    from PIL import ImageFont
    import itertools
    cs=controls(b);rects=[];idx=[]
    for k,c in cs.items():
        l,y,w,h=[int(at(c,a)) for a in ('Left','Top','Width','Height')]
        assert l>=0 and y>=0 and l+w<=800 and y+h<=480,(k,l,y,w,h)
        rects.append((k,l,y,l+w,y+h))
        if at(c,'TabIndex')!='-1':idx.append(int(at(c,'TabIndex')))
        sz=int(c.findtext('.//FontSize'));font=ImageFont.truetype(r'C:\Windows\Fonts\simsun.ttc',sz)
        labels=[cap(c,n) for n in ('Text','TextOff','TextOn')]
        if k in texts:labels+=['无命令','停止','正转','反转','升起','下降']
        if k=='LiveAction':labels+=['移动到出库位置']
        if at(c,'DataFormat')=='Decimal':labels.append(at(c,'FormatPattern').replace('s','-'))
        for txt1 in labels:
            if not txt1:continue
            margin=int(at(c,'LeftMargin') or '0')+int(at(c,'RightMargin') or '0')+2*int(at(c,'BorderWidth') or '0')
            assert font.getlength(txt1)+margin+6<=w and sz+6<=h,(k,txt1,font.getlength(txt1),margin,w,h)
    for (k,l,y,r,p),(a,f,t,z,g) in itertools.combinations(rects,2):
        assert max(l,f)>=min(r,z) or max(y,t)>=min(p,g),(k,a)
    assert sorted(idx)==list(range(len(idx))),idx
    print(at(b,'Name'),len(cs),'controls,',len(idx),'interactive, layout pass')
def prep(n):
    d=fresh(n);htags(d);home_screen(d);new_screen(d)
    for f in ['screen','home']:check(obj(d/(f+'.xml')))
def tagplan(n,src):
    d=E/n/'hmi'
    plan(n,CTX+[imp(HT,E/src/'tags.xml'),f'list|{HT}',exp(f'{HT}/Find({TABLE})',d/'tags-2.xml'),'get|project/IsModified'])
def screenplan(n,src):
    d=E/n/'hmi'
    plan(n,CTX+[imp(HS,E/src/'screen.xml'),f'list|{HS}',imp(HS,E/src/'home.xml'),f'list|{HS}','compilehw|HMI_1',exp(f'{HS}/Find({FC})',d/'screen-4.xml'),exp(f'{HS}/Find({HOME})',d/'screen-2.xml'), 'get|project/IsModified'])
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
