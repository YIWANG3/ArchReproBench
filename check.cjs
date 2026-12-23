const assert=require('node:assert/strict'), path=require('node:path'), fs=require('node:fs')
const {pathToFileURL,fileURLToPath}=require('node:url')
const {chromium}=require('playwright-core')
const gallery=pathToFileURL(path.resolve(__dirname,'index.html')).href
const catalog=JSON.parse(fs.readFileSync(path.resolve(__dirname,'catalog.json'),'utf8'))
const subset=process.env.ARCHREPRO_SUITE==='public22-v1'||(!process.env.ARCHREPRO_SUITE&&!catalog.every(r=>r.photos.every(p=>fs.existsSync(path.join(__dirname,'inputs',r.id,p.file)))))
const active=catalog.filter(r=>!subset||r.photos.every(p=>p.bundled))
fs.mkdirSync(path.join(__dirname,'work'),{recursive:true})
const errors=[]
const urlToPath=url=>fileURLToPath(new URL(url))
async function verifyLinks(pg){
  let urls=await pg.locator('a[href]').evaluateAll(els=>els.map(e=>e.href))
  for(const s of urls){
    if(s.startsWith('file://')) assert(fs.existsSync(urlToPath(s)),s)
    else assert(s.startsWith("https://"),s)
  }
}
async function main(){
 const browser=await chromium.launch({executablePath:process.env.CHROME_PATH||'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless:true,args:['--disable-gpu','--force-color-profile=srgb','--disable-background-networking']})
 try{
   const pg=await browser.newPage({offline:true,viewport:{width:1430,height:930}})
   pg.on('pageerror',ex=>errors.push(String(ex)))
   pg.on('requestfailed',r=>errors.push(r.url()))
   await pg.goto(gallery)
   pg.setDefaultTimeout(4500)
   assert.equal(await pg.locator('.tile').count(),active.length)
   await pg.evaluate(()=>Promise.all([...document.querySelectorAll('.tile img')].slice(0,8).map(i=>i.decode())))
   await pg.screenshot({path:path.join(__dirname,'work/home.jpg'),quality:88})
   await verifyLinks(pg)
   await pg.locator('.tile').first().click()
   for(let r of active){
     const id=r.id
     await pg.waitForFunction(n=>document.getElementById('name').textContent===n,r.name)
     const options=pg.locator('#options button')
     assert.equal(await options.count(),4)
     for(let j=0;j<4;j++){
       if(j)await options.nth(j).click()
       const img=pg.locator('#focus')
       const src=j===3?'previews/'+id+'.jpg':'inputs/'+id+'/'+r.photos[j].file
       assert.equal(await img.getAttribute('src'),src)
       assert.equal(await pg.locator('#open').getAttribute('href'),src)
       const dims=await img.evaluate(async i=>{await i.decode();return [i.naturalWidth,i.naturalHeight]})
       assert.deepEqual(dims,j===3?[480,320]:r.photos[j].px)
       if(j!==3)assert((await pg.locator('#description').textContent()).includes(r.views[j]))
       if(j!==3)assert.equal(await pg.locator('#source').getAttribute('href'),r.photos[j].page)
       if(id==='34'&&!j)await pg.screenshot({path:path.join(__dirname,'work/case.jpg'),quality:89})
     }
     for(let track of ['white','scratch'])assert.equal(await pg.locator('#'+track).getAttribute('href'),'packs/'+id+'-'+track+'.zip')
     assert.equal(await pg.locator('#prompt').getAttribute('href'),'judges/'+id+'.md')
     await verifyLinks(pg)
     await pg.locator('#next').click()
   }
   await pg.waitForFunction(id=>location.hash==='#'+id,active[0].id)
   await pg.keyboard.press('Escape')
   await pg.locator('#search').fill('Kimbell')
   assert.equal(await pg.locator('.tile').count(),1)
   await pg.locator('#search').fill('')
   await pg.locator('[data-frame="室内"]').click()
   assert.equal(await pg.locator('.tile').count(),active.filter(r=>r.frame==='室内').length)
   await pg.locator('[data-section="demo"]').click()
   await pg.locator('#demo').waitFor()
   await pg.evaluate(()=>Promise.all([...document.querySelectorAll('#demo img')].map(i=>{i.loading='eager';return i.decode()})))
   await pg.locator('[data-section="rules"]').click()
   await pg.locator('#rules').waitFor()
   assert.equal(await pg.locator('#results tr').count(),3)
   await pg.setViewportSize({width:390,height:844})
   await pg.goto(gallery+'#04')
   await pg.locator('#detail').waitFor()
   assert.equal(await pg.locator('#focus').getAttribute('src'),'inputs/04/target.jpg')
   assert(await pg.evaluate(()=>document.body.scrollWidth<=390&&document.getElementById('detail').scrollWidth<=390))
   await pg.screenshot({path:path.join(__dirname,'work/mobile.jpg'),quality:85})
   assert.deepEqual(errors,[])
   console.log("PASS offline. "+active.length+" cases x 4 images, full size links, controls, packages, local links, demo, search, filters, mobile deep link.")
 }finally{await browser.close()}
}
main().catch(e=>{console.error(e,errors.slice(0,5));process.exitCode=1})
