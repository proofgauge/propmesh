/* Run the actual offline player logic against its archived films and data. */
const vm=require('node:vm')
const {execFileSync}=require('node:child_process')
const assert=require('node:assert/strict')
const path='preview/sound-spotting-v1.zip'
const list=execFileSync("unzip",["-Z1",path],{encoding:"utf8"}).split("\n")
const html=execFileSync("unzip",["-p",path,"index.html"],{encoding:"utf8"})
class El{
 constructor(){this.currentTime=0;this.dataset={};this.children=[];this.style={};this.paused=true}
 setAttribute(k,v){this[k]=v}
 append(x){this.children.push(x)}
 replaceChildren(){this.children=[]}
 getContext(){return {clearRect(){},fillRect(){}}}
 pause(){this.paused=true}
 play(){this.paused=false}
}
const els={}
for(const id of html.matchAll(/id="([^"]+)"/g))els[id[1]]=new El()
const ctx=vm.createContext({document:{getElementById:id=>els[id],createElement:()=>new El()}})
vm.runInContext(html.split('<script>')[1].split('</script>')[0],ctx)
let rows=0
assert.equal(els.tabs.children.length,4)
for(const t of els.tabs.children){
 t.onclick()
 for(const a of ['mp4','json','csv'])assert(list.includes(els[a].href))
 const cues=JSON.parse(execFileSync('unzip',['-p',path,els.json.href],{encoding:'utf8'})).cues
 assert.equal(cues.length,els.events.children.length)
 for(const [i,row] of els.events.children.entries()){
  row.onclick()
  const cue=cues[i]
  assert.equal(row.title,cue.sound)
  assert.equal(els.film.currentTime,cue.time_s-.28)
  assert.equal(els.film.paused,false)
  els.seek.oninput({target:{value:String(cue.time_s)}})
  assert.equal(row.dataset.current,'yes')
  rows++
 }
 els.seek.oninput({target:{value:1}})
 els.next.onclick()
 assert.equal(els.film.currentTime,25/24)
 els.back.onclick()
 assert.equal(els.film.currentTime,1)
 els.slow.onclick()
 assert.equal(els.film.playbackRate,.5)
 els.slow.onclick()
 assert.equal(els.film.playbackRate,1)
}
assert.equal(rows,24)
console.log('4 tabs, 24 cue seeks and 4 time controls passed')
