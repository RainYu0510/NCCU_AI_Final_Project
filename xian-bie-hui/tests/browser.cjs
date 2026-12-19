const {chromium}=require("playwright");
const assert=require("node:assert/strict");
(async()=>{
 const browser=await chromium.launch({channel:"chrome",headless:true});
 try{
 for(const width of [1280,390,320]){
 const p=await browser.newPage({viewport:{width,height:width===1280?880:844}});
 const errors=[];
 p.on('pageerror',e=>errors.push(e.message));
 const click=s=>p.locator(s).first().click({timeout:4500});
 const fits=async()=>assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
 await p.goto("http://127.0.0.1:5074/");
 await p.screenshot({path:"data/raw/home"+width+".png",fullPage:true});
 await fits();
 await p.locator(".examples button").first().focus();
 await p.keyboard.press("Enter");
 assert.match(await p.locator("#message").inputValue(),/房東/);
 if(width===1280){
   await p.route("**/api/verify",route=>route.abort(),{times:1});
   await click("#check .primary");
   await p.getByText("連線失敗",{exact:false}).waitFor({timeout:5000});
   assert.ok(await p.locator("#check .primary").isEnabled());
 }
 await click("#check .primary");
 await p.locator("#results h2").waitFor({timeout:43000});
 await fits();
 assert.match(await p.locator("#results").innerText(),/仍有需要查證的線索/);
 await p.screenshot({path:"data/raw/result"+width+".png",fullPage:true});
 await click("#results button");
 await p.locator("#learn input").first().waitFor({timeout:4500});
 await fits();
 await p.screenshot({path:"data/raw/training"+width+".png",fullPage:true});
 await click("#learn input[value=a2]");await click("#learn input[value=s1]");await click("#learn .primary");
 await p.locator("#reason").fill("我會確認出租權");
 await click("#learn form button");
 await p.locator("#learn [aria-live] .note").waitFor({timeout:5000});
 await fits();
 await p.screenshot({path:"data/raw/coach"+width+".png",fullPage:true});
 await click("nav a[href='#progress']");
 await p.locator("#progress .stat").first().waitFor({timeout:5000});
 await fits();
 assert.match(await p.locator("#progress h2").innerText(),/1 回合/);
 await p.screenshot({path:"data/raw/progress"+width+".png",fullPage:true});
 assert.deepEqual(errors,[]);
 console.log(width,"ok");await p.close();
 }
 } finally {await browser.close()}
})().catch(e=>{console.error(e.message);process.exitCode=1})


