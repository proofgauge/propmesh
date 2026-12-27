const fs=require('fs'),vm=require('vm'),assert=require('assert');
const src=fs.readFileSync('回答.html','utf-8').split('<script>')[1].split('</script>')[0];
const d={},inputs=[],calls=[];
function el(){
 return {style:{},focus(){},append(){},getContext(){return {clearRect(){},drawImage(pic,x,y){calls.push(pic.src+'_'+y)}}}};
}
const document={getElementById(k){return d[k]||(d[k]=el())},createElement(t){let e=el();if(t==='input')inputs.push(e);return e}};
const ctx=vm.createContext({document, Image:class{ set src(s){this.file=s;this.onload()}get src(){return this.file} }, window:{scrollTo(){}}});
vm.runInContext(src,ctx);
assert(d.next.disabled);
for(const p of [0,1]){
 for(let i=0;i<100;i++){
   d.answer.value=(i<81||p)?'a':'';
   d.answer.oninput();
   d.rating.value='11';d.rating.oninput();assert(d.next.disabled);
   d.rating.value=p?'8':'6';d.rating.oninput();
   if(i<99)d.next.onclick();
 }
 assert.equal(new Set(calls.slice(p*100,(p+1)*100)).size,100);
 assert(!d.show.hidden&&!d.show.disabled);
 if(!p)assert.equal(inputs.length,0);
 d.show.onclick();
}
assert.equal(inputs.length,200);
assert.equal(inputs.filter(e=>e.disabled).length,19);
const a=inputs.filter((e,n)=>n%2===0&&!e.disabled);
a.slice(0,80).forEach(e=>{e.checked=true;e.onchange()});
assert(d.score.textContent.includes('80.0% 8割以下'));
a[80].checked=true;a[80].onchange();
assert(d.score.textContent.includes('81.0% 8割を超えました'));
assert(d.score.textContent.includes('総平均7.000')&&d.score.textContent.includes('平均7点超 ×'));
vm.runInContext('ratings[1].fill("9");score()',ctx);
assert(d.score.textContent.includes('平均7点超 ○')&&d.score.textContent.includes('全問一致 ×'));
console.log('Two independent orders, all tiles, empty responses, 80/81 and strict >7 thresholds OK');
