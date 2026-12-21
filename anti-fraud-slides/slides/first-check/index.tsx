import caseShot from './assets/case.png'
import React from 'react'
import type { DesignSystem, Page, SlideMeta } from '@open-slide/core'
import seal from './assets/press.svg'
import home from './assets/home1280.png'
import job from './assets/live-job.png'
import trace from './assets/trace.png'
import coach from './assets/score390.png'
import progress from './assets/progress390.png'

export const meta: SlideMeta = {title:'先別匯！大學生防詐學長',createdAt:'2026-12-20T06:40:00Z'}
export const design: DesignSystem = {
 palette:{bg:'#f7f4eb',text:'#24271f',accent:'#ad3120'},
 fonts:{display:'"PMingLiU", serif',body:'"Microsoft JhengHei", sans-serif'},
 typeScale:{hero:194,body:38},radius:0
}
const repo='https://github.com/RainYu0510/NCCU_AI_Final_Project'
const style=`
.xbh{width:1920px;height:1080px;position:relative;background:var(--osd-bg,#f7f4eb);color:var(--osd-text,#24271f);padding:54px 98px;box-sizing:border-box;font:var(--osd-size-body,38px)/1.55 var(--osd-font-body,"Microsoft JhengHei",sans-serif);text-align:left}
.xbh *{box-sizing:border-box}
.xbh header,.xbh footer,.xbh .row{display:flex;align-items:center;justify-content:space-between}
.xbh header{font-size:27px;font-weight:700;letter-spacing:3px;padding-bottom:17px;border-bottom:6px double}
.xbh footer{position:absolute;bottom:38px;left:98px;right:98px;font-size:23px;color:#5c594f}
.xbh h1,.xbh h2,.xbh h3,.xbh p{margin:0;padding:0}
.xbh h1,.xbh h2,.xbh h3{font-family:var(--osd-font-display,"PMingLiU",serif);font-weight:900;line-height:1.22}
.xbh h1{font-size:var(--osd-size-hero,194px);letter-spacing:-10px}
.xbh h2{font-size:78px;margin:48px 0 40px}
.xbh h3{font-size:52px;margin-bottom:17px}
.xbh strong,.xbh a,.xbh .red{color:var(--osd-accent,#ad3120)}
.xbh a{text-decoration:underline;text-underline-offset:7px}
.xbh p+p,.xbh p+h3{margin-top:42px}
.xbh .shot{overflow:hidden;flex-shrink:0;outline:1px solid #bcb4a3}
.xbh .shot img{width:100%;max-width:none;display:block}
.xbh table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}
.xbh th,.xbh td{padding:21px 0;border-bottom:2px solid #bcb4a3;text-align:right;width:25%}
.xbh th:first-child,.xbh td:first-child{text-align:left;width:50%}
.xbh th{font-size:32px}
.xbh td{font-size:44px}
`
function Sheet({n,topic,source,children}:{n:number,topic:string,source?:React.ReactNode,children:React.ReactNode}){
 return <section className="xbh"><style>{style}</style>
 <header><span>校園生活誌　／　防詐專題</span><span>{topic}</span></header>
 {children}
 {n>1&&<footer><span>{source}</span><b>{String(n).padStart(2,"0")}　／　12</b></footer>}</section>
}
function Shot({src,w,y=0,h,alt}:{src:string,w:number,y?:number,h:number,alt:string}){
 return <div className="shot" style={{width:w,height:h}}><img src={src} alt={alt} style={{transform:'translateY(-'+y+'px)'}}/></div>
}
function Tag({old,invert,children}:{old?:boolean,invert?:boolean,children:React.ReactNode}){
 const bg=invert?'white':old?'#65675c':'#ad3120', fg=invert?'#ad3120':'white'
 return <span style={{display:'inline-block',background:bg,color:fg,fontFamily:'"Microsoft JhengHei",sans-serif',fontSize:28,fontWeight:700,lineHeight:1,padding:'9px 16px',marginRight:18,verticalAlign:'middle',letterSpacing:2}}>{children}</span>}
function Cover(){return <Sheet n={1} topic="政大 AI 課程期末專案">
 <div className="row" style={{height:715}}>
 <div style={{width:850}}><h1>先別匯<span className="red">！</span></h1>
 <h3 style={{fontSize:78,margin:'12px 0 35px'}}>大學生防詐學長</h3>
 <p className="red" style={{fontWeight:700}}>練習自己查證，找出下一個可疑訊號</p><p>余萬崧　大同大學資訊工程學系</p></div>
 <img src={seal} style={{width:800}} alt="先查證"/></div>
 <div className="row" style={{borderTop:'2px solid',paddingTop:33}}>
 <a href="https://www.youtube.com/watch?v=QOxilO64qUI" style={{marginRight:80}}>YouTube 操作示範</a><a href={repo}>GitHub 專案原始碼</a></div>
 </Sheet>}
function Goal(){return <Sheet n={2} topic="專案目的" source="《先別匯！》訊息查證首頁">
 <h2 style={{marginBottom:22}}>讓大學生把每次查證變成一次判斷練習</h2>
 <p style={{fontSize:40}}>這次可以問 AI「這是詐騙嗎？」下次換個情境，自己能找出關鍵證據嗎？</p>
 <div className="row" style={{height:630}}>
 <div style={{width:735,textWrap:'pretty'}}><h3>查完訊息，自己做一次決定</h3>
 <p>網站可推薦同類情境題。學生<strong>自己選擇查證來源</strong>，根據取得的線索決定下一步。</p>
 <h3>看懂自己漏了什麼</h3>
 <p>系統指出漏看的警訊，用<strong>五項分數</strong>呈現判斷過程，再依失分主題和近期成績安排練習。</p></div>
 <Shot src={home} w={925} h={530} alt="可輸入訊息、選擇付款狀態的查證首頁"/></div>
 </Sheet>}
function Difference(){return <Sheet n={3} topic="市面工具與專案特色" source={<span>功能資料取自　<a href="https://whoscall.com/zh-hant/blog/articles/1404-content-checker">Whoscall 一鍵查</a>　與　<a href="https://www.trendmicro.com/zh_tw/about/newsroom/press-releases/2024/2024-12-05.html">趨勢科技 AI 防詐達人</a>　　僅比較所列功能，未測試各產品準確率。</span>}>
 <h2>三種工具，查證後各能做什麼？</h2>
 <style>{'.xbh .cmp :is(th,td){text-align:left;width:28%;font-size:36px;padding:19px 20px;vertical-align:top}.xbh .cmp :is(th,td):first-child{width:16%;font-weight:bold}.xbh .cmp :is(th,td):last-child{background:#eee6d6}.xbh .cmp th{border-bottom:3px solid}'}</style>
 <table className="cmp"><thead><tr><th>比較項目</th><th>Whoscall 一鍵查</th><th>趨勢科技 AI 防詐達人</th><th><strong>先別匯！</strong></th></tr></thead>
 <tbody><tr><td>使用時機</td><td>收到可疑訊息截圖</td><td>收到陌生簡訊或連結</td><td>租屋或打工遇到疑點</td></tr>
 <tr><td>查證方式</td><td>分析截圖中的電話、網址與文字</td><td>查證圖片、文字、電話號碼或網址</td><td>分析訊息中的要求，比對 165 資料</td></tr>
 <tr><td>使用者體驗</td><td>閱讀針對訊息內容產生的防詐警語</td><td>查看風險提示，另可啟用簡訊過濾與網頁防護</td><td>接著做同類題目，自己選擇查證來源並解釋決定</td></tr></tbody></table>
 <p style={{marginTop:32}}>《先別匯！》的設計重點是讓學生<strong>練習判斷證據是否充分</strong>，再依失分情況安排下一題。</p>
 </Sheet>}
function Models(){return <Sheet n={4} topic="系統架構" source={<span>警政署 165 開放資料　<a href="https://data.gov.tw/dataset/176455">涉詐網域</a>　<a href="https://data.gov.tw/dataset/38262">闢謠案例</a>　　2026 年 12 月 19 日匯入。姓名與自由格式地址無法自動遮蔽，畫面提醒使用者自行刪除。</span>}>
 <h2 style={{marginBottom:26}}>遮蔽個資後，讓 AI 讀完整則訊息</h2>
 <svg viewBox="0 0 1724 680" width="1724" height="680" role="img" aria-label="訊息在本機遮蔽個資後整則交給 GPT，同時附上本機行為規則與相似案例；AI 理由須逐字引用原文，綜合結果取本機與 AI 較高者，AI 失敗時仍保留本機警示">
 <defs><marker id="tip" markerWidth="10" markerHeight="10" refX="8" refY="4" orient="auto"><path d="M0 0L8 4L0 8Z" fill="#726b5d"/></marker><marker id="tipr" markerWidth="10" markerHeight="10" refX="8" refY="4" orient="auto"><path d="M0 0L8 4L0 8Z" fill="#ad3120"/></marker></defs>
 {['M210 310H252','M520 310H555V174H582','M555 310V470H582','M1000 310H1022','M1330 310H1382','M1557 408V472','M390 212V22H1180V204'].map(d=><path key={d} d={d} fill="none" stroke="#726b5d" strokeWidth="4" markerEnd="url(#tip)"/>)}
 <path d="M970 174H1000V470H970" fill="none" stroke="#726b5d" strokeWidth="4"/>
 <path d="M780 568V614H1382" fill="none" stroke="#ad3120" strokeWidth="5" strokeDasharray="14 9" markerEnd="url(#tipr)"/>
 <text x="785" y="56" textAnchor="middle" fontSize="29" fontWeight="bold" fill="#24271f">整則遮蔽後全文</text>
 {[[0,212,210,'訊息輸入','Flask 接收','整則文字'],[260,212,260,'個資遮蔽','帳號、網址等','換成標記'],[590,76,380,'案例檢索（RAG）','MiniLM＋FAISS','找語意相近案例'],[590,372,380,'本機行為規則','比對 105,971 個網域','抓催款、索取證件'],[1030,212,300,'GPT-4o mini','讀全文、規則、案例','判斷風險並引用'],[1390,212,334,'引用驗證','理由須逐字出自原文','對不上就丟棄'],[1390,480,334,'綜合判斷','本機與 AI 取較高者','AI 失敗仍有警示']].map(([x,y,w,title,a,b],i)=><g key={i} transform={'translate('+x+' '+y+')'}>
 <rect width={w} height={i===6?168:196} fill={i===6?'#a33322':i===1?'#e4d9c4':'#eee9dd'}/>
 <g textAnchor="middle" fill={i===6?'white':'#24271f'} fontSize={30}><text x={Number(w)/2} y={53} fontWeight="bold" fontSize={37}>{title}</text><text x={Number(w)/2} y={101}>{a}</text><text x={Number(w)/2} y={145}>{b}</text></g></g>)}
 <text x="990" y="664" textAnchor="middle" fontSize="31" fill="#ad3120">本機規則結論是下限，AI 失敗或判得較輕都不會移除</text>
 </svg></Sheet>}
function Adjust(){return <Sheet n={5} topic="改版動機" source={<span>兩版的實際查證紀錄，模型皆為 gpt-4o-mini。　<a href={repo+'/blob/main/xian-bie-hui/experiments/check14-live.md'}>舊版紀錄</a>　<a href={repo+'/blob/main/xian-bie-hui/experiments/check14-v2.md'}>2.0 紀錄</a></span>}>
 <h2 style={{margin:'40px 0 26px'}}>同一則詐騙訊息，舊版 AI 根本沒看到原文</h2>
 <div style={{padding:'18px 30px',background:'#24271f',color:'#f7f4eb',fontSize:36,display:'flex',alignItems:'center',gap:26}}>
 <span style={{fontSize:26,fontWeight:700,letterSpacing:2,border:'2px solid #f7f4eb',padding:'6px 12px',whiteSpace:'nowrap'}}>測試訊息</span>
 <span>「兼職任務：幫商品按讚、留評價，一單賺50元，<b style={{color:'#f0b08a'}}>先儲值1000解鎖高佣金任務</b>」</span></div>
 <style>{'.xbh .vs{margin-top:22px;table-layout:fixed}.xbh .vs :is(th,td){width:auto;padding:18px 26px;text-align:left;vertical-align:middle;font-size:35px;line-height:1.42}.xbh .vs tr>:first-child{width:15%;padding-left:0;font-size:31px;color:#615d51}.xbh .vs tr>:nth-child(2){width:40%}.xbh .vs tr>:last-child{background:#eee6d6}.xbh .vs thead th{font-size:40px;border-bottom:3px solid #24271f}.xbh .vs thead th:last-child{background:#a53222;color:white}.xbh .vs .verdict{font-size:44px;font-weight:900}'}</style>
 <table className="vs">
 <thead><tr><th scope="col"></th><th scope="col"><Tag old>舊版</Tag>只給規則摘要</th><th scope="col"><Tag invert>2.0</Tag>遮蔽個資後給整則原文</th></tr></thead>
 <tbody>
 <tr><th scope="row">AI 拿到</th><td>規則摘要一句：<br/>「本次規則檢查未發現明顯訊號」</td><td>整則訊息，加上本機規則：<br/>「工作任務要求先墊款或儲值」</td></tr>
 <tr><th scope="row">AI 引用</th><td>「本次規則檢查未發現明顯訊號」</td><td>「<strong>先儲值1000解鎖高佣金任務</strong>」</td></tr>
 <tr><th scope="row">結果</th><td className="verdict" style={{color:'#56584e'}}>未發現明顯風險</td><td className="verdict"><strong>高風險</strong></td></tr>
 </tbody></table>
 <p style={{marginTop:36,fontWeight:700}}>舊版就算改寫提示詞，AI 能引用的也只有規則摘要；規則沒抓到的詐騙，AI 也看不到。</p>
 </Sheet>}
function Bars({title,a,b,n}:{title:string,a:number,b:number,n:number}){
 return <div style={{marginBottom:36}}><b style={{fontSize:35}}>{title}</b>
 {[a,b].map((v,i)=><div key={i} style={{display:'grid',gridTemplateColumns:'112px 554px 295px',gap:14,alignItems:'center',height:58,fontSize:31,fontVariantNumeric:'tabular-nums'}}>
 <span>{i?'調整版':'初版'}</span><div style={{background:'#e9e3d6',height:29}}><div style={{background:i?'#ad3120':'#65675c',height:29,width:v/n*100+'%'}}/></div>
 <b style={{color:i?'#ad3120':'#56584e'}}>{+(100*v/n).toFixed(1)}%　({v}/{n})</b></div>)}</div>}
function Findings(){return <Sheet n={6} topic="同題實驗（改版前）" source={<span><a href={repo+'/blob/main/xian-bie-hui/experiments/README.md'}>第二輪實驗</a>　同一批 60 題，含 30 題風險案例，各條滿格為 100%。兩版都在 2.0 之前，AI 都只看規則摘要；2.0 尚未用這 60 題重測。</span>}>
 <h2 style={{marginBottom:22}}>調整版答對更多題，卻只認出 1 題風險</h2>
 <div style={{fontSize:32,color:'#3e4036',borderLeft:'8px solid #bcb4a3',paddingLeft:22,lineHeight:1.6}}><b>初版</b>：原始本機規則＋只說明引用規則的提示詞。　<b className="red">調整版</b>：擴充本機規則＋要求逐筆引用（第 5 頁舊版即此版）。</div>
 <div className="row" style={{marginTop:34,alignItems:'flex-start'}}>
 <div><Bars title="全部題目中答對的比例" a={6} b={26} n={60}/><Bars title="風險題中，本機找到可疑訊號的比例" a={9} b={27} n={30}/><Bars title="風險題中，系統最終辨識出風險的比例" a={4} b={1} n={30}/></div>
 <div style={{width:666}}><h3>另外 29 題怎麼了？</h3><p>調整版有 26 題無法判定，3 題漏報。於是我讓<strong>本機警示獨立顯示</strong>，即使 AI 沒有結論，學生仍看得到提醒。</p>
 <div style={{marginTop:42}}><Shot src={job} w={660} y={1355} h={300} alt="求職收費警示與 AI 無法判定同時顯示"/></div></div></div></Sheet>}
function Stack({label,parts,sum}:{label:string,parts:[string,number,string,string][],sum:React.ReactNode}){
 return <div style={{display:'grid',gridTemplateColumns:'120px 1000px 1fr',gap:24,alignItems:'center',height:124,fontSize:34}}>
 <b style={{fontSize:36}}>{label}</b>
 <div style={{display:'flex',height:70}}>{parts.map(([name,v,bg,fg])=><div key={name} style={{width:v/14*100+'%',background:bg,color:fg,display:'flex',alignItems:'center',justifyContent:'center',fontWeight:700,whiteSpace:'nowrap',borderRight:'3px solid #f7f4eb'}}>{v>2?name+' '+v:v}</div>)}</div>
 <div style={{fontVariantNumeric:'tabular-nums'}}>{sum}</div></div>}
function Engine2(){return <Sheet n={7} topic="查證引擎 2.0 驗收" source={<span><a href={repo+'/blob/main/xian-bie-hui/experiments/check14-v2.md'}>2.0 驗收紀錄</a>　gpt-4o-mini，付款狀態「還沒付款」。舊版數據來自同 14 則的正式站紀錄。</span>}>
 <h2 style={{marginBottom:30}}>同樣 14 則可疑原文，2.0 每則都示警</h2>
 <Stack label="舊版" parts={[['無法判定',8,'#8c887c','white'],['未發現明顯風險',6,'#ddd5c4','#24271f']]} sum={<span>高風險 0・提高警覺 0</span>}/>
 <Stack label="2.0" parts={[['高風險',13,'#ad3120','white'],['提高警覺',1,'#e0a15a','#24271f']]} sum={<span className="red" style={{fontWeight:700}}>高風險 13・提高警覺 1</span>}/>
 <div className="row" style={{marginTop:56,alignItems:'stretch',gap:40}}>
 {[['10 則正常訊息','0 則誤報','9 則未發現明顯風險，1 則房租轉帳判為無法判定'],['3 組否定句','0 則誤報','「不用儲值」不示警，對應的肯定句 3 則皆高風險']].map(([a,b,c])=><div key={a} style={{flex:1,borderTop:'3px solid #24271f',paddingTop:18}}>
 <div className="row"><b style={{fontSize:36}}>{a}</b><strong style={{fontSize:50}}>{b}</strong></div><div style={{fontSize:31,color:'#56584e'}}>{c}</div></div>)}
 </div>
 <div style={{marginTop:56,padding:'20px 30px',borderLeft:'10px solid #ad3120',background:'#eee6d6',fontSize:34}}>
 <b>這不是準確率：</b>規則是看過這些題目後才寫的。另有一則社團費轉給總務的正常訊息被判為<strong>提高警覺</strong>，需要用沒看過的新訊息再評估。</div>
 </Sheet>}
function Redesign(){return <Sheet n={8} topic="練習改版" source="左圖依原題重排，右圖為租屋練習截圖。統計僅含原題庫的 8 道行動單選題。">
 <h2>只挑最長的選項，<strong>8 題全對</strong></h2>
 <div className="row" style={{marginTop:62,padding:'0 20px'}}>
 <div style={{width:780}}><h3><Tag old>舊版練習</Tag>直接選答案</h3>
 <div style={{height:470,padding:'30px 40px',outline:'1px solid #bcb4a3',fontSize:40}}>
 <b>還沒看房就被催付訂金，你會怎麼做？</b>
 <ol type="A" style={{margin:'22px 0 0 60px',lineHeight:2.55}}>
 <li>先付訂金</li>
 <li className="red" style={{fontWeight:700}}>約看房並核對出租權<span style={{float:'right',fontSize:32,lineHeight:'102px'}}>正解</span></li>
 <li>只看照片就決定</li>
 </ol></div>
 <p style={{marginTop:24}}>每題的正解都比其他選項長。</p></div>
 <div><h3 className="red"><Tag>新版練習</Tag>先查證，再判斷</h3>
 <Shot src={caseShot} w={780} y={804} h={470} alt="改版後查核出租授權，取得屋主否認委託的線索"/>
 <p style={{marginTop:24}}>查了出租權，才發現<strong>屋主否認委託</strong>。</p></div>
 </div></Sheet>}
function Outcome(){return <Sheet n={9} topic="網站實測" source="租屋題實際操作截圖，使用本機固定教材。風險辨識答對兩項中的一項，12.5 分四捨五入為 13 分。">
 <h2>租屋題拿了 88 分，漏看了什麼？</h2>
 <div className="row" style={{alignItems:'flex-start',marginTop:53}}>
 <div><Shot src={caseShot} w={390} y={348} h={600} alt="選擇查核出租權，屋主否認委託"/><b style={{fontSize:32}}>選來源，取得線索</b></div>
 <div><Shot src={coach} w={328} y={6} h={600} alt="風險辨識得 13 分"/><b style={{fontSize:32}}>查看五項得分</b></div>
 <div><Shot src={progress} w={390} y={408} h={600} alt="推薦下一題練習租屋"/><b style={{fontSize:32}}>依弱點再練習</b></div>
 <div style={{width:452,fontSize:36}}><h3>漏看出租權</h3>
 <p>這次有勾「看房前催款」，漏了「拒絕證明出租權」。</p>
 <p>風險辨識拿到 <strong>13 / 25 分</strong>，其餘四項滿分。網站建議下一題繼續練租屋。</p>
 <p>最近三次平均達 85 分時，自動模式會調高難度。</p></div></div></Sheet>}
function Reflection(){return <Sheet n={10} topic="設計反思" source="目前的證據來自程式測試與模型實驗。尚未進行真人前後測。">
 <h2>怎麼知道學生真的學會了？</h2>
 <div style={{marginTop:36}}>
 {[
 ['證據要求','逐字核對可以擋下錯誤引用，也會拒絕漏附證據的合理回答。下一輪要分開追蹤棄答和漏報。'],
 ['研究問題','AI 被限制在規則找到的證據裡時，是否就看不出規則沒寫過的<strong>新型詐騙</strong>？2.0 讓 AI 讀全文，仍要用沒看過的訊息驗證。'],
 ['教練的自由度','讓 AI 從預先審核的問題中挑選追問，可以控制內容，但對意料之外的回答，追問可能不夠貼切。'],
 ['分數的限制','理由分只看關鍵概念。下一步要讓同學先做前測，練習後再用陌生情境測試，觀察能否自己找出風險。']
 ].map(([a,b])=><div key={a} className="row" style={{borderTop:'2px solid #bcb4a3',padding:'13px 0'}}><h3 style={{margin:0,fontSize:46}}>{a}</h3><div style={{width:1280,fontSize:35}} dangerouslySetInnerHTML={{__html:b}}/></div>)}
 </div><div style={{marginTop:34,fontSize:46}}><strong>我希望下一次沒有 AI 提醒時，學生也知道該查哪一份證據。</strong></div></Sheet>}
function Tests(){return <Sheet n={11} topic="附錄 A　測試與限制" source="依專案測試紀錄整理。新版教練以模擬回應測試，尚未驗證真實付費呼叫。">
 <h2>網站功能、模型判斷與學習成效分開驗證</h2>
 <div style={{marginTop:65}}>
 {[
 ['77 項','自動化測試通過','涵蓋查證、個資遮蔽、否定句、計分、重複送出、匿名進度與離線備援。'],
 ['3 種寬度','Chrome 操作測試','1280、390、320 像素。從查證到作答、追問及學習進度，另在 390 像素測試專家級。'],
 ['兩輪各 60 題','查證模型實驗','首輪比較純規則、純模型及完整系統。第二輪用另一批題目比較新舊版本。'],
 ['尚未施測','真人學習效果','目前沒有學生前後測資料，網站分數無法證明使用者在現實情境中能避開詐騙。']
 ].map(([a,b,c])=><div key={a} style={{display:'grid',gridTemplateColumns:'350px 420px 1fr',alignItems:'center',borderTop:'2px solid #bcb4a3',height:159,fontSize:35}}><strong style={{fontSize:47}}>{a}</strong><b>{b}</b><div>{c}</div></div>)}
 </div></Sheet>}
function Disclosure(){return <Sheet n={12} topic="附錄 B　AI 使用揭露" source={<span>圖為實驗報告的輸入與輸出紀錄。　<a href={repo+'/blob/main/xian-bie-hui/submission/prompts.md'}>完整系統指令及輸出</a>　　<a href={repo+'/blob/main/xian-bie-hui/docs/AI_USAGE.md'}>AI 使用紀錄</a></span>}>
 <h2>AI 如何參與開發與查證？</h2>
 <div className="row" style={{alignItems:'flex-start',marginTop:58}}>
 <Shot src={trace} w={1060} h={642} alt="G02 同一輸入下兩版模型的原始欄位差異"/>
 <div style={{width:605,fontSize:32}}><h3>GPT-4o mini</h3>
 <p>查證時讀取遮蔽個資後的全文，理由須逐字引用原文。左圖為 2.0 之前的引用紀錄。練習時，模型只從候選問題選擇追問，分數由程式計算。</p>
 <h3>Codex</h3><p>協助開發、測試及製作簡報。收到「那就直接完整改版吧」的指令後，產出新版題庫與評分程式。</p>
 <p style={{fontSize:29,color:'#ad3120'}}>〔待補原始操作介面截圖與作者說明〕</p></div></div></Sheet>}
export const notes = [
 '0:00–0:21　大家好，我是資工系三年級的余萬崧，今天要介紹我的專案「先別匯！大學生防詐學長」。最近很多大學生在租屋、打工，或接到假客服電話時被騙，所以我希望大家下次收到可疑訊息時，能先有所防備。',
 '0:21–0:37　你可能會問，直接問 AI 不就好了？我也試過，ChatGPT 會給很多建議，但它只幫你判斷這一次。所以我設計了練習題，讓你下次能自己判斷。',
 '0:37–0:48　跟市面上的查證工具比，我的網站專門針對大學生的情境，讓學生自己選查證來源，再說出理由。',
 '0:48–1:20　網站收到訊息後，先遮蔽個資，再分兩路檢查。一路用 RAG 找出相近的警政署闢謠案例；另一路用本機規則比對十萬多個詐騙網域，並找出催促付款這類危險行為。接著把整則訊息和這些結果交給 AI 判斷。AI 的理由必須逐字引用原文才會採用，而且就算 AI 失敗，本機警示也不會被拿掉。',
 '1:20–1:44　舊版就踩過坑。像這則兼職訊息，要你先儲值一千解鎖任務。舊版 AI 只拿到一句「本次規則檢查未發現明顯訊號」，也只能引用這句，判成未發現風險；2.0 拿到整則原文，引用「先儲值一千解鎖高佣金任務」，判成高風險。',
 '1:44–1:59　在 2.0 之前，我也試過擴充規則、改提示詞，就是這裡的調整版。六十題測下來，答對從六題升到二十六題，但三十題詐騙只認出一題。',
 '1:59–2:20　改成 2.0 後，我拿十四則可疑訊息重測。舊版一則都沒有示警，2.0 判出十三則高風險、一則提高警覺，正常訊息也沒有被誤判。不過規則是我看過這些訊息才寫的，所以這不能當作準確率。',
 '2:20–2:36　練習題也有類似的問題。舊版是選擇題，我每題都挑最長的選項，八題全對。新版改成先選查證方式，像這題，核對出租權才發現屋主根本沒有委託。',
 '2:36–2:50　這題我自己做，拿了八十八分。我注意到「看房前就催款」，卻漏了「拒絕證明出租權」。網站會指出我漏了什麼，再推薦租屋題讓我補練。',
 '2:50–3:09　這個專案讓我學到兩件事。第一，分數高不代表真的會判斷。第二，AI 只拿到規則找到的證據時，也會看不出新型詐騙。下一步，我想用沒看過的新訊息，同時測試同學和系統。',
 '3:09–3:20　附錄列了驗證細節：七十七項自動化測試都通過，網站也在三種螢幕寬度上測過，但還沒有做真人前後測。',
 '3:20–3:26　原始碼放在 GitHub，歡迎大家參考。謝謝大家。',
]
export default [Cover, Goal, Difference, Models, Adjust, Findings, Engine2, Redesign, Outcome, Reflection, Tests, Disclosure] satisfies Page[];
