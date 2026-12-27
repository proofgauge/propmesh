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
main{max-width:860px;margin:auto;padding:18px}
header,.row{display:flex;justify-content:space-between;align-items:center;gap:14px}
header{font-weight:700;letter-spacing:.05em}
figure{margin:1rem auto;width:min(100%,625px)}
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
<h1>これは何に使う物ですか</h1>
<p>見た目から思いつく名前か用途を、ひとりで書いてください。分からないときは空欄のまま次に進めます。</p>
<figure><canvas width="488" height="338" id="tile" aria-label="道具の絵"></canvas></figure>
<label>名前や用途<input id="answer" type="text" maxlength="100" autocomplete="off"></label>
<div class="row"><button id="prev">前へ</button><span id="status" aria-live="polite"></span><button id="next">次へ</button></div>
<button id="show" hidden style="display:none">回答を終えて照合する</button>
</section>
<section id="result" hidden>
<h1>答え合わせ</h1>
<p>空欄や違う物はそのままにし、用途か名前が合う番号だけにチェックを入れてください。産地・時代の違いと同じ意味の言い換えは問いません。40問のうち33問以上で8割を超えます。</p>
<div id="score" aria-live="polite"></div><ol id="marks"></ol>
<button id="again">次の人に交代する</button>
</section>
<p>通信や自動保存は行いません。再読み込みで回答と点数は消えます。絵が出ないときは index.jpg とこのファイルを同じフォルダに展開してください。</p>
</main>
<script>
const names=__LABELS__;
const $=id=>document.getElementById(id);
let pos=0,answers=names.map(()=>"");
const order=names.map((_,i)=>(i*17+13)%names.length);
const picture=new Image();
function draw(){
 const n=order[pos];
 const ctx=$('tile').getContext('2d');
 ctx.drawImage(picture,8+496*(n%5),8+346*Math.floor(n/5),488,338,0,0,488,338);
 $('answer').value=answers[n];
 $('num').textContent=(pos+1)+' / '+names.length;
 $('prev').disabled=!pos;
 $('next').disabled=pos===names.length-1;
 if($('next').disabled){$('show').hidden=false;$('show').style.display='block'}
 $('status').textContent=answers.filter(s=>s.trim()).length+'件記入';
}
picture.onload=draw;
picture.src='index.jpg';
function go(step){
 pos=Math.max(0,Math.min(names.length-1,pos+step));
 draw();$('answer').focus();
}
$('answer').oninput=()=>{
 answers[order[pos]]=$('answer').value;
 $('status').textContent=answers.filter(s=>s.trim()).length+'件記入';
};
$('answer').onkeydown=e=>{if(e.key==='Enter'&&!e.isComposing)go(1)};
$('prev').onclick=()=>go(-1);
$('next').onclick=()=>go(1);
function score(){
 const ok=document.querySelectorAll('#marks input:checked').length;
 $('score').textContent=ok+' / '+names.length+'　'+(100*ok/names.length).toFixed(1)+'%　'+(ok>names.length*.8?'8割を超えました':'8割以下');
}
$('show').onclick=()=>{
 $('test').hidden=true;$('result').hidden=false;
 names.forEach((name,i)=>{
   const row=document.createElement('li'),label=document.createElement('label'),check=document.createElement('input');
   check.type='checkbox';check.disabled=!answers[i].trim();check.onchange=score;
   label.append(check,document.createTextNode(' '+name+'　回答「'+(answers[i].trim()||'無回答')+'」'));
   row.append(label);$('marks').append(row);
 });
 score();window.scrollTo(0,0);
};
$('again').onclick=()=>location.reload();
</script>
</html>
"""
(ROOT/'回答.html').write_text(page.replace('__LABELS__',json.dumps(labels,ensure_ascii=False)))
