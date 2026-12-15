const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1080,height:1080}});
p.on('pageerror',e=>console.log('ERR',e.message));await p.goto('file://'+__dirname+'/pfp.html');await (await p.$('canvas')).screenshot({path:__dirname+'/pfp.png'});await b.close();})();
