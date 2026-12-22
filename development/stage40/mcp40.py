"""Read only live TIA V16 engineering metadata through the stable local server."""
from core40 import *
sys.path.insert(0,str(W/'skills/tia-portal-v16/scripts'))
from stable_session import Rpc,COMMAND,ProjectSession
def collect(n,pid):
    assert int(pid)==8768
    out=fresh(n);plc='devices/PLC_1/PLC_1'
    with Rpc(COMMAND,out/'stdio') as m:
        s=ProjectSession(m,D/'Stage40_Twin.ap16',int(pid))
        try:
            inv=s.snapshot(plc)
            inv['tree']=m.call('GetProjectTree')
            inv['watchTables']=m.call('GetPlcWatchTables',softwarePath=plc)
            inv['details']={i['name']:m.call('GetBlockInfo',softwarePath=plc,blockPath=i['name']) for i in inv['blocks']['items']}
            inv['tagDeclarations']={};inv['unsupportedLookups']={}
            for tab in inv['tags']['items']:
                try:
                    tags=m.call('ReadPlcTags',plc='PLC_1',table=tab)
                except RuntimeError as ex:
                    msg=str(ex)
                    if 'Object not found at exact path' not in msg:raise
                    inv['unsupportedLookups'][tab]=msg
                else:inv['tagDeclarations'][tab]=tags
            inv['borrowed']=s.borrowed
            inv['nativeReadback']='Each of the 83 tags has a separate Openness name, address and type query in the Stage40 readback plan.'
            dump(out/'inventory.json',inv)
            print('MCP',pid,'borrowed',s.borrowed,'block details',len(inv['details']),'tables',inv['tags']['items'],'declarations by PLC_1 alias',list(inv['tagDeclarations']),'unsupported',list(inv['unsupportedLookups']))
            assert set(inv['details'])=={p.stem for p in (E/'18-inspect/plc').glob('*.xml') if not p.name.startswith('tags-')}|{'外围接口','传送带控制','虚实联调'}
            assert set(inv['tags']['items'])=={'默认变量表','手动指令','手动端子只读','传送带方向输出','PS变量表'}
        finally:s.finish()
if __name__=='__main__':collect(*sys.argv[1:])

