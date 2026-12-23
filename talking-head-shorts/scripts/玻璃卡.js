// 画玻璃卡（半透明玻璃卡）。
// 用法：node 玻璃卡.js 卡.json 输出文件夹
// 卡.json：{"底":"一帧.png","卡":[{"x":60,"y":170,"w":600,"h":150,"字":"效率人士","英":"PRODUCTIVITY","图标":"car","倾":10}, {"x":..,"图":"某.png","媒体":true}]}
// 出：全.png（底帧加全部卡，玻璃后面的模糊是真的照着底帧算的）、卡N.png（只有第 N 张卡、背景透明，取它的透明度用）。
const path=require('path'),fs=require('fs');const puppeteer=require(path.join(__dirname,'..','node_modules','puppeteer-core'));
const IC={car:'<circle cx="32" cy="32" r="24"/><circle cx="32" cy="32" r="6"/><path d="M8 30h18M38 30h18M32 38v18"/>',
pan:'<ellipse cx="26" cy="34" rx="20" ry="9"/><path d="M6 34c0 10 9 16 20 16s20-6 20-16M46 32l14-6"/><path d="M20 18c0-4 4-4 4-8M30 18c0-4 4-4 4-8"/>',
train:'<rect x="14" y="8" width="36" height="38" rx="8"/><path d="M14 30h36M22 40h2M40 40h2M20 56l6-10M44 56l-6-10"/>',
music:'<path d="M24 46V14l28-6v32"/><circle cx="18" cy="46" r="7"/><circle cx="46" cy="40" r="7"/>',
wave:'<path d="M6 32h6l5-14 7 28 7-36 7 40 6-24 5 12h9"/>',spark:'<path d="M32 6l6 20 20 6-20 6-6 20-6-20-20-6 20-6z"/>',
layers:'<path d="M32 8l24 12-24 12L8 20z"/><path d="M8 32l24 12 24-12M8 44l24 12 24-12"/>',book:'<path d="M10 12h18a6 6 0 016 6v36a5 5 0 00-5-5H10zM54 12H36a6 6 0 00-6 6v36a5 5 0 015-5h19z"/>',
clock:'<circle cx="32" cy="32" r="24"/><path d="M32 18v15l10 6"/>',mic:'<rect x="24" y="8" width="16" height="30" rx="8"/><path d="M14 30a18 18 0 0036 0M32 48v10M22 58h20"/>',
pen:'<path d="M42 10l12 12-30 30H12V40z"/><path d="M36 16l12 12"/>',heart:'<path d="M32 54S8 40 8 24a12 12 0 0124-4 12 12 0 0124 4c0 16-24 30-24 30z"/>'};
(async()=>{const S=JSON.parse(fs.readFileSync(process.argv[2]));const O=process.argv[3];
const card=(c,i)=>c.媒体?`<div id="c${i}" class="g m" style="left:${c.x}px;top:${c.y}px;width:${c.w}px;height:${c.h}px;transform:perspective(1400px) rotateY(${c.倾||10}deg)"><img src="file://${c.图}"></div>`
:`<div id="c${i}" class="g" style="left:${c.x}px;top:${c.y}px;width:${c.w}px;height:${c.h}px;transform:perspective(1400px) rotateY(${c.倾||10}deg)">${c.图标?`<svg viewBox="0 0 64 64">${IC[c.图标]}</svg>`:''}<div><div class="zh" style="font-size:${c.字号||48}px">${c.字}</div><div class="en">${c.英||''}</div></div></div>`;
const html=`<!doctype html><html><head><meta charset="utf-8"><style>*{margin:0;box-sizing:border-box}body{width:1080px;height:1920px;position:relative;background:transparent;font-family:"PingFang SC"}
#bg{position:absolute;left:0;top:0;width:1080px;height:1920px}
.g{position:absolute;border-radius:24px;background:linear-gradient(135deg,rgba(28,34,58,.66),rgba(14,18,34,.54));backdrop-filter:blur(18px) saturate(1.25);-webkit-backdrop-filter:blur(18px) saturate(1.25);border:1.5px solid rgba(255,255,255,.38);box-shadow:inset 0 3px 0 rgba(233,196,120,.95),0 24px 50px rgba(0,0,0,.30);display:flex;align-items:center;gap:24px;padding:0 32px;color:#fff}
.g svg{width:62px;height:62px;flex:none;stroke:#e9c478;fill:none;stroke-width:3.4;stroke-linecap:round;stroke-linejoin:round}
.zh{font-weight:700;letter-spacing:2px;line-height:1.15}.en{font:600 21px 'Avenir Next';letter-spacing:4px;color:#e9c478;margin-top:8px}
.m{padding:18px;justify-content:center}   /* 照片也放在同一种深色玻璃框里（12-18：浅色框贴着白墙看不出来，照片像飘着） */.m img{max-width:100%;max-height:100%;border-radius:18px;filter:drop-shadow(0 10px 18px rgba(0,0,0,.25))}
</style></head><body><img id="bg" src="file://${S.底}">${S.卡.map(card).join('')}</body></html>`;
fs.writeFileSync(O+'/卡.html',html);
const b=await puppeteer.launch({executablePath:process.env.CHROME_PATH||'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',args:['--allow-file-access-from-files']});
const p=await b.newPage();await p.setViewport({width:1080,height:1920});await p.goto('file://'+O+'/卡.html');
await p.evaluate(()=>Promise.all([...document.images].map(i=>i.complete?1:new Promise(r=>{i.onload=i.onerror=r}))));await new Promise(r=>setTimeout(r,300));
await p.screenshot({path:O+'/全.png'});
await p.evaluate(()=>{document.getElementById('bg').style.display='none'});
for(let i=0;i<S.卡.length;i++){await p.evaluate(i=>{document.querySelectorAll('.g').forEach((e,j)=>e.style.visibility=j===i?'visible':'hidden')},i);
  await p.screenshot({path:O+'/卡'+i+'.png',omitBackground:true});}
await b.close();})();
