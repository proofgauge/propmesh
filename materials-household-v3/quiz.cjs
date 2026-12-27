// Exercise the questionnaire with synthetic events. No observer data stored.
const fs=require('node:fs')
const assert=require('node:assert/strict')
const vm=require('node:vm')
const ui={}
function control(){
  return {children:[],style:{},classList:{remove(){},toggle(){}},pause(){},
    appendChild(child){this.children.push(child)},replaceChildren(){this.children=[]},
    add(x){this.appendChild(x)},reset(){},getBoundingClientRect(){return {left:0,top:0}}}
}
const document={
  getElementById(id){return ui[id]??=control()},createElement:control,querySelectorAll(){return []}
}
const code=fs.readFileSync('src/index.html','utf8').split('<script>')[1].split('</script>')[0]
const ctx=vm.createContext({document,Option:function(){},Image:function(){}})
for(const [,id] of fs.readFileSync('src/index.html','utf8').matchAll(/ id="([a-zA-Z]+)"/g))document.getElementById(id)
vm.runInContext(code,ctx)
const send=(word,score)=>{
 ui.word.value=word
 ui.rating.value=score
 ui.answer.onsubmit({preventDefault(){}})
}
ui.begin.onclick()
assert.ok(!ui.round.hidden)
for(const n of [0,1]){
 if(n)ui.next.onclick()
 const files=new Set()
 for(let k=0;k<12;k++){
    ui.photo.onclick({clientX:75,clientY:52})
    const key=ui.photo.src
    files.add(key)
    send('',8)
    assert.equal(key,ui.photo.src)
    assert.ok(ui.scores.hidden)
    send('test',n?2:6)
 }
 assert.equal(files.size,12)
 if(!n)assert.ok(!ui.switch.hidden && ui.scores.hidden)
}
assert.equal(ui.answers.children.length,12)
assert.ok(!ui.scores.hidden && ui.mean.textContent.includes('4.00'))
ui.album.onclick()
const media=vm.runInContext('items.flat().map(q=>q[0])',ctx)
assert.equal(new Set(media).size,33)
for(const row of ui.tabs.children)row.onclick()
if(process.argv.includes('--media'))for(const name of media)assert.ok(fs.existsSync('out/'+name),name)
ui.quiz.onclick()
assert.equal(ui.answers.children.length,0)
console.log('two rounds, 24 synthetic responses, average, gallery and reset OK')
