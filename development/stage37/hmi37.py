"""Build two native WinCC Basic screens from the V16 project's exported object classes."""
from base37 import *
import itertools
art=A/'hmi'
m=obj(art/'screen-4.xml')
h=obj(art/'screen-1.xml')
diag=obj(art/'screen-8.xml')
def item(screen,name):
    (c,)=screen.xpath('.//*[@CompositionName="ScreenItems"][AttributeList/ObjectName=$n]',n=name)
    return deepcopy(c)
def prop(el,**kv):
    for k,v in kv.items():xml_at(el,k,v)
def label(el,k,value):
    (e,)=el.xpath('ObjectList/MultilingualText[@CompositionName=$k]/ObjectList/MultilingualTextItem/AttributeList/Text',k=k)
    for c in list(e):e.remove(c)
    e.text=None
    if value:ET.SubElement(ET.SubElement(e,'body'),'p').text=value
def recolor(code):
    return ', '.join(str(int(code[i:i+2],16)) for i in (0,2,4))
def index_all(node,hexadecimal=True):
    seq=itertools.count(0)
    for c in node.iter():
        if 'ID'in c.attrib:c.set('ID',format(next(seq),'X') if hexadecimal else str(next(seq)))
    assert len(set(node.xpath('//@ID')))==len(node.xpath('//@ID'))
def tag_table(out):
    t=obj(art/'tags-0.xml')
    types={}
    for f in sorted(art.glob('tags-*.xml')):
        for v in obj(f).iter('Hmi.Tag.Tag'):
            typ=v.findtext('LinkList/DataType/Name')
            if typ not in types:types[typ]=v
    old=t.find('ObjectList')
    for node in list(old):old.remove(node)
    tags={}
    def add(n,symbol,ty='Bool',cycle='500 ms'):
        v=deepcopy(types[ty]); assert n not in tags
        xml_at(v,'Name',n)
        tags[n]=[symbol,ty,cycle]
        for tag,txt in [('ControllerTag',symbol),('Connection','HMI_连接_1'),('AcquisitionCycle',cycle)]:v.find('LinkList/'+tag+'/Name').text=txt
        assert len(v.findall('.//Hmi.Event.Event'))==0
        old.append(v)
    for nm in ['使能按钮','面板复位','自动手动','急停按钮']:add(nm,nm,'Bool','100 ms')
    for nm in ['Reopen','HeldTooLong','Conflict']:add(nm,'手动状态.'+nm)
    for a in argsAxis:
        x=a.lower()
        for k in ['Forward','Backward','SetHome']:add(x+k,x+k,'Bool','100 ms')
        add(x+'Position',x+'axis.ActualPosition','LReal','100 ms')
        add('v'+x,'轴速度.v'+x,'Real')
        for k,typ in [('Enabled','Bool'),('Error','Bool'),('Code','DInt'),('Alarm','DInt'),('SpeedOK','Bool'),('ZeroDone','Bool')]:
            add(a+k,'手动状态.'+a+k,typ)
    index_all(t,False);wrxml(out/'tags.xml',t)
    return tags
navy='102F42';ink='123447';bg='EAF0F2';white='FFFFFF';pale='D6E3E8';slate='36586D'
dark='0B2535';teal='006B70';blue='115A8B';mint='91E1BA';cream='FFF1D0';orange='FFC478';warn='AC4C19';red='FF9E92'
class Screen:
    def __init__(self,base,back):
        self.root=deepcopy(base);prop(self.root,BackColor=recolor(back))
        self.pool=self.root.find('ObjectList/Hmi.Screen.ScreenLayer/ObjectList')
        for n in list(self.pool):self.pool.remove(n)
        self.tab=0
    def put(self,c,n,box,sz,back,fg,border=0,edge=None,touch=False):
        x,y,w,ht=box
        prop(c,ObjectName=n,Left=x,Top=y,Width=w,Height=ht,BackColor=recolor(back),ForeColor=recolor(fg),BorderWidth=border,BorderColor=recolor(edge or back),TabIndex=self.tab if touch else -1)
        if touch:self.tab+=1
        for f in c.iter('FontSize'):f.text=str(sz)
        self.pool.append(c)
        return c
    def text(self,n,box,txt,sz=16,col=ink,back=bg,align='Center',margin=0):
        t=self.put(item(m,'Axis_x'),n,box,sz,back,col)
        prop(t,HorizontalAlignment=align,LeftMargin=margin)
        label(t,'Text',txt)
    def button(self,n,box,txt,key,sz=21,col=blue,fg=white):
        t=self.put(item(m,'xForward'),n,box,sz,col,fg,1,col,True)
        for state in ['Off','On']:label(t,'Text'+state,txt)
        for v in t.findall('.//LinkList/Value/Name'):v.text=key
    def nav(self,n,box,txt,dest,sz=18,col=teal):
        t=self.put(item(m,'BackToRoot'),n,box,sz,col,white,1,col,True)
        for state in ['Off','On']:label(t,'Text'+state,txt)
        for e in t.findall('ObjectList/Hmi.Event.Event'):
            if at(e,'Name')=='Click':e.find('.//LinkList/Value/Name').text=dest
            else:
                assert at(e,'Name')=='Press'
                pool=e.find('.//Hmi.Event.FunctionListEventHandler/ObjectList')
                sample=deepcopy(pool[0]);assert at(sample,'Name')=='ResetBit'
                for v in list(pool):pool.remove(v)
                for name in [a+k for a in 'xyz' for k in ('Forward','Backward','SetHome')]+['面板复位']:
                    v=deepcopy(sample);v.find('.//LinkList/Value/Name').text=name;pool.append(v)
    def switch(self,n,box,key,off,on,sz=16,offcol=pale,oncol=mint,touch=False):
        t=self.put(item(m,'使能' if touch else 'LPowerReady'),n,box,sz,slate if touch else 'BACBD4',dark,1 if touch else 0,navy,touch)
        if not touch:
            col,fg=('E0EBEF',ink)
            if n in ('Dial','Mode'):col,fg='C1E9E7','0A4949'
            if n in ('EstopInput','Estop'):col,fg='FAEAD3','793700'
            if n.endswith('Fault'):col,fg='FCF0EA','892B1D'
            if n.endswith('State'):col,fg='D4EEE8','04544C'
            if n.endswith('Valid'):col,fg='D8E8F2','1F526B'
            prop(t,Mode='TextSwitchButton',BackColor=recolor(col),ForeColor=recolor(fg))
        prop(t,ShowCaption='false',InnerBackColorOff=recolor(offcol),InnerBackColorOn=recolor(oncol))
        label(t,'CaptionText','');label(t,'TextOff',off);label(t,'TextOn',on)
        t.find('.//Tag/Name').text=key
    def field(self,n,box,key,kind):
        raw,sz,fmt,back,col,bd={'pos':(item(m,'xPosition'),19,'s9999.999',white,ink,'C9D8DF'),
            'vel':(item(m,'vxSpeed'),19,'99.9','E7F7FF',blue,'267DAA'),
            'mc':(item(diag,'NXErrorID'),16,'99999',white,ink,'C9D8DF'),
            'to':(item(diag,'NXErrorID'),16,'99999',pale,ink,'C9D8DF')}[kind]
        t=self.put(raw,n,box,sz,back,col,2 if kind=='vel' else 1,bd,kind=='vel')
        prop(t,FormatPattern=fmt,FieldLength=len(fmt),Enabled='true' if kind=='vel' else 'false')
        t.find('.//Tag/Name').text=key
    def done(self,path):
        index_all(self.root)
        wrxml(path,self.root)
def draw(out):
    u=Screen(m,bg)
    u.text('Title',(0,0,238,56),'三轴手动控制',24,white,navy)
    u.text('DialLabel',(238,0,69,56),'旋钮',17,pale,navy)
    u.switch('Dial',(307,0,125,56),'自动手动','自动档','手动档',18,orange,mint)
    u.switch('EstopInput',(440,0,182,56),'急停按钮','急停按下','急停释放',17,red,mint)
    u.nav('ToHome',(634,0,166,56),'返回首页','进入系统',18,slate)
    u.text('PowerTitle',(8,65,120,56),'三轴使能',21,ink,bg)
    u.switch('EnableRequest',(128,65,161,56),'使能按钮','关 OFF','开 ON',18,white,mint,True)
    u.switch('RearmHint',(300,65,159,56),'Reopen','仅手动档','请关后再开',17,pale,orange)
    u.switch('HeldHint',(466,65,150,56),'HeldTooLong','松开减速停','失联请松键',17,pale,orange)
    u.button('AlarmAck',(632,65,160,56),'故障复位','面板复位',19,slate)
    for n,x,w,txt in [('Axis',8,42,'轴'),('Active',53,84,'使能'),('Direction',142,158,'手动点动'),('Coord',305,115,'位置 mm'),('Velocity',425,89,'速 mm/s'),('Home',525,85,'参考点'),('Error',619,79,'轴故障'),('MC',702,90,'MC / TO')]:
        u.text('Head'+n,(x,132,w,31),txt,16,white,navy)
    for i,a in enumerate(argsAxis):
        x=a.lower();y=168+i*74
        u.text(a+'Axis',(8,y,42,67),a,27,white,navy)
        u.switch(a+'State',(53,y,84,67),a+'Enabled','未使能','已使能',17,pale,mint)
        u.button(x+'Backward',(142,y,77,67),a+' -',x+'Backward',23,blue)
        u.button(x+'Forward',(223,y,77,67),a+' +',x+'Forward',23,teal)
        u.field(x+'Actual',(305,y,115,67),x+'Position','pos')
        u.field(x+'Speed',(425,y,89,43),'v'+x,'vel')
        u.switch(a+'Valid',(425,y+44,89,23),a+'SpeedOK','速度越界','范围内',14,red,pale)
        u.button(x+'SetHome',(525,y,85,43),a+' 置零',x+'SetHome',17,cream,'783500')
        u.switch(a+'Done',(525,y+44,85,23),a+'ZeroDone','--','已置零',14,pale,mint)
        u.switch(a+'Fault',(619,y,79,67),a+'Error','无故障','故障',17,pale,red)
        u.field(a+'LastID',(702,y,90,33),a+'Code','mc')
        u.field(a+'TOID',(702,y+34,90,33),a+'Alarm','to')
    u.switch('OneKey',(8,394,150,34),'Conflict','单轴操作','多键冲突',15,pale,orange)
    u.text('SpeedRange',(163,394,629,34),'速度  X/Z 0.1-20   Y 0.1-10 mm/s     右列上 MC 号，下 TO 号',16,ink,white)
    u.text('Caution',(0,436,800,44),'移动 X/Z 前确认货叉收回、路径无干涉。置零会更改基准，不会移动轴。',17,cream,navy)
    u.done(out/'manual.xml')
    v=Screen(h,white)
    v.text('Site',(0,0,536,65),'智能制造实验室    /    仓储单元',19,white,navy,'Left',24)
    v.text('Edition',(536,0,264,65),'STAGE 37     MANUAL',17,mint,navy)
    v.text('HomeTitle',(24,87,442,48),'三轴手动控制',32,navy,white,'Left')
    v.text('Sub',(24,135,442,33),'X  水平行走      Y  货叉伸缩      Z  垂直升降',16,slate,white,'Left')
    v.text('ModeLabel',(480,92,126,26),'实体旋钮',16,ink,white)
    v.switch('Mode',(478,123,130,45),'自动手动','自动','手动',17,orange,mint)
    v.text('EstopLabel',(622,92,154,26),'急停输入',16,ink,white)
    v.switch('Estop',(624,123,152,45),'急停按钮','按下','释放',17,red,mint)
    for i,(num,title,body) in enumerate([('01','先看货叉','移动 X/Z 前，确认货叉收回且路径无干涉。'),('02','按住点动','旋钮选手动，开启使能。按住单轴方向键，松开减速停。'),('03','谨慎置零','只在机械基准处设零。此操作写入绝对偏移，不会退叉。')]):
        y=193+54*i
        v.text('Index'+num,(24,y,56,48),num,20,white,navy)
        v.text('Step'+num,(80,y,129,48),title,19,navy,'DDEBEE')
        v.text('Hint'+num,(209,y,567,48),body,17,ink,'F1F6F7','Left',16)
    v.nav('ToManual',(24,372,752,67),'进入手动控制','手动控制',24,teal)
    v.text('Note',(0,449,800,30),'实体启停由驱动器处理。自动档无动作。切换画面不会关闭伺服使能。',15,slate,white)
    v.done(out/'home.xml')
def widgets(b):return b.findall('.//*[@CompositionName="ScreenItems"]')
def verify(out,tags):
    used=set()
    for name in ('home','manual'):
        b=obj(out/(name+'.xml'));boxes={}
        for c in widgets(b):
            nm=at(c,'ObjectName')
            assert nm not in boxes
            x,y,w,ht=[int(at(c,k)) for k in ['Left','Top','Width','Height']]
            assert 0<=x<=800-w and 0<=y<=480-ht and w>0 and ht>0
            for other,(l,t,r,bot) in boxes.items():assert max(x,l)>=min(x+w,r) or max(y,t)>=min(y+ht,bot),(nm,other)
            boxes[nm]=[x,y,x+w,y+ht]
            used.update(n.text for n in c.findall('.//Tag/Name'))
            for entry in c.findall('.//Hmi.Event.FunctionListEntry'):
                if at(entry,'Name') in ['SetBit','ResetBit']:used.add(entry.findtext('.//LinkList/Value/Name'))
        print(name,len(boxes),'controls')
    assert used==set(tags),(used-set(tags),set(tags)-used)
    print(len(tags),'links')
def build(n):
    out=E/n;out.mkdir();tags=tag_table(out);draw(out);verify(out,tags)
    save(out/'tag-plan.json',tags)
if __name__=='__main__':build(sys.argv[1])
