const {chromium}=require('playwright'), {pathToFileURL}=require('node:url');
(async()=>{
const b=await chromium.launch({channel:"chrome"});
try {
 const p=await b.newPage({viewport:{width:1050,height:950},deviceScaleFactor:1.4});
 await p.goto(pathToFileURL('experiments/phase65.html').href);
 const item=p.locator('details').filter({hasText:"G02　社團公告"});
 await item.locator('summary').click();
 await item.screenshot({path:"submission/assets/trace.png"});
 if(process.argv[2]==="trace")return;
 const fs=require('node:fs');
 const html=fs.readFileSync('submission/tools/layout.html','utf8').replace(/src="([\w-]+\.png)"/g,(_,name)=>'src="data:image/png;base64,'+fs.readFileSync('submission/assets/'+name).toString('base64')+'"');
 fs.writeFileSync('submission/index.html',html);
 await p.goto(pathToFileURL('submission/index.html').href);
 await p.emulateMedia({media:'print'});
 await p.evaluate(()=>document.fonts.ready);
 console.log(await p.locator('article').evaluateAll(a=>a.map(n=>[n.scrollHeight,n.clientHeight,Math.round(n.querySelector('footer').getBoundingClientRect().top-n.querySelector('footer').previousElementSibling.getBoundingClientRect().bottom)])));
 await p.pdf({path:'submission/project.pdf',printBackground:true,preferCSSPageSize:true});
}finally{await b.close()}
})();

