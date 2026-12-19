const {chromium}=require("playwright");
const {pathToFileURL}=require("node:url");
const assert=require("node:assert/strict");
(async()=>{
 const browser=await chromium.launch({channel:"chrome"});
 try {
 const page=await browser.newPage({viewport:{width:390,height:840}});
 await page.goto(pathToFileURL("experiments/study.html").href);
 assert(await page.locator("button").isDisabled());
 await page.locator("input").check();
 await page.locator("button").click();
 for(let j=0;j<2;j++){
   for(let i=0;i<10;i++)await page.locator("button").first().click();
   if(!j)await page.locator("button").click();
 }
 assert.match(await page.locator("main").innerText(),/前測 5 \/ 10　後測 5 \/ 10/);
 console.log("Synthetic browser scoring check passed; no participant data written.");
 }finally{await browser.close()}
})()
