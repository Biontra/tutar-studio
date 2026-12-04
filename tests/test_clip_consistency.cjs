const fs=require('node:fs');
const vm=require('node:vm');
const assert=require('node:assert/strict');
const path=require('node:path');
const f=fs.readFileSync(path.join(__dirname,'../studio/index.html'),'utf8');
const start=f.indexOf('const hairStyleInEvidence');
const end=f.indexOf('function videoEvent');
assert.ok(start>=0 && end>start);
const test=new vm.Script(f.slice(start,end)+`
const change = {durum:'degisti', kanit:'Sol: yeşil çizgili. Sağ: turuncu çizgili.'};
const swapped = {durum:'degisti', kanit:'Sol: turuncu çizgili. Sağ: yeşil çizgili.'};
const noChange={durum:'korundu',kanit:'İkisi de yeşil çizgili.'};
const invalid={durum:'degisti',kanit:'Sol: saç. Sağ: kolye.'};
[
  confirmClipChange('kiyafet',change,swapped).durum,
  confirmClipChange('kiyafet',change,change).durum,
  confirmClipChange('kiyafet',change,noChange).durum,
  confirmClipChange('kiyafet',change,null).durum,
  confirmClipChange('kiyafet',noChange,change).durum,
  clipObservation('aksesuar',invalid).durum,
].join();
`);
assert.equal(test.runInNewContext(),'degisti,kanit_yetersiz,kanit_yetersiz,kanit_yetersiz,korundu,kanit_yetersiz');
console.log('6 clip consistency checks passed');
