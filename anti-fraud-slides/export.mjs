import {build} from 'vite'
import fs from 'node:fs'
import {createRequire} from 'node:module'
const {chromium}=createRequire(import.meta.url)('playwright')
const output='output/pdf/'
fs.mkdirSync(output,{recursive:true})
const bundle=await build({configFile:false,define:{"process.env.NODE_ENV":JSON.stringify("production")},logLevel:'error',build:{write:false,lib:{entry:'print-entry.jsx',formats:['iife'],name:'FirstCheck'}}})
const html=`<!doctype html><html lang="zh-Hant"><meta charset="utf-8"><title>先別匯！大學生防詐學長</title><style>
@page{size:1920px 1080px;margin:0}
body{margin:0;background:#222;print-color-adjust:exact;-webkit-print-color-adjust:exact}article{width:1920px;height:1080px;break-after:page}article:last-child{break-after:auto}
@media screen{body{display:grid;place-content:center;min-height:100vh}main{zoom:var(--zoom)}article:not(.active){display:none}aside{font:40px/1.55 "Microsoft JhengHei";color:white;width:1880px;margin:0 20px}}
@media print{aside{display:none}}
</style><main><div id="slides"></div><aside></aside></main><script>${bundle[0].output[0].code.replaceAll('</script','<\\/script')}</script></html>`
fs.writeFileSync(output+'rehearsal.html',html)
const b=await chromium.launch({channel:'chrome',headless:true})
try{
 const p=await b.newPage()
 await p.emulateMedia({media:'print'})
 p.on('pageerror',e=>console.log(e.message));await p.setContent(html)
 await p.waitForSelector('article:nth-child(12)',{timeout:3500})
 await p.evaluate(async()=>{await document.fonts.ready;await Promise.all([...document.images].map(i=>i.decode()))})
 console.log(await p.evaluate(()=>Array.from(document.querySelectorAll('section')).map(s=>[s.scrollWidth,s.scrollHeight,s.querySelector('h2')?.offsetHeight])))
 await p.pdf({path:output+'first-check.pdf',preferCSSPageSize:true,printBackground:true})
 await p.emulateMedia({media:'screen'})
 await p.keyboard.press('n')
 for(let i=0;i<12;i++){console.log(await p.locator('aside').innerText().then(t=>[t.slice(0,10),t.length]));await p.keyboard.press('ArrowRight')}
}finally{await b.close()}
