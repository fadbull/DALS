const M=require(require('path').join(__dirname, '../dashboard/mtf_ema.js'));
const assert=require('assert');
console.assert=(c,...m)=>assert.ok(c,m.join(' '));
const eq=(a,b)=>Math.abs(a-b)<1e-3;
const e=M.ema([1,2,3],2); console.assert(eq(e[1],1.667)&&eq(e[2],2.556),'ema',e);
// 5m чарт (12 баров = 1 час), 1ч линия len 2
const c5=[],h1=[]; for(let i=0;i<36;i++) c5.push({time:i*300,open:i,high:i,low:i,close:100+i});
for(let k=0;k<3;k++) h1.push({time:k*3600,open:0,high:0,low:0,close:100+12*k+11});
const s=M.series({'5':c5,'60':h1},'5',{tf:'60',len:2});
console.assert(s.slice(0,12).every(v=>v===null),'j=0 null');
const E=M.ema(h1.map(x=>x.close),2), a=2/3;
console.assert(eq(s[12],a*c5[12].close+(1-a)*E[0]),'htf live',s[12]);
console.assert(eq(s[35],a*c5[35].close+(1-a)*E[1]),'htf live2');
// без lookahead: меняем закрытие последнего HTF-бара — значения внутри него не меняются
const h1b=JSON.parse(JSON.stringify(h1)); h1b[2].close=9999;
const s2=M.series({'5':c5.map(x=>({...x})),'60':h1b},'5',{tf:'60',len:2});
console.assert(s2.slice(24).every((v,i)=>eq(v,s[24+i])),'lookahead');
// LTF: 1ч чарт, линия 5м
const s3=M.series({'60':h1,'5':c5},'60',{tf:'5',len:3});
const E5=M.ema(c5.map(x=>x.close),3); console.assert(eq(s3[0],E5[11])&&eq(s3[2],E5[35]),'ltf',s3);
// пустое
console.assert(M.series({'5':c5},'5',{tf:'60',len:2}).every(v=>v===null),'no data');
console.log('mtf_ema node checks done');
