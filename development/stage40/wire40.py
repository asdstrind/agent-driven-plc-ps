"""Read-only client. No write simulation. This is not Process Simulate."""
from core40 import *
sys.path.insert(0,str(E/'ps40/lab'))
from server import ua,TYPES,FEEDBACK,APPLICATION_URI,SIMATIC_NAMESPACE
from asyncua import Client
from protocol import *
import asyncio,logging
async def check(out):
    srv=await asyncio.create_subprocess_exec(sys.executable,'-B',str(E/'ps40/lab/demo.py'),'--mode','serve','--out',str(out),stdout=asyncio.subprocess.PIPE,stderr=asyncio.subprocess.STDOUT)
    try:
        for i in range(110):
            if (out/'ua.jsonl').exists() and 'listening' in read(out/'ua.jsonl'):break
            if srv.returncode is not None:raise RuntimeError('listener failed')
            await asyncio.sleep(.2)
        async with Client("opc.tcp://127.0.0.1:4842",timeout=6) as c:
            assert (await c.get_namespace_array())[3]==SIMATIC_NAMESPACE
            assert (await c.get_node(ua.ObjectIds.Server_ServerArray).read_value())[0]==APPLICATION_URI
            rows=[]
            for p in NODES:
                n=c.get_node(p['nodeId'])
                assert p['nodeId']==n.nodeid.to_string()
                assert await n.read_data_type_as_variant_type()==TYPES[p['name']]
                acl=await n.get_access_level()
                ucl=await n.get_user_access_level()
                assert (ua.AccessLevel.CurrentWrite in acl)==(ua.AccessLevel.CurrentWrite in ucl)==p['writable']
                v=await n.read_data_value()
                assert v.StatusCode.is_good()
                rows.append([p['name'],p['type'],p['nodeId'],int(p['writable']),v.StatusCode.name])
            f=c.get_node('ns=3;s="FrameId"')
            v=await f.read_value();await asyncio.sleep(.4);k=await f.read_value()
            assert k>v>0
            csvout(out/'client.csv',[['变量名','数据类型','NodeId','客户可写','读取结果'],*rows])
            print(len(rows),len(FEEDBACK),'feedback rights only','frames',v,k)
            dump(out/'result.json',dict(read=len(rows),feedbackRights=len(FEEDBACK),frames=[v,k],PS16=False,writes=0))
    finally:
        (out/'finish').touch()
        data=await asyncio.wait_for(srv.communicate(),timeout=20);(out/'console.log').write_bytes(data[0])
        print('server',srv.returncode)
        if srv.returncode:print(data[0][-800:])
if __name__=='__main__':
    logging.basicConfig(level=logging.ERROR)
    asyncio.run(check(fresh(sys.argv[1])))

