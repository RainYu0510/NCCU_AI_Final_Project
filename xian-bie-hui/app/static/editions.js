(()=>{
const styles={press:"校刊",night:"夜間",poster:"海報"};
const skin=document.body.dataset.skin;
const art=document.createElement("div");art.className="art";art.setAttribute("aria-hidden","true");
document.querySelector(".hero").append(art);
const repeat=(n,f)=>Array.from({length:n},(_,i)=>f(i)).join("");
const images={
press:`<svg viewBox="0 0 270 200">
<g fill="none" stroke="#38382d" transform="translate(137 102) rotate(-15)">
${repeat(56,i=>'<ellipse rx="108" ry="57" stroke-width=".75" transform="rotate('+i*3.21+') scale(1 .95)"/>' )}
</g><circle cx="138" cy="102" r="60" fill="#f7f4eb"/>
<g transform="rotate(12 138 102)" fill="none" stroke="#b43a25">
<circle cx="138" cy="102" r="54" stroke-width="3"/><circle cx="138" cy="102" r="49"/>
<path d="M97 88h82m-82 32h82"/>
<g fill="#b43a25" stroke="none" text-anchor="middle" font-family="serif" font-weight="900">
<text x="138" y="113" font-size="24">先查證</text>
<text x="138" y="80" font-size="11">FACT CHECK</text><text x="138" y="136" font-size="11">◆　165　◆</text></g></g></svg>`,
night:`<svg viewBox="0 0 360 213"><defs><linearGradient id="scan"><stop stop-color="#77ebac" stop-opacity=".02"/><stop offset="1" stop-color="#77ebac" stop-opacity=".45"/></linearGradient></defs>
<g stroke="#38584e" fill="none" stroke-width=".8">
${repeat(13,i=>'<path d="M'+(i*28+8)+' 5v197"/>')}
${repeat(8,i=>'<path d="M8 '+(i*28+6)+'h336"/>')}
${repeat(5,i=>'<circle cx="176" cy="104" r="'+(i*21+16)+'"/>')}
<path d="M176 104l-8-100a100 100 0 0 1 88 40Z" fill="url(#scan)"/>
<path d="M176 104l80-60" stroke="#91edbb" stroke-width="2"/>
<path d="M8 22V6h16m304 0h16v16M8 186v16h16m304 0h16v-16" stroke="#91edbb" stroke-width="2"/>
<circle cx="225" cy="57" r="11" stroke="#91edbb"/><circle cx="225" cy="57" r="4" fill="#91edbb"/>
<circle cx="143" cy="151" r="3" fill="#91edbb"/><circle cx="112" cy="77" r="4" fill="#91edbb"/></g></svg>`,
poster:`<svg viewBox="0 0 360 140" fill="#151514">
<g transform="translate(3 12) skewX(-12)">
${repeat(3,i=>'<path transform="translate('+(i*83+32)+' 0)" d="M0 0h46l51 55-51 55H0l51-55Z"/>')}
</g><path d="M314 12h19l-22 110h-19zm29 0h10l-22 110h-10Z"/></svg>`
};
art.innerHTML=images[skin];
document.querySelector(".kicker").textContent={press:"校園生活誌　／　防詐專題",night:"SECURITY  /  校園防詐",poster:"CAMPUS　/　防詐行動"}[skin];
if(!Object.hasOwn(styles,new URLSearchParams(location.search).get("style")))return;
const panel=document.createElement("aside");panel.className="study";panel.setAttribute("aria-label","風格預覽");
for(const [key,text] of Object.entries({...styles,original:"原版"})){
 const a=document.createElement("a");a.textContent=text;
 a.href="/?style="+key;
 if(key===skin)a.setAttribute("aria-current","true");
 a.onclick=()=>{a.href=a.pathname+a.search+location.hash};
 panel.append(a);
}
document.body.append(panel);
})();

