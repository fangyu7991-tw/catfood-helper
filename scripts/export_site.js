// 匯出網站合併成分前的 PR/NUT 清單，給 merge_nut.py 用：node scripts/export_site.js <輸出.json>
const {chromium}=require('playwright'),fs=require('fs'),path=require('path'),os=require('os');
(async()=>{
 const h=fs.readFileSync(path.join(__dirname,'../public/index.html'),'utf8'),k='// NUTGEN:BEGIN';
 if(h.split(k).length!==2)throw Error('找不到 NUTGEN 區塊');
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'site-')),f=path.join(dir,'x.html');
 fs.writeFileSync(f,h.replace(k,()=>'window.__S=JSON.stringify({PR,NUT});\n'+k));
 const b=await chromium.launch(),p=await b.newPage();
 await p.route(u=>!u.href.startsWith('file'),r=>r.abort());
 await p.goto('file://'+f);
 fs.writeFileSync(process.argv[2],await p.evaluate(()=>window.__S));
 await b.close();fs.rmSync(dir,{recursive:true});
})().catch(e=>{console.error(e);process.exit(1)});
