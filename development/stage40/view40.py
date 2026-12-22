"""Offline evidence navigator. All 448 measurements come from CSV; no network or scripts."""
from pack40 import *
from html import escape as esc
prefix='04_验收/02_全部32条/'
screens=prefix+'截图/'
sheet="""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Stage40 · 路线验收回看</title><style>
:root{--dark:#163345;--muted:#536c7b;--teal:#00695e;--line:#d5e2e6;--sea:#e5f4ee;--blue:#e8f0fb}
*{box-sizing:border-box}body{margin:0;background:#f2f6f7;color:var(--dark);font:15px/1.5 "Segoe UI","Microsoft YaHei",sans-serif;border-top:5px solid #00756c}
a{color:#00645d;text-underline-offset:4px}h1,h2,p,figure{margin:0}h1{font-size:clamp(24px,3vw,34px);letter-spacing:1px}h2{font-size:21px}small,p{color:var(--muted)}
header,main,footer{width:min(1260px,94%);margin:auto}header{padding:26px 0 20px;display:flex;align-items:end;gap:30px;justify-content:space-between;flex-wrap:wrap}
header p{margin-top:6px}.eyebrow{font-size:13px;color:var(--teal);font-weight:700;letter-spacing:2px;margin-bottom:7px}.links{display:flex;gap:18px;flex-wrap:wrap}
main{display:grid;grid-template-columns:275px minmax(0,1fr);gap:22px;align-items:start}aside,.route{border:1px solid var(--line);background:white;border-radius:14px;overflow:hidden}
aside{padding:20px}aside p{font-size:13px;margin-top:6px}.slots,.direction{display:grid;grid-template-columns:repeat(4,1fr);gap:6px;margin:15px 0}
label{cursor:pointer;display:grid;align-content:center;justify-content:center;min-height:46px;background:#f1f6f8;border:1px solid #d6e1e6;border-radius:6px;font-weight:650;font-variant-numeric:tabular-nums}
.direction{grid-template-columns:1fr 1fr;padding-top:15px;border-top:1px solid var(--line);margin-bottom:8px}
label:hover{background:var(--sea);border-color:var(--teal)}input{position:absolute;width:1px;height:1px;clip-path:inset(50%);margin:0}
.initial{font-weight:600;color:var(--teal)}aside h3{font-size:15px;margin:20px 0 6px}
.route{display:none}.headline{display:flex;align-items:center;justify-content:space-between;background:var(--dark);color:white;padding:17px 21px;gap:8px;flex-wrap:wrap}
.headline p{color:#cee3ed;font-size:14px;margin-top:2px}.badge{background:#c9f5e4;color:#125249;padding:5px 12px;border-radius:20px;font-weight:700}
.stats{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;padding:14px 20px;border-bottom:1px solid var(--line)}
.stats span{display:block;font-size:13px;color:var(--muted)}.stats b{display:block;font-size:20px;line-height:1.55;font-variant-numeric:tabular-nums}
.view{overflow:auto}table{border-collapse:collapse;width:100%;white-space:nowrap;font-size:13px}
th,td{padding:6px 12px;text-align:left;border-bottom:1px solid #e2ebef}th{background:#f1f6f8;font-weight:600}tr:last-child td{border-bottom:0}
td.num{font:13px/1.5 Consolas,monospace;word-spacing:.15em;text-align:right}th.n{text-align:right}td.step{font-weight:650}
tr.grip{background:var(--sea);color:#005d53}tr.drop{background:var(--blue);color:#19497f}.info{padding:13px 20px;font-size:13px;border-top:1px solid var(--line);line-height:1.75}
.photos{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin:0 18px 13px}img{width:100%;border-radius:6px;display:block}figcaption{margin-top:4px;font-size:13px}
.blurb{padding:14px 0 5px;font-size:13px;border-top:1px solid var(--line);margin-top:16px;line-height:1.8}footer{padding:20px 0 28px;font-size:14px;color:var(--muted)}
@media(max-width:1120px){main{grid-template-columns:225px minmax(0,1fr);gap:12px}td,th{padding:6px 8px}aside{padding:13px}.stats b{font-size:17px}}
@media(max-width:900px){main{display:block}aside{margin-bottom:14px}.direction{padding-top:0;border:0}.slots,.direction{margin:10px 0}label{min-height:36px}aside .blurb,aside h3{display:none}.stats{grid-template-columns:1fr 1fr;gap:6px}.photos{grid-template-columns:1fr}header{gap:8px}}
@media print{body{background:white;border:0}aside,.links{display:none}main{display:block}header{padding-top:4px}th,td{font-size:11px!important;padding:4px!important}*{print-color-adjust:exact}}
"""
heading="""</style></head><body><header><div><div class="eyebrow">STAGE 40　/　PS16 本机回环</div>
<h1>16 个库位的抓放记录</h1><p>32 条路线通过 · 448 组位置记录 · 本页只查看已保存数据，不连接设备。</p></div>
<nav class="links"><a href="00_操作指南.pdf">操作指南</a><a href="@routes.csv">32 条路线</a><a href="@positions.csv">逐步实测</a><a href="@events.csv">抓放事件</a></nav></header>"""
tips=['工单开始','X 到取料列','Z 到低位','Y 伸叉','Z 托举','带盘缩叉','X 换列','Z 到高位','Y 再伸叉','Z 下降','空叉缩回','X 返回','Z 返回','完成']
def xyz(value):
    return '　'.join(f'{abs(x) if abs(x)<.0005 else x:.3f}' for x in map(float,value.split(',')))
def route(r,ps):
    no,slot,kind,tray,pick,drop=r[:6];io='in' if kind=='入库' else 'out'
    start,end=('FF05',slot) if io=='in' else (slot,'FF01')
    assert r[-1]=='通过' and len(ps)==14 and all(p[:3]==r[:3] for p in ps)
    text=f'<article class="route {slot}-{io}"><div class="headline"><div><h2>{slot} {kind}　 {start} → {end}</h2><p>第 {no} 单　原生对象 {tray}　随行采样 {r[12]} 次</p></div><span class="badge">已通过</span></div><div class="stats">'
    figures=[('抓取 / 释放步',f'{int(pick):02d} / {int(drop):02d}'),('货叉 Y 实测',f'{float(r[9]):.2f} mm'),('取料 Z 抬升',f'{float(r[10]):.2f} mm'),('放料 Z 下降',f'{float(r[11]):.2f} mm')]
    text+=''.join(f'<div><span>{k}</span><b>{v}</b></div>' for k,v in figures)+'</div>'
    text+='<div class="view"><table><thead><tr><th>步骤</th><th class="n">模拟实位 X / Y / Z</th><th class="n">PS 关节 j1 / j3 / j2</th><th class="n">UA 回写 X / Y / Z</th><th>物料</th></tr></thead><tbody>'
    for j,p in enumerate(ps):
        assert int(p[3])==j
        tag='grip' if str(j)==pick else 'drop' if str(j)==drop else ''
        act={'grip':'抓取','drop':'释放'}.get(tag,{'PLACED':'已放盘','CARRY':'带盘','STAGE':'补盘','FREE':'空叉'}.get(p[10],p[10]))
        nums=''.join(f'<td class="num">{xyz(p[x])}</td>' for x in (4,6,7))
        text+=f'<tr class="{tag}"><td class="step">{j:02}　{tips[j]}</td>{nums}<td>{esc(act)}</td></tr>'
    text+=f'</tbody></table></div><p class="info">单位为 mm。表内用每步到位样本，保留三位小数。着色行按实际抓放事件定位。<br>托盘底心世界坐标从 ({r[6]}) 到 ({r[7]})，最大落点偏差 {float(r[8]):.5f} mm。</p>'
    if slot in ['S02','S15']:
        text+='<div class="photos">'
        for key,label in [('fork','缩叉带盘'),('travel','随叉转运'),('placed','低位放盘')]:
            img=screens+slot+'_'+io+'_'+key+'.png'
            text+=f'<figure><a href="{img}"><img loading="lazy" src="{img}" alt="{slot} {kind} · {label}" width="1600" style="height:auto;aspect-ratio:16/9"></a><figcaption>{slot}　{label}</figcaption></figure>'
        text+='</div>'
    return text+'</article>'
def compose(src,out):
    def rows(key):
        with (src/(key+'.csv')).open(encoding='utf-8-sig',newline='') as f:return list(csv.reader(f))[1:]
    rs=rows('routes');pts=rows('positions')
    assert len(rs)==32 and len(pts)==448 and len(set((r[1],r[2]) for r in rs))==32
    tags=[f'S{i:02}' for i in range(1,17)]
    css=[];radio=[]
    for key in tags+['in','out']:
        name='slot' if key in tags else 'direction'
        checked=' checked' if key in ('S02','out') else ''
        radio.append(f'<input type="radio" id="{key}" name="{name}"{checked}>')
        css.append(f'#{key}:checked~main label[for="{key}"]'+'{background:#00695e;border-color:#00695e;color:white}'+f'#{key}:focus-visible~main label[for="{key}"]'+'{outline:3px solid #efac36;outline-offset:1px}')
        if key in tags:
            for io in ('in','out'):css.append(f'#{key}:checked~#{io}:checked~main .{key}-{io}'+'{display:block}')
    text=sheet+'\n'.join(css)+heading.replace('@',prefix)+''.join(radio)
    text+='<main><aside><h2>选择库位</h2><p>从最上层左侧起，逐行编号。</p><div class="slots">'
    text+=''.join(f'<label for="{t}">{t}</label>' for t in tags)
    text+='''</div><p class="initial">初始有盘　S02 · S06 · S15</p><div class="direction"><label for="out">出库</label><label for="in">入库</label></div>
    <h3>如何读表</h3><p>模拟实位来自本机服务器。X、Z 经过模型基准转换，Y 保持 1:1。反馈来自 PS 关节传感器。</p>
    <p class="blurb">绿色行表示抓取，蓝色行表示释放。选 S02 或 S15 可打开原生截图。<br>点击只切换记录，不向 PLC 或 PS 发送指令。</p></aside><section>'''
    text+=''.join(route(r,[p for p in pts if p[0]==r[0]]) for r in rs)
    text+='</section></main><footer>本页为加速回环验收记录。模拟轴位置由服务器生成，物料采用虚拟交接。真实 PLC 通信与实体取放能力未验证。</footer></body></html>'
    write(out,text)
    page=et.HTML(text)
    assert len(page.xpath('//article'))==32 and len(page.xpath('//article//tbody/tr'))==448
    assert len(page.xpath('//tr[@class="grip"]'))==len(page.xpath('//tr[@class="drop"]'))==32
    assert len(page.xpath('//img'))==12 and len(page.xpath('//input[@checked]'))==2 and len(css)==50
    assert not page.xpath('//script') and not any('://' in a for a in page.xpath('//@href')+page.xpath('//@src'))
    print('offline review',out,out.stat().st_size)
if __name__=='__main__':compose(E/sys.argv[1],fresh(sys.argv[2])/'验收回看.html')

