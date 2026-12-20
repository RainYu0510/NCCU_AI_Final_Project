import React from 'react'
import {createRoot} from 'react-dom/client'
import pages,{notes} from '/slides/first-check/index.tsx'
let current=0, speaker=false
const root=createRoot(document.getElementById('slides'))
function draw(){
 root.render(pages.map((Page,i)=>React.createElement('article',{key:i,className:current===i?'active':''},React.createElement(Page))))
 document.querySelector('aside').textContent=speaker?notes[current]:''
 document.documentElement.style.setProperty('--zoom',Math.min(innerWidth/1920,innerHeight/(speaker?1480:1080)))
}
window.onresize=draw
window.onkeydown=e=>{
 if(['ArrowRight','PageDown',' '].includes(e.key))current=Math.min(current+1,pages.length-1)
 if(['ArrowLeft','PageUp'].includes(e.key))current=Math.max(0,current-1)
 if(e.key.toLowerCase()==='n')speaker=!speaker
 if(e.key==='Home')current=0
 draw()
}
draw()
