"use strict";
const levels=["自動調整","入門","進階","推理","專家"];
const skills={signal:"風險辨識",source:"資訊查證",evidence:"證據判讀",decision:"安全決策",reason:"理由完整性"};
let difficulty=0;
function levelName(n){return n?"Lv."+n+" "+levels[n]:levels[0]}
function difficultyPicker(){
  const field=el(learn,"fieldset");
  el(field,"legend","挑選難度");
  const list=el(field,"div",null,"levels");
  const hint=el(field,"p",null,"hint");
  const tips=["先從入門開始，最近三題平均達 85 分升級，低於 60 分降級。題目用完會選鄰近難度。","找出最直接的查證管道，練習辨認明顯風險。","分辨一般流程和可疑要求。正常情境也會出題。","比對多項線索，分辨哪些資訊還不足以下結論。","先寫出你的判斷與依據，再看選項核對想法。"];
  hint.textContent=tips[difficulty];
  levels.forEach((_,i)=>{
    const label=el(list,"label"),radio=el(label,"input");
    radio.type="radio"; radio.name="difficulty"; radio.value=i;radio.checked=i===difficulty;
    label.append(levelName(i));
    radio.onchange=()=>{difficulty=i;hint.textContent=tips[i]};
  });
  el(learn,"h3","選擇主題");
}
function questionBlock(parent,options,name,label,multi=false){
  const field=el(parent,"fieldset");el(field,"legend",label);
  const choices=el(field,"div",null,"answers");
  for(const [key,text] of Object.entries(options)){
    const l=el(choices,"label",null,"choice"),i=el(l,"input");
    i.type=multi?"checkbox":"radio";i.name=name;i.value=key;i.required=!multi;l.append(text);
  }
}
function investigation(q){
  const expert=q.level===4;
  title(learn,names[q.category]+"練習　"+levelName(q.level));
  el(learn,"p","虛構演練　／　"+(q.source?"第一步　選擇查證管道":"第二步　判讀線索"),"folio");
  el(learn,"h3",q.text,"story");
  if(q.source){
    el(learn,"p","哪個來源最能回答關鍵問題？送出後不能更改。");
    const group=el(learn,"div",null,"paths");
    for(const [source,text] of Object.entries(q.source)){
      button(group,text+"　↗",()=>request("training/clue",{round_id:q.round_id,source},investigation));
    }
    if(q.level===1)el(learn,"p","提示：想想誰能直接證實對方的說法。","hint");
  }else{
    const note=el(learn,"div",null,"note");
    el(note,"strong",q.chosen);el(note,"div",q.clue);
    const form=el(learn,"form");
    const details=el(form,"div");
    if(q.scope)questionBlock(details,q.scope,"scope","這份線索能解答核心問題嗎？");
    questionBlock(details,q.signal,"signal","原情境有哪些警訊？可複選，沒有就留空",true);
    questionBlock(details,q.verdict,"verdict","綜合新線索，你怎麼判斷？");
    questionBlock(details,q.action,"action","你下一步會怎麼做？");
    const prose=el(form,"div",null,"prose");
    const minimum=expert?12:4;
    el(prose,"label",expert?"先用自己的話說明判斷、證據和下一步":"哪個細節讓你做出判斷？你會如何查證？").htmlFor="explanation";
    const t=el(prose,"textarea"); t.name="reason";t.id="explanation";t.required=true;t.minLength=minimum;t.maxLength=300;t.autocomplete="off";t.spellcheck=false;
    t.placeholder="請寫 "+minimum+"～300 字，避開帳密、驗證碼等敏感詞與個資。";
    el(prose,"small","本機依主題詞和查證方式各計 5 分，只檢查是否提及。原文不保存、不傳給 AI。");
    const submit=el(form,"button","送出判斷","primary");submit.type="submit";
    if(expert){
      form.prepend(prose);details.hidden=submit.hidden=true;
      const reveal=button(prose,"核對我的判斷",()=>{
        if(!t.reportValidity()||t.value.trim().length<minimum){t.focus();return}
        reveal.hidden=true;details.hidden=submit.hidden=false;details.querySelector("input").focus();
      },true);
    }
    form.onsubmit=e=>{
      e.preventDefault();const f=new FormData(form);
      request("training/finish",{round_id:q.round_id,scope:f.get("scope")||undefined,action:f.get("action"),signals:f.getAll("signal"),verdict:f.get("verdict"),reason:t.value},report);
    };
  }
  button(learn,"接續本回合",()=>start(category));
}
function meters(parent,data,percent){
  const block=el(parent,"div",null,"skills");
  for(const [k,label] of Object.entries(skills)){
    const max=percent?100:({signal:25,source:25,evidence:20,decision:20,reason:10})[k];
    const part=el(block,"div");
    el(part,"span",label);el(part,"b",data[k]+(percent?"%":" / "+max));
    const m=el(part,"progress");m.max=max;m.value=data[k];m.setAttribute("aria-label",label);
  }
}
function report(a){
  title(learn,a.score+" / 100 分");
  el(learn,"p",names[round.category]+"　"+levelName(a.level)+"　／　"+a.verdict,"folio");
  meters(learn,a.points,false);
  const box=el(learn,"div",null,"note");
  el(box,"strong","建議行動　"+a.best);
  el(box,"p","直接查證　"+a.source+"。"+a.clue);
  if(a.scope)el(box,"p","線索判讀　"+a.scope);
  el(box,"p","原情境警訊　"+(a.signals.join("、")||"未見明顯警訊，仍需核實來源。"));
  if(a.missed.length)el(box,"p","漏選　"+a.missed.join("、"));
  if(a.extra.length)el(box,"p","多選　"+a.extra.join("、"));
  if(a.points.reason<10)el(box,"p","理由可再補充與題目相關的對象，並說明核對方式。");
  reflection(a,a.coach.question,a.coach.mode==="ai"?"AI 教練選題":"本機教材追問");
}
function showSkills(box,p){
  const c=p.challenge;
  el(box,"h3","挑戰進度　"+c.unique+" / 24 題");
  if(c.count){
    meters(box,c.skills,true);
    const lowest=Object.keys(skills).sort((a,b)=>c.skills[a]-c.skills[b])[0];
    el(box,"p","新版 "+c.count+" 回合的平均得分率。"+(c.skills[lowest]<100?"優先練習「"+skills[lowest]+"」。":"五項都拿到滿分。"),"hint");
  }
  el(box,"p",c.active?"下次開始時會接續未完成的回合。":"建議挑戰　"+names[c.category]+"　"+levelName(c.next_level),"note");
  el(box,"h3","各主題紀錄（含舊版）");
}
