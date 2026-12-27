const fs=require('fs'),vm=require('vm'),assert=require('assert');
const src=fs.readFileSync('回答.html','utf-8').split('<script>')[1].split('</script>')[0];
const d={},inputs=[],calls=[];
function el(){
 return {style:{},focus(){},append(){},getContext(){return {drawImage(...args){calls.push(args)}}}};
}
const document={getElementById(k){return d[k]||(d[k]=el())},createElement(t){let e=el();if(t==='input')inputs.push(e);return e},createTextNode(t){return t},querySelectorAll(){return inputs.filter(x=>x.checked)}};
const ctx=vm.createContext({document, Image:class{}, window:{scrollTo(){}}});
vm.runInContext(src,ctx);
vm.runInContext('picture.onload()',ctx);
for(let i=0;i<40;i++){
 d.answer.value=i<33?'a':'';
 d.answer.oninput();
 if(i<39)d.next.onclick();
}
assert.equal(new Set(calls.map(c=>c[1]+'_'+c[2])).size,40);
assert(!d.show.hidden);d.show.onclick();assert.equal(inputs.filter(x=>x.disabled).length,7);assert.equal(inputs.length,40);
inputs.filter(x=>!x.disabled).slice(0,32).forEach(e=>{e.checked=true;e.onchange()});
assert(d.score.textContent.includes('80.0%')&&d.score.textContent.includes('8割以下'));
let extra=inputs.filter(x=>!x.disabled)[32];extra.checked=true;extra.onchange();
assert(d.score.textContent.includes('82.5%')&&d.score.textContent.includes('8割を超えました'));
console.log('40 unique tiles and 32/33 scoring threshold OK');
