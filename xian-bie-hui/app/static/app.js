"use strict";
const $ = s => document.querySelector(s);
const names = {rent:"租屋",job:"打工",tickets:"購票",support:"客服"};
const views = {
  verify:["可疑訊息，","先別匯！","貼上訊息或網址，學長陪你找出可疑線索。"],
  learn:["情境挑戰，","換你判斷！","四個校園主題，24 題虛構案例。先選查證來源，再決定下一步。"],
  progress:["看看你的","學習進度","依作答結果，找出值得再練習的主題。"]
};
const learn=$("#learn"), results=$("#results"), notice=$("#notice"), msg=$("#message");
let page, busy=false, desired=null, round=null;
function el(parent,tag,text,cls){
  const n=document.createElement(tag);
  if(text!=null)n.textContent=text;
  if(cls)n.className=cls;
  parent.append(n);
  return n;
}
function button(parent,title,fn,primary=false){
  const b=el(parent,"button",title,primary?"primary":"");
  b.type="button"; b.onclick=fn;
  return b;
}
function title(box,text){
  box.hidden=false; box.replaceChildren();
  const h=el(box,"h2",text);
  h.tabIndex=-1; h.focus({preventScroll:true});
  if(box.getBoundingClientRect().top<0 || box===results)box.scrollIntoView();
  return h;
}
async function request(path,data,done){
  if(busy)return;
  busy=true; notice.textContent=path==="verify"?"查證中，首次載入案例可能需要約半分鐘…":"處理中，請稍候…";
  document.querySelectorAll("main button,main input,main textarea").forEach(n=>n.disabled=true);
  notice.scrollIntoView({block:"nearest"});
  try{
    const r=await fetch("/api/"+path,data?{signal:AbortSignal.timeout(45000),method:"POST",headers:{"Content-Type":"application/json",
      "X-CSRF-Token":$('meta[name="csrf-token"]').content},body:JSON.stringify(data)}:{signal:AbortSignal.timeout(15000)});
    const body=await r.json();
    if(!r.ok){
      if(body.error?.code==="no_unseen_scenario"){
        notice.textContent=""; completed();return;
      }
      throw new Error(body.error?.message||"服務暫時無法使用。");
    }
    notice.textContent="";done(body);
  }catch(e){
    notice.textContent=e.name==="TimeoutError"?"等候逾時，請重新試一次。":e instanceof TypeError||e instanceof SyntaxError?"連線失敗，請稍後再試。":e.message;
    notice.focus();
  }finally{
    busy=false;
    document.querySelectorAll("main button,main input,main textarea").forEach(n=>n.disabled=false);
    if((location.hash||"#verify")!=="#"+page)navigate();
  }
}
function navigate(){
  if(busy)return;
  const hash=location.hash.slice(1);
  page=Object.hasOwn(views,hash)?hash:"verify";
  if(hash && hash!==page)history.replaceState(null,"","#verify");
  document.querySelectorAll("nav a").forEach(a=>{
    if(a.hash==="#"+page)a.setAttribute("aria-current","page");else a.removeAttribute("aria-current");
  });
  for(const key in views)$("#"+key).hidden=key!==page;
  const [lead,accent,desc]=views[page];
  $("h1").textContent=lead;el($("h1"),"mark",accent);$("#intro").textContent=desc;
  notice.textContent="";results.hidden=page!=="verify"||!results.childElementCount;
  window.scrollTo(0,0);
  if(page==="learn"){
    if(desired){const k=desired;desired=null;difficulty=0;menu();start(k);}
    else if(!learn.childElementCount)menu();
  }
  if(page==="progress")progress();
}
window.addEventListener("hashchange",navigate);
document.querySelectorAll("header a[href^='#']").forEach(a=>a.onclick=e=>{
  e.preventDefault();
  if(busy)return;
  history.pushState(null,"",a.hash);navigate();$("h1").focus({preventScroll:true});
});
window.addEventListener("popstate",()=>{if(!location.hash)navigate()});
function resetResult(){
  $("#counter").textContent=msg.value.length+" / 2000";
  msg.setCustomValidity("");results.replaceChildren();results.hidden=true;notice.textContent="";
}
msg.oninput=resetResult;
$("#payments").onchange=resetResult;
$("#clear").onclick=()=>{$("#check").reset();resetResult();msg.focus()};
const examples=["還沒看房，房東就要求立即付訂金。","兼職面試前，對方要求先繳保證金。","自稱客服的人突然要求我開啟螢幕分享。"];
document.querySelectorAll(".examples button").forEach((b,i)=>b.onclick=()=>{
  $("#check").reset();msg.value=examples[i];resetResult();msg.focus();
});
$("#check").onsubmit=e=>{
  e.preventDefault();
  if(!msg.value.trim()){msg.setCustomValidity("請輸入想查證的內容。");msg.reportValidity();return;}
  resetResult();
  request("verify",{text:msg.value,payment_status:$("input[name=payment]:checked").value},showCheck);
};
function showCheck(r){
  const v=r.verdict;
  title(results,"綜合判斷："+v.title).className=r.risk;
  el(results,"p",v.hint,"verdict "+r.risk);
  el(results,"p",v.summary);
  const ai=el(results,"p",null,"ai-line");
  el(ai,"strong",r.ai.used?"AI 有參與":"AI 未參與");
  ai.append("　"+r.ai.note);
  el(results,"h3","判斷原因");
  if(r.reasons.length){
    const list=el(results,"ol",null,"reasons");
    for(const x of r.reasons){
      const li=el(list,"li",null,x.level);
      el(li,"span",x.source==="ai"?"AI 解讀":"本機規則","tag");
      if(x.label)el(li,"strong",x.label);
      if(x.quote)el(li,"q",x.quote);
      if(x.explanation)el(li,"span",x.explanation,"why");
    }
  }else el(results,"p",r.risk==="unknown"?"沒有找到可引用的可疑內容，但這不代表安全。":"沒有找到要求你付款、交出資料或操作帳戶的內容。");
  if(r.local_notice&&!r.reasons.some(x=>x.source==="local"))el(results,"p",r.local_notice.title+" · "+r.local_notice.detail,"caution");
  el(results,"h3","建議怎麼做");
  const list=el(results,"ol");r.actions.forEach(a=>el(list,"li",a.text));
  if(r.risk==="no_obvious_risk")el(results,"p","規則與 AI 都可能漏判。付款或提供資料前，仍請自行查證。","caution");
  el(results,"p",r.limitations.join(" "),"note");
  const d=el(results,"details");el(d,"summary","查看查證來源與過程");
  const seen=new Set();
  for(const e of r.evidence){
    const text=(e.kind==="case"?"歷史闢謠案例 · ":"")+e.excerpt+(e.source_date?" · "+e.source_date:"");
    if(seen.has(text))continue;
    seen.add(text);
    const p=el(d,"p",text+" ");
    if(["https://data.gov.tw/dataset/38262","https://data.gov.tw/dataset/176455"].includes(e.source_page)){
      const a=el(p,"a","官方資料 ↗");a.href=e.source_page;a.target="_blank";a.rel="noopener noreferrer";
    }
  }
  el(d,"p","網域清單 "+(r.data.domain_list_as_of?.slice(0,7)||"未知")+" ｜ 案例 "+(r.data.cases_as_of||"未知"));
  const labels={url_parser:"網址解析",check_165:"165 網域比對",domain_format:"網域格式",red_flags:"風險訊號",rag:"相似案例",llm:"AI 分析",reflection:"引用核對"};
  const states={ok:"完成",match:"有結果",no_match:"未命中",stale:"資料過舊或日期不明",failed:"失敗",skipped:"略過",unavailable:"暫時無法使用"};
  r.checks.forEach(c=>el(d,"p",labels[c.name]+"　"+states[c.status]));
  const k=r.training_category;
  button(el(results,"div",null,"group"),k?"試試"+names[k]+"練習 →":"前往防詐練習 →",()=>{
    desired=k;learn.replaceChildren();location.hash="learn";
  },true);
}
function menu(){
  title(learn,"今天想練什麼？");
  el(learn,"p","有未完成的題目時，會先接續上次進度。");
  difficultyPicker();
  const g=el(learn,"div",null,"group subjects");
  for(const k in names)button(g,names[k]+"練習",()=>start(k));
  button(g,"學長推薦一題",()=>start(),true);
}
let category;
function start(k=null,review=false){
  category=k;
  request("training/start",{category:k||undefined,review,level:difficulty},q=>{
    round=q;
    if(!q.scenario)return investigation(q);
    const s=q.scenario;
    title(learn,names[s.category]+"練習");
    if(k&&s.category!==k)el(learn,"p","先完成上次的題目，再選擇新主題。","note");
    el(learn,"h3",s.text);
    const form=el(learn,"form");
    for(const [key,label,options] of [["action","你會怎麼做？（單選）",s.action_options],["signal","有哪些風險訊號？（複選）",s.signal_options]]){
      const field=el(form,"fieldset");el(field,"legend",label);
      options.forEach(o=>{
        const l=el(field,"label",null,"choice"),i=el(l,"input");
        i.type=key==="action"?"radio":"checkbox";i.required=key==="action";i.name=key;i.value=o.id;l.append(o.text);
      });
    }
    el(form,"button","送出答案","primary").type="submit";
    form.onsubmit=e=>{
      e.preventDefault();const f=new FormData(form);
      request("training/answer",{round_id:q.round_id,action_id:f.get("action"),signal_ids:f.getAll("signal")},answer);
    };
    button(learn,"重新載入回合",()=>start(k));
  });
}
function completed(){
  const k=category;
  title(learn,(k?names[k]:"各主題")+"（"+levelName(difficulty)+"）已完成");
  el(learn,"p","可以複習歷史得分最低的題目。");
  const g=el(learn,"div",null,"group");
  button(g,"開始複習",()=>start(k,true),true);button(g,"其他主題",menu);
}
function answer(a){
  title(learn,a.score+" / 100 分");
  const labels=Object.fromEntries(round.scenario.signal_options.map(o=>[o.id,o.text]));
  el(learn,"p","安全行動 "+(a.action_correct?50:0)+" / 50　風險辨識 "+(a.score-(a.action_correct?50:0))+" / 50");
  for(const [key,label] of [["correct","答對"],["missed","漏選"],["extra","多選"]]){
    const ids=a[key+"_signal_ids"];if(ids.length)el(learn,"p",label+"　"+ids.map(id=>labels[id]).join("、"));
  }
  el(learn,"h3",a.feedback.mode==="ai"?"AI 教練重點":"練習解說（固定教材）");
  el(learn,"p",a.feedback.text,"note");
  reflection(a,a.question,"再想一步");
}
function reflection(a,prompt,heading){
  const f=el(learn,"form");el(f,"h3",heading+"（選填，不計分）");
  el(f,"label",prompt).htmlFor="reason";
  const t=el(f,"textarea");t.id="reason";t.autocomplete="off";t.spellcheck=false;t.maxLength=300;t.required=true;t.placeholder="用自己的話說明，請勿提供個資（限 300 字）";
  const g=el(f,"div",null,"group");el(g,"button","看看教練怎麼說").type="submit";
  const area=el(learn,"div");area.setAttribute("aria-live","polite");
  f.onsubmit=e=>{
    e.preventDefault();request("training/reflect",{round_id:a.round_id,reason:t.value},r=>{
      area.replaceChildren();el(area,"h3",r.mode==="ai"?"AI 選題追問":"固定教材追問");
      el(area,"p",r.text);el(area,"p",r.question,"note");area.scrollIntoView({block:"nearest"});
    });
  };
  const next=el(learn,"div",null,"group");button(next,"推薦下一題 →",()=>{difficulty=0;start()},true);button(next,"選擇主題",menu);
}
function progress(){
  const box=$("#progress");title(box,"學習紀錄");
  button(box,"重新整理",progress);
  request("training/progress",null,p=>{
    title(box,"已完成 "+p.completed_rounds+" 回合");
    el(box,"p",p.mean_score==null?"完成第一題後，這裡會顯示你的平均分數與各主題表現。":"平均 "+p.mean_score+" 分 · 未滿分的回合列入加強練習。");
    showSkills(box,p);
    for(const k in names){
      const w=p.weaknesses.find(x=>x.category===k);
      const row=el(box,"div",null,"row stat");el(row,"strong",names[k]);
      el(row,"span",w?"未滿分 "+w.incorrect_count+" / "+w.total_attempts+" 回合":"尚未練習");
      button(row,"練習"+names[k],()=>{desired=k;learn.replaceChildren();location.hash="learn"});
    }
  });
}
navigate();
