from shapes import ROOT,CAT
import json
labels=[r['label'] for r in CAT]
page="""<!doctype html>
<html lang="ja">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>道具を見分ける</title>
<style>
*{box-sizing:border-box}
body{margin:0;background:#ebe6db;color:#282821;font-family:system-ui,sans-serif;line-height:1.65}
main{max-width:1156px;margin:auto;padding:18px}
header,.row{display:flex;justify-content:space-between;align-items:center;gap:14px}
header{font-weight:700;letter-spacing:.05em}
figure{margin:1rem auto;width:min(100%,1120px)}
canvas{width:100%;display:block;background:#dedbd5}
input[type=text]{width:100%;font:inherit;padding:12px;background:#fffdf8;border:1px solid #987e64}
button{font:inherit;font-weight:600;background:#355649;color:white;padding:10px 16px;border:0;cursor:pointer}
button:disabled{opacity:.4;cursor:auto}button:hover{background:#1e4231}
button:focus-visible,input:focus-visible{outline:3px solid #bc5311}
#show{display:block;margin:1rem auto}h1{font-size:1.35rem}
label{display:block;margin:.5rem 0}ol{padding-left:2em}
li{padding:.25rem;border-bottom:1px solid #b8aa98;overflow-wrap:anywhere}
input[type=checkbox]{width:1.2rem;height:1.2rem;vertical-align:middle}
#score{position:sticky;top:0;color:white;background:#25483d;padding:.7rem}
</style>
<main>
<header><span>暮らしの道具</span><span id="num"></span></header>
<section id="test">
<h1><span id="pass"></span>　これは何に使う物ですか</h1>
<p>見た目から思いつく名前か用途を、書いてください。同じ道具の昼と灯の絵です。不明は空欄で進めます。</p>
<figure><canvas width="1120" height="390" id="tile" aria-label="道具の絵"></canvas></figure>
<label>名前や用途<input id="answer" type="text" maxlength="100" autocomplete="off"></label>
<label>近い画面で使える品質ですか　10点満点で
<input id="rating" type="number" min="0" max="10" step="1" required style="font-size:1.1em;width:5em;padding:.5em"></label>
<div class="row"><button id="prev">前へ</button><span id="status" aria-live="polite"></span><button id="next">次へ</button></div>
<button id="show" hidden style="display:none">この回を終える</button>
</section>
<section id="result" hidden>
<h1>答え合わせ</h1>
<p>空欄や違う物はそのままにし、用途か名前が合う番号だけにチェックを入れてください。産地・時代の違いと同じ意味の言い換えは問いません。2人とも100問正答、全体と各問の平均が7点を超えるかを表示します。</p>
<div id="score" aria-live="polite"></div><ol id="marks"></ol>
<button id="again">初めからやり直す</button>
</section>
<p>通信や自動保存は行いません。再読み込みで回答と点数は消えます。絵が出ないときは pair_01.jpg 〜 pair_20.jpg とこのファイルを同じフォルダに展開してください。</p>
</main>
<script>
const names=__LABELS__;
const $=id=>document.getElementById(id);
const answers=[0,1].map(()=>Array(names.length).fill(''));
const ratings=answers.map(row=>row.slice());
let pos=0,pass=0;
let lastImage;
function order(i=pos){return (i*(pass?37:17)+(pass?49:13))%names.length}
function valid(n){
 const r=ratings[pass][n];
 return r!==''&&Number.isInteger(+r)&&+r>=0&&+r<=10;
}
function refresh(){
 $('next').disabled=pos===names.length-1||!valid(order());
 $('show').hidden=pos!==names.length-1;
 $('show').style.display=$('show').hidden?'none':'block';
 $('show').disabled=!ratings[pass].every((_,i)=>valid(i));
 $('status').textContent=ratings[pass].filter((_,i)=>valid(i)).length+'件採点済み';
}
function draw(){
 const n=order();
 const pic=lastImage=new Image();
 $('tile').getContext('2d').clearRect(0,0,1120,390);
 pic.onload=()=>{if(lastImage===pic)$('tile').getContext('2d').drawImage(pic,0,390*(n%5),1120,390,0,0,1120,390)};
 pic.onerror=()=>{$('status').textContent='絵を読み込めません。ZIPを展開してください'};
 pic.src='pair_'+String(1+Math.floor(n/5)).padStart(2,'0')+'.jpg';
 $('pass').textContent=(pass+1)+'人目';
 $('num').textContent=(pos+1)+' / '+names.length;
 $('prev').disabled=!pos;
 $('answer').value=answers[pass][n];$('rating').value=ratings[pass][n];refresh();
}
$('answer').oninput=()=>{answers[pass][order()]=$('answer').value};
$('rating').oninput=()=>{ratings[pass][order()]=$('rating').value;refresh()};
$('next').onclick=()=>{if(!$('next').disabled){pos++;draw();$('answer').focus()}};
$('prev').onclick=()=>{if(pos){pos--;draw()}};
$('rating').onkeydown=e=>{if(e.key==='Enter'&&!e.isComposing)$('next').onclick()};
const marks=[[],[]];
function score(){
 const hits=marks.map(row=>row.filter(box=>box.checked).length);
 const mean=ratings.map(row=>row.reduce((a,r)=>a+Number(r),0)/row.length);
 const together=(mean[0]+mean[1])/2;
 const low=names.filter((name,i)=>(+ratings[0][i]+ +ratings[1][i])/2<=7);
 $('score').textContent=hits.map((n,i)=>(i+1)+'人目 '+n+'/'+names.length+' '+(100*n/names.length).toFixed(1)+'% '+(n>.8*names.length?'8割を超えました':'8割以下')+' 平均'+mean[i].toFixed(2)).join(' ／ ')+
 '　総平均'+together.toFixed(3)+'　全問一致 '+(hits.every(n=>n===names.length)?'○':'×')+'　平均7点超 '+(together>7?'○':'×')+'　2人平均7点以下 '+(low.join('、')||'なし');
}
$('show').onclick=()=>{
 if($('show').disabled)return;
 if(pass===0){
   pass=1;pos=0;draw();
   $('status').textContent='答えを見せずに2人目に交代してください';return;
 }
 $('test').hidden=true;$('result').hidden=false;
 names.forEach((name,i)=>{
   const row=document.createElement('li');
   row.append(name+'　平均 '+((+ratings[0][i]+ +ratings[1][i])/2).toFixed(1));
   for(let p=0;p<2;p++){
    const label=document.createElement('label'),check=document.createElement('input');
    check.type='checkbox';check.disabled=!answers[p][i].trim();check.onchange=score;
    marks[p].push(check);
    label.append(check,(p+1)+'人目 '+(answers[p][i].trim()||'無回答')+'　'+ratings[p][i]+' 点');row.append(label);
   }
   $('marks').append(row);
 });
 score();window.scrollTo(0,0);
};
$('again').onclick=()=>location.reload();
draw();
</script>
</html>
"""
(ROOT/'回答.html').write_text(page.replace('__LABELS__',json.dumps(labels,ensure_ascii=False)))
