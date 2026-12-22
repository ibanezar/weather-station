const {chromium}=require('playwright'),fs=require('fs');(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:2400,height:1400}});p.on('pageerror',e=>console.log(e));p.on('console',e=>console.log(e.text()));
await p.goto('http://localhost:8123/art.html');await p.waitForFunction(()=>document.title=='ok',{timeout:60000});
for(const id of await p.$$eval('canvas',c=>c.map(e=>e.id))){const d=await p.$eval('#'+id,c=>c.toDataURL('image/png'));fs.writeFileSync(id+'.png',Buffer.from(d.split(',')[1],'base64'))}await b.close()})()
