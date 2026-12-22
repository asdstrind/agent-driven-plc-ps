from core40 import *
from sdk40 import sdk
from unit40 import cc
def build(n):
    out=fresh(n);base=E/'ps40/src'
    args=[str(cc),'/nologo','/codepage:65001','/target:library','/platform:x64','/optimize+','/out:'+str(out/'Warehouse40.dll')]
    args+=['/reference:'+str(sdk/(s+'.dll')) for s in ('Tecnomatix.Engineering','EngineeringInternalExtension')]
    args+=['/reference:System.Web.Extensions.dll','/reference:System.Drawing.dll','/reference:System.Windows.Forms.dll']
    args+=list(map(str,sorted(base.glob('*.cs'))))
    shutil.copytree(base,out/'src')
    dump(out/'command.json',args)
    r=subprocess.run(args,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    (out/'compiler.log').write_bytes(r.stdout)
    try:msg=r.stdout.decode('utf-8')
    except UnicodeError:msg=r.stdout.decode('gbk','replace')
    print('csc',r.returncode,msg[:2300])
    if r.returncode:sys.exit(r.returncode)
    print('SDK assembly',sig(out/'Warehouse40.dll'))
if __name__=='__main__':build(*sys.argv[1:])

