'use strict'
const fs=require('node:fs'),path=require('node:path'), assert=require('node:assert/strict')
const {pathToFileURL}=require('node:url'),{chromium}=require('playwright')
const [src,dest]=process.argv.slice(2)
assert(/^[0-9]+[a-zA-Z0-9_-]+$/.test(src)&&/^[0-9]+[a-zA-Z0-9_-]+$/.test(dest))
const base=path.join(__dirname,src),out=path.join(__dirname,dest)
fs.mkdirSync(out)
const data=JSON.parse(fs.readFileSync(path.join(base,'source.json'),'utf8'))
const url=pathToFileURL(path.join(base,'联仿逐步对照.html')).href
async function test(){
 const browser=await chromium.launch({channel:'msedge',headless:true,args:['--disable-background-networking','--disable-sync','--disable-component-update','--no-first-run']})
 const pages=[],errors=[],remote=[]
 try{
 const context=await browser.newContext({offline:true,locale:'zh-CN',serviceWorkers:'block'})
 await context.route('**/*',route=>{if(route.request().url().startsWith('file:///'))return route.continue();remote.push(route.request().url());return route.abort()})
 for(const [w,h] of [[1376,900],[1000,760],[768,1024],[390,844],[320,680]]){
  const page=await context.newPage()
  page.setDefaultTimeout(3000)
  page.on('pageerror',err=>errors.push(String(err)))
  await page.setViewportSize({width:w,height:h})
  await page.goto(url)
  assert(await page.locator('#prev').isDisabled())
  let checks=0, mismatches=0
  for(let i=0;i<data.length;i++){
    const r=data[i]
    if(w>979)await page.locator('#list button').nth(i).click()
    else await page.locator('#choose').selectOption(String(i))
    assert.equal(await page.locator('#seq').textContent(),r.id+' / 19')
    const expected=await page.locator('.bit b').allTextContents()
    assert.equal([0,1,4,5,2,3,6,7].map(k=>expected[k]).join(''),r.bits)
    assert.equal((await page.locator('#pattern').textContent()).replace(' ',''),r.bits)
    assert.equal(await page.locator('#actual').inputValue(),'')
    await page.locator('#actual').fill(r.bits)
    assert.equal(await page.locator('#result').getAttribute('class'),'good')
    if(w===1376){
     for(let j=0;j<8;j++){
       const bits=r.bits.substring(0,j)+(r.bits[j]==='0'?'1':'0')+r.bits.substring(j+1)
       await page.locator('#actual').fill(bits)
       const sym=['Q2.0','Q2.1','Q2.4','Q2.5','Stop1Up','STOP1Open','Stop5Up','STOP5Open'][j]
       assert((await page.locator('#result').textContent()).includes(sym))
       mismatches++
     }
     await page.locator('#actual').fill(r.bits.slice(0,4)+' '+r.bits.slice(4))
     assert.equal(await page.locator('#result').getAttribute('class'),'good')
    }
    const trouble=await page.evaluate(()=>[document.documentElement.scrollWidth-window.innerWidth,Array.from(document.querySelectorAll('.bit,.pairs,.side,main,footer,#act,.title,.check,.wrap,nav button')).filter(n=>n.clientWidth>0&&n.scrollWidth>n.clientWidth+1).map(n=>n.className||n.tagName)])
    assert.deepEqual(trouble,[0,[]],JSON.stringify({w,i,trouble}));checks++
    if(i===4&&[1376,390].includes(w)){
      await page.locator('#actual').fill('')
      await page.screenshot({path:path.join(out,'view-'+w+'.png'),fullPage:true})
    }
  }
  assert(await page.locator('#next').isDisabled())
  await page.locator('#prev').click()
  assert.equal((await page.locator('#actual').inputValue()).replace(' ',''),data[17].bits)
  await page.keyboard.press('ArrowLeft')
  assert.equal(await page.locator('#seq').textContent(),'17 / 19')
  await page.keyboard.press('ArrowRight')
  assert.equal(await page.locator('#seq').textContent(),'18 / 19')
  for(const v of ['1234','000','000000000','abcdefgh']){
    await page.locator('#actual').fill(v)
    assert.equal(await page.locator('#result').getAttribute('class'),'err')
  }
  await page.reload()
  assert.equal(await page.locator('#actual').inputValue(),'')
  pages.push({width:w,checks,mismatches,invalidInputs:4})
  await page.close()
 }
 assert.deepEqual(errors,[]);assert.deepEqual(remote,[])
 const result={pages,errors,remote,scope:'Static local guide only. No PLC or simulator. No field measurements.'}
 fs.writeFileSync(path.join(out,'qa.json'),JSON.stringify(result,null,2),{flag:'wx'})
 console.log(JSON.stringify(result))
 }finally{await browser.close()}
}
test().catch(e=>{fs.writeFileSync(path.join(out,'error.txt'),e.stack,{flag:'wx'});console.error(e);process.exitCode=1})

