from apply37 import *
def build(d,scope='one',group='app'):
    prev=E/'54-formal-reopen'
    temp=E/(d+'-source');temp.mkdir()
    assert group in ('app','sys') and scope in ('one','all')
    ls=ctx[:]
    for f in sorted((prev/'idb').glob('idb*.xml')):
        b=obj(f);n=at(b,'Name')
        if scope=='one' and n!='X_Power':continue
        target=temp/(n+'.xml')
        assert n in ids and at(b,'OfSystemLibVersion')=='4.0' and at(b,'DBAccessibleFromOPCUA')=='true'
        xml_at(b,'DBAccessibleFromOPCUA','false')
        wrxml(target,b)
        ls+=[imp(B if group=='app' else S,target),'get|'+S+'/Find('+n+')/GetAttribute(DBAccessibleFromOPCUA)']
    ls+=c3+inv()
    common(d,ls)
if __name__=='__main__':build(*sys.argv[1:])

