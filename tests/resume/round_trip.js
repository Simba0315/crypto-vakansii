// Our own page read back: every resume read from the test sets is put on the sheet (asText of assets/resume.js, standard headings) and read again.
global.window=global; const [,,repo,show]=process.argv, fs=require('fs'); const root=require('path').resolve(repo||'.'), T=require(root+'/assets/tools.js');
const src=fs.readFileSync(root+'/assets/resume.js','utf8');
const SEC={summary:'Summary',exp:'Experience',proj:'Projects',edu:'Education',cert:'Certifications',skills:'Skills',lang:'Languages',interests:'Interests',vol:'Volunteering',award:'Awards',course:'Courses',pub:'Publications',ref:'References'};
const m=src.match(/var SECNAME = \{([\s\S]*?)\};/); if(m){const o=eval('({'+m[1]+'})'); Object.assign(SEC,o);}
const from=src.indexOf('var asText = function (of, std) {'), to=src.indexOf('// the score on the site', from);
const LISTS=null; const has=x=>Object.keys(x).some(k=>String(x[k]||'').trim());
const ORDER=['summary','exp','proj','edu','cert','skills','lang','vol','award','course','pub','interests','ref'];
const mk=new Function('data','EXTRA','filledOf','orderOf','SECNAME','titleOf','linesOf',src.slice(src.indexOf('  var contactOf ='),src.indexOf('  var filledOf ='))+src.slice(from,to)+'; return asText;');
const EXTRA=['vol','award','course','pub','ref'];
const linesOf=t=>String(t||'').split('\n').map(x=>x.trim()).filter(Boolean);
const asText=mk(null,EXTRA,(k,d)=>(d[k]||[]).filter(has),()=>ORDER,SEC,(d,k)=>SEC[k],linesOf);
const fill=r=>{const d=Object.assign({name:'',title:'',email:'',phone:'',place:'',links:'',summary:'',skills:'',interests:''},r); for(const k of ['exp','edu','proj','cert','lang'].concat(EXTRA)) d[k]=(d[k]||[]); return d;};
let texts=[]; for(const f of fs.readdirSync(root+'/tests/resume').filter(f=>/^unseen\d*\.js$|^held-out.*\.js$|_in\.js$/.test(f))){const M=require(root+'/tests/resume/'+f); const A=Array.isArray(M)?M:Object.values(M); for(const x of A){const t=typeof x==='string'?x:x&&(x.text||x.input||x.raw||(Array.isArray(x)&&x[0])); if(typeof t==='string') texts.push([f,t]);}}
const N=x=>String(x||'').toLowerCase().replace(/[^\p{L}\p{N}]+/gu,' ').trim();
const flat=(r,k)=>['name','title','email','phone','place','links','summary','skills','interests'].includes(k)?N(r[k]):(r[k]||[]).map(x=>k==='exp'||k==='vol'?N(x.role)+'/'+N(x.org)+'/'+N(x.dates):N([x.what||x.name,x.org,x.dates||x.date,x.level].filter(Boolean).join(' '))).join(' ; ');
const bad={}, ex={}; let ok=0;
texts.forEach(([f,t],i)=>{const a=fill(T.parseResume(t)||{}); if(!a.name) return; const s=asText(a,true), b=fill(T.parseResume(s)||{}); let good=true;
 for(const k of ['name','title','email','phone','place','links','summary','skills','exp','edu','cert','lang','proj','vol','award','course','pub','interests']){const x=flat(a,k),y=flat(b,k); if(x!==y){good=false; bad[k]=(bad[k]||0)+1; (ex[k]=ex[k]||[]).push([f,i,x,y,s]);}}
 if(good) ok++;});
console.log('резюме',texts.length,'читаются обратно так же',ok,JSON.stringify(bad));
if(show) for(const k of show.split(',')) (ex[k]||[]).filter((_, i)=>i%Math.max(1,Math.floor(ex[k].length/9))===0).slice(0,9).forEach(x=>console.log(k,x[0],x[1],'\n   было ',x[2].slice(0,230),'\n   стало',x[3].slice(0,230)));
