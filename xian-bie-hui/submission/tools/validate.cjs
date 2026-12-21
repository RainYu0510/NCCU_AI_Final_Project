const {chromium}=require('playwright'),{pathToFileURL}=require('node:url'),assert=require('node:assert/strict');
(async()=>{const b=await chromium.launch({channel:'chrome'});try{
const p=await b.newPage({viewport:{width:390,height:850}});
await p.goto(pathToFileURL("submission/index.html").href);
console.log("mobile width",await p.evaluate(()=>document.documentElement.scrollWidth));
await p.fill('#yt','https://youtu.be/testonly123');
await p.fill('#site','https://example.org/site');
await p.fill('#proof','https://example.org/proof');
await p.fill('#mine','版面檢查'.repeat(30));
const dl=p.waitForEvent('download',{timeout:4000});
await p.locator('button').last().click();
const file=await (await dl).path();
const html=require('fs').readFileSync(file,'utf8');
assert(!html.includes('<aside>')&&html.includes('https://example.org/site'));
await p.setViewportSize({width:1100,height:850});
await p.emulateMedia({media:'print'});
console.log('footer gaps after filling',await p.locator('article').evaluateAll(a=>a.map(n=>Math.round(n.querySelector('footer').getBoundingClientRect().top-n.querySelector('footer').previousElementSibling.getBoundingClientRect().bottom))));
await p.pdf({path:'data/raw/link-test.pdf',printBackground:true,preferCSSPageSize:true});
}finally{await b.close()}})()
