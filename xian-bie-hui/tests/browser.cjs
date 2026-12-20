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
 await p.goto(process.env.PREVIEW_URL || "http://127.0.0.1:5074/");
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
 assert.match(await p.locator("#results").innerText(),/綜合判斷：高風險[\s\S]*AI 未參與[\s\S]*判斷原因[\s\S]*本機規則[\s\S]*還沒看房[\s\S]*建議怎麼做/);
 await p.screenshot({path:"data/raw/result"+width+".png",fullPage:true});
 await click("#results button");
 await p.locator(".paths button").filter({hasText:"核對屋主"}).click({timeout:4500});
 await p.locator("#explanation").waitFor({timeout:4500});
 await fits();
 await p.screenshot({path:"data/raw/training"+width+".png",fullPage:true});
 for(const label of ["看房前催款","明顯高風險","暫停付款並查明出租權"])
   await p.getByLabel(label).check({timeout:3000});
 await p.locator("#explanation").fill("我會找屋主核對出租授權");
 await click("#learn .primary");
 await p.getByText("88 / 100 分").waitFor({timeout:4000});
 await p.locator("#learn").screenshot({path:"data/raw/score"+width+".png"});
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
 if(width===390){
   await click("nav a[href='#learn']");
   await p.getByText("選擇主題",{exact:true}).click();
   await p.locator("#learn").screenshot({path:"data/raw/menu390.png"});
   await p.getByLabel("Lv.4 專家").check();
   await p.getByText("打工練習",{exact:true}).click();
   await click(".paths button");
   await p.locator("#explanation").fill("我會先聯絡原公司核實合約範圍");
   assert.ok(!await p.locator(".answers").first().isVisible());
   await click(".prose button");
   await click("input[name=scope]");
   await click("input[name=action]"); await click("input[name=verdict]");
   await click("#learn button[type=submit]");
   await p.locator("#reason").waitFor({timeout:4000});
   await fits();
 }
 assert.deepEqual(errors,[]);
 console.log(width,"ok");await p.close();
 }
 } finally {await browser.close()}
})().catch(e=>{console.error(e.message);process.exitCode=1})
