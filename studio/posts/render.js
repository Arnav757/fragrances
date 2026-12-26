// Static 1080x1350 posts. Usage: node studio/posts/render.js [id...]   Photos come from studio/work (not in git).
const {chromium}=require('playwright'),fs=require('fs'),path=require('path');
const D=__dirname,W=path.join(D,'../work');const P=JSON.parse(fs.readFileSync(D+'/posts.json'));
const b=(f,m)=>`data:${m};base64,${fs.readFileSync(f).toString('base64')}`;
const img=p=>b(path.join(W,p.img),'image/jpeg');
const css=[400,500,700].map(w=>`@font-face{font-family:Rb;font-weight:${w};src:url(${b(`${D}/fonts/roboto-${w}.woff2`,'font/woff2')})}`).join('')+
`*{margin:0;box-sizing:border-box}body{width:1080px;height:1350px;background:#000;overflow:hidden;position:relative}
.ph{position:absolute;inset:0;background-size:cover;filter:grayscale(1) contrast(1.15) brightness(1.02)}
.sh{position:absolute;inset:0;background:linear-gradient(180deg,rgba(0,0,0,.5) 0%,rgba(0,0,0,.05) 16%,rgba(0,0,0,.05) 35%,rgba(0,0,0,.74) 78%)}
.tint{position:absolute;inset:0;background:#e9e4d8;mix-blend-mode:multiply}
.r{position:absolute;background:rgba(178,10,18,.58)}
.t{position:absolute;font-family:Anton;color:#fff;line-height:1.13;letter-spacing:-.012em;white-space:nowrap}
.g{position:absolute;inset:0;opacity:.16;mix-blend-mode:overlay}
.s{position:absolute;right:60px;top:52px;font:700 22px Inter;letter-spacing:.34em;color:#fff}
.c{position:absolute;left:0;right:0;top:50%;transform:translateY(-50%);background:#fff;padding:24px 24px 34px}
.v{position:relative;height:581px;border-radius:26px;overflow:hidden;background-size:cover}
.bar{position:absolute;left:0;right:0;bottom:0;height:8px;background:rgba(255,255,255,.45)}.bar i{display:block;height:100%;background:#e5131a}
.tm{position:absolute;right:20px;bottom:26px;background:rgba(0,0,0,.82);color:#fff;font:500 30px Rb;padding:7px 12px;border-radius:9px}
.row{display:flex;gap:26px;padding:32px 16px 0;font-family:Rb;color:#0f0f0f}.av{flex:none;width:102px;height:102px;border-radius:50%;background:#0b0b0b;color:#fff;font:700 21px/102px Inter;text-align:center;letter-spacing:.1em}
h1{font:700 41px/1.24 Rb}.m{font:400 30px Rb;color:#606060;margin-top:14px}.d{margin-left:auto;font:700 40px/1 Rb;padding-top:6px}`;
const noise=`<svg class="g" width="1080" height="1350"><filter id="n"><feTurbulence type="fractalNoise" baseFrequency=".75" numOctaves="2"/><feColorMatrix type="saturate" values="0"/></filter><rect width="100%" height="100%" filter="url(#n)"/></svg>`;
const poster=p=>`<div class="ph" style="background-image:url(${img(p)});background-position:${p.pos};transform:scale(${p.zoom});transform-origin:${p.pos}"></div><div class="tint"></div><div class="sh"></div>${p.red.map(r=>`<div class="r" style="left:${r[0]}px;top:${r[1]}px;width:${r[2]}px;height:${r[3]}px"></div>`).join('')}${noise}<div class="s">FORMA</div><div class="t" style="left:${p.at[0]}px;bottom:62px;font-size:${p.at[2]}px">${p.text.join('<br>')}</div>`;
const card=p=>`<div class="c"><div class="v" style="background-image:url(${img(p)});background-position:${p.pos}"><div class="tm">${p.time}</div><div class="bar"><i style="width:${p.prog}%"></i></div></div><div class="row"><div class="av">FORMA</div><div><h1>${p.title}</h1><div class="m">FORMA · ${p.meta}</div></div><div class="d">⋮</div></div></div>`;
(async()=>{const br=await chromium.launch(),pg=await br.newPage({viewport:{width:1080,height:1350}});const only=process.argv.slice(2);fs.mkdirSync(D+'/out',{recursive:true});
for(const [k,f] of [['poster',poster],['card',card]])for(const p of P[k]){if(only.length&&!only.includes(p.id))continue;
await pg.setContent(`<style>${css}</style>${f(p)}`);await pg.evaluate(()=>document.fonts.ready);
const over=await pg.evaluate(()=>[...document.querySelectorAll('.t')].map(e=>Math.round(e.getBoundingClientRect().right)));
await pg.screenshot({path:`${D}/out/${p.id}.png`});console.log(p.id,over.join())}
await br.close()})();
