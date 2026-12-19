const {chromium}=require('playwright');
(async()=>{
const browser=await chromium.launch({channel:"chrome"});
try{
for(const style of ["press","night","poster"]){
const p=await browser.newPage({viewport:{width:1280,height:880},deviceScaleFactor:.68});
await p.goto("http://127.0.0.1:5074/?style="+style,{waitUntil:"networkidle"});
await p.locator(".study").waitFor({timeout:3000});
for(const width of [1280,390,320]){
 await p.setViewportSize({width,height:880});
 if(await p.evaluate(()=>document.documentElement.scrollWidth>innerWidth))throw Error(style+width);
 if(width!==320)await p.screenshot({path:"data/raw/"+style+width+".png",fullPage:true});
}
await p.locator(".examples button").first().click();
await p.locator("#check .primary").click();
await p.locator("#results button").waitFor({timeout:42000});
await p.locator("#results button").click();
await p.locator("#learn input").first().waitFor({timeout:5000});
console.log(style,"ok");
await p.close();
}
}finally{await browser.close()}
})()
