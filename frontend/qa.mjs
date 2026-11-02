import {chromium} from 'playwright'
import {spawn} from 'node:child_process'
import {mkdirSync} from 'node:fs'
import assert from 'node:assert/strict'
const root=new URL('../',import.meta.url)
const output=new URL('artifacts/screens/',root).pathname
mkdirSync(output,{recursive:true})
let app
let owned=false
try{await fetch('http://127.0.0.1:8765/')}catch{app=spawn('scripts/mac-python',['-m','uvicorn','airie.server:app','--host','127.0.0.1','--port','8765','--no-access-log'],{cwd:root,stdio:'inherit'});owned=true}
let browser
try{
 if(owned)await new Promise(r=>setTimeout(r,1000))
 browser=await chromium.launch({channel:'chrome',headless:true})
 const p=await browser.newPage({viewport:{width:1536,height:1024}})
 const errors=[]
 p.on('pageerror',e=>errors.push(e.message))
 p.on('console',m=>{if(['error','warning'].includes(m.type()))errors.push(m.text())})
 p.on('response',r=>{if(!r.ok()) errors.push(r.url())})
 await p.goto('http://127.0.0.1:8765/')
 await p.getByText('Transfer network',{exact:true}).waitFor({timeout:12000})
 assert.match(await p.title(),/AIRIE/)
 const selected=p.locator('.rows button').nth(1)
 await selected.click()
 await p.getByLabel('Objective').selectOption('amount')
 await p.getByRole('button',{name:'Run investigation'}).click()
 await p.getByText(/Supported facts|Evidence insufficient/).waitFor({timeout:120000})
 await p.getByRole('button',{name:'Mark reviewed'}).click()
 await p.getByText('Reviewed',{exact:true}).waitFor()
 assert.equal(errors.length,0,errors.join('\n'))
 await p.screenshot({animations:'disabled',path:output+'report-desktop-dark.png'})
 for(const [name,width,height] of [['desktop',1536,1024],['tablet',820,1180],['phone',390,844]]){
  await p.setViewportSize({width,height})
  for(const theme of ['dark','light']){
   await p.screenshot({animations:'disabled',path:output+name+'-'+theme+'.png',fullPage:name!=='desktop'})
   if(width===390)assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false)
   await p.getByLabel('Toggle theme').click()
  }
 }
 await p.getByRole('button',{name:'Evidence',exact:true}).click()
 await p.getByLabel('Search policies').fill('currency')
 await p.getByRole('button',{name:'Search',exact:true}).click()
 await p.getByText(/Never total different currencies/).waitFor()
 await p.getByRole('button',{name:'Research',exact:true}).click()
 await p.getByText('Predictive models').waitFor()
 await p.getByRole('button',{name:'Reports',exact:true}).click()
 await p.getByText('Report centre').waitFor()
 await p.getByText(/TX-3123434/).first().waitFor()
 await p.getByText('Reviewed',{exact:true}).first().waitFor()
 await p.getByRole('button',{name:'System',exact:true}).click()
 await p.getByText('Temporal split').waitFor()
 console.log('Navigation, live investigation, report review, evidence search and six screenshots passed')
}finally{await browser?.close();if(owned)app.kill('SIGTERM')}
