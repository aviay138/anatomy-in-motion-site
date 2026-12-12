/* מנוע "צעד אחר צעד" של חדר הלימוד. הנתונים: assets/learn-data.js */
const app=document.getElementById('app'),bar=document.getElementById('bar'),barIn=document.getElementById('barIn');
const store={get(k,d){try{const v=localStorage.getItem(k);return v?JSON.parse(v):d}catch(e){return d}},set(k,v){try{localStorage.setItem(k,JSON.stringify(v))}catch(e){}}};
let stats=store.get('ana-learn-stats',{ans:0,ok:0,best:0});
let known=new Set(store.get('ana-learn-known',[]));
let done=new Set(store.get('ana-learn-done',[]));
let pos=store.get('ana-learn-pos',{});
const saveStats=()=>store.set('ana-learn-stats',stats);
const shuffle=a=>{a=a.slice();for(let i=a.length-1;i>0;i--){const j=Math.random()*(i+1)|0;[a[i],a[j]]=[a[j],a[i]]}return a};
const esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const cardKey=c=>c.l+':'+c.f;
function setBar(h){if(!h){bar.hidden=true;barIn.innerHTML='';return}bar.hidden=false;barIn.innerHTML=h}
function topbar(title,meta){return `<div class="top"><button class="back" data-go="home">→ בית</button><div class="ttl">${title}</div><div class="meta">${meta||''}</div></div>`}
function tally(ok){stats.ans++;if(ok)stats.ok++;saveStats()}
const COL=l=>l?'t'+l:'ink';
/* yoga keeps id 11; the anatomy unit 11 is id 12 here and is shown as 11 */
const UL=l=>l===11?'יוגה':'יחידה '+(l===12?11:l);
const LORD=l=>l===11?13:l;
const artOf=l=>l===11?'yoga-tree.webp':l===12?'unit-11.svg':'unit-'+String(l).padStart(2,'0')+'.webp';
function chColor(c){return COL(c.l)}

/* ---------- HOME ---------- */
function home(){
  setBar('');
  const acc=stats.ans?Math.round(100*stats.ok/stats.ans)+'%':'–';
  app.innerHTML=`<div class="hero"><div class="tag">אנטומיה בתנועה · ${CH.length} פרקים</div>
  <h1>אנטומיה,<br>צעד אחר צעד</h1>
  <p>כל החומר בפתקים קצרים עם שאלות בדרך. אחר כך מתאמנים עד שזה יושב.</p></div>
  <div class="stats"><div><b>${CH.filter(c=>done.has(c.id)).length}/${CH.length}</b><span>פרקים</span></div><div><b>${stats.ans}</b><span>תשובות</span></div><div><b>${acc}</b><span>דיוק</span></div><div><b>${stats.best}</b><span>רצף שיא</span></div></div>
  <h2 class="hand big2">מסע הלימוד</h2>
  <p class="note" style="margin-top:0">עוברים לפי הסדר, או בוחרים פרק. כל פתק הוא רעיון אחד, ובכל כמה פתקים יש שאלה קטנה.</p>
  <div class="journey">${CH.map(c=>`<button data-go="learn/${c.id}" style="--c:var(--t${c.l})"><img src="assets/art/${artOf(c.l)}" alt=""><span><b>${c.l===11?'':(c.l===12?11:c.l)+'. '}${c.t}</b><small>${done.has(c.id)?'✓ הושלם':pos[c.id]?'ממשיכים מפתק '+(pos[c.id]+1):'עוד לא התחלתי'}</small></span></button>`).join('')}</div>
  <h2 class="hand big2">זירת האימון</h2>
  <div class="tiles">
   <button class="tile wide" data-go="play/exam"><span class="k">סימולציה</span><span class="n">מבחן קצר: 20 שאלות</span><span class="d">שאלות אמריקאיות מכל היחידות, עם הסבר אחרי כל תשובה.</span></button>
   <button class="tile" data-go="play/mix"><span class="k">אתגר</span><span class="n">מיקס מהיר</span><span class="d">12 שאלות סיווג ויישום. כמה ברצף?</span></button>
   <button class="tile" data-go="cards"><span class="k">שינון</span><span class="n">כרטיסיות</span><span class="d">${CARDS.length} מושגים עם הסבר ודוגמה</span></button>
   <button class="tile" data-go="matrix"><span class="k">טבלאות</span><span class="n">הסתר וגלה</span><span class="d">כל המושגים, במצב שינון</span></button>
   <button class="tile" data-go="play/life"><span class="k">יישום</span><span class="n">מהחיים</span><span class="d">מצבים מהגוף והתנועה: מה קורה כאן?</span></button>
   <button class="tile" data-go="order"><span class="k">רצפים</span><span class="n">סדר נכון</span><span class="d">מהראש לעקב, שלבי הליכה ועוד</span></button>
   ${GAMES.map(g=>`<button class="tile" data-go="play/g-${g.id}" style="border-top:4px solid var(--t${g.l})"><span class="k">סיווג · ${g.k}</span><span class="n">${g.t}</span><span class="d">${g.d}</span></button>`).join('')}
  </div>`;
}

/* ---------- LEARN ---------- */
const flowV=(items)=>`<div class="flow">${items.map((it,i)=>`${i?'<div class="arr">↓</div>':''}<div class="fb_"><b>${it[0]}</b>${it[1]?`<span>${it[1]}</span>`:''}</div>`).join('')}</div>`;
const chain=(xs,note)=>`<div class="chain">${xs.map((x,i)=>`${i?'<i>←</i>':''}<span>${x}</span>`).join('')}</div>${note?`<div class="loop">${note}</div>`:''}`;
const DG={};
function pinAll(a){return shuffle(a.map((t,i)=>({t,i})))}
function checkHTML(q,label){const qi=QB.indexOf(q);return `<div class="chk" data-qi="${qi}"><div class="chk-h">${label||'עצור ובדוק'}</div><p>${esc(q.q)}</p><div class="opts">${pinAll(q.a).map(o=>`<button class="opt" data-ci="${o.i}">${esc(o.t)}</button>`).join('')}</div><div class="chk-fb"></div></div>`}
let LS=null;
function buildSteps(c){
  const S=[],mine=c.l?QB.filter(q=>q.l===c.l&&q.s!==undefined):[];
  if(c.intro)S.push({k:'st',h:c.t,html:c.intro});
  c.st.forEach((s,i)=>{
    const sum=s.h==='בקצרה';
    s.parts.forEach((p,j)=>{
      S.push({k:'st',si:i,h:s.h,sum,html:(j===0&&s.d&&DG[s.d]?`<div class="diag">${DG[s.d]()}</div>`:'')+p,part:s.parts.length>1?`${j+1}/${s.parts.length}`:''});
      /* a question comes right after the slide that explains it */
      mine.filter(q=>q.s===i&&q.p===j).forEach(q=>S.push({k:'chk',q,label:`שאלה על: ${q.h}`}));
    });
  });
  if(c.l){shuffle(mine).slice(0,3).forEach(q=>S.push({k:'chk',q,label:`חזרה בסוף היחידה, על: ${q.h}`}));
    shuffle(LIFE.filter(x=>x.l===c.l)).slice(0,2).forEach(x=>{const q={q:x.s,a:x.a,e:x.e,l:-1};QB.push(q);S.push({k:'chk',q,label:'חזרה בסוף היחידה, מהחיים'})})}
  S.push({k:'end'});return S;
}
function learn(id){
  const ci=CH.findIndex(c=>c.id===id);if(ci<0)return home();
  if(!LS||LS.id!==id){const c=CH[ci];LS={id,ci,c,steps:buildSteps(c),i:Math.min(pos[id]||0,999),right:0,tried:0};if(LS.i>=LS.steps.length-1)LS.i=0}
  drawStep();
}
function drawStep(){
  const {c,ci,steps,i}=LS,s=steps[i],tc=chColor(c),n=steps.length;
  pos[c.id]=i;store.set('ana-learn-pos',pos);
  let body='';
  if(s.k==='st')body=`<section class="st bite ${s.sum?'sum':''}"><div class="tape"></div>${s.part?`<span class="part">${s.part}</span>`:''}<h2 class="hand">${s.h}</h2>${s.html}</section>`;
  else if(s.k==='chk')body=checkHTML(s.q,s.label);
  else{const nx=CH[ci+1];body=`<section class="st bite endc"><div class="tape"></div><div class="big">🎉</div><h2 class="hand">סיימת את הפרק!</h2>${LS.tried?`<p>ענית נכון על <b>${LS.right}</b> מתוך <b>${LS.tried}</b> שאלות בפרק.</p>`:''}${nx?`<p class="note">הפרק הבא: <b>${nx.t}</b></p>`:'<p>עברת את כל המסע. עכשיו לסימולציה!</p>'}</section>`;
    done.add(c.id);store.set('ana-learn-done',[...done]);
    try{const d=new Date(),k=`${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')}`,all=JSON.parse(localStorage.getItem('days')||'{}');all[k]=[...new Set([...(all[k]||[]),'j'+c.id])];localStorage.setItem('days',JSON.stringify(all))}catch(e){}}
  app.innerHTML=`<div class="chap" style="--tc:var(--${tc})">`+topbar(`${UL(c.l)} · ${LES[c.l]}`,`${i+1}/${n}`)+
   `<div class="segs">${steps.map((x,j)=>`<i class="${j<i?'on':j===i?'cur':''} ${x.k==='chk'?'q':''}"></i>`).join('')}</div>${body}</div>`;
  const last=i===n-1,nx=CH[ci+1];
  setBar(`<button class="btn" data-lprev="1" ${i===0?'disabled':''}>→ הקודם</button>`+(last?(nx?`<button class="btn pri" data-go="learn/${nx.id}">לפרק הבא ←</button>`:`<button class="btn pri" data-go="play/exam">לסימולציה ←</button>`):`<button class="btn pri" data-lnext2="1">${s.k==='chk'?'הבא ←':'המשך ←'}</button>`));
  window.scrollTo(0,0);
}

/* ---------- MC ENGINE ---------- */
function mkGame(g,o){return{tag:g.t+' · '+g.k,p:o.s,opts:g.cats.map((t,i)=>({k:i,txt:t})),ok:o.c,e:o.w,l:g.l}}
function mkLife(o){return{tag:'מהחיים · '+UL(o.l),p:o.s,opts:shuffle(o.a.map((t,i)=>({k:i,txt:t}))),ok:0,e:o.e,l:o.l}}
function mkQB(o){return{tag:UL(o.l)+' · '+LES[o.l],p:o.q,opts:shuffle(o.a.map((t,i)=>({k:i,txt:t}))),ok:0,e:o.e,l:o.l}}
const KIND={mix:'מיקס מהיר',life:'מהחיים',exam:'מבחן קצר'};
GAMES.forEach(g=>KIND['g-'+g.id]=g.t);
function gen(k){
  if(k.startsWith('g-')){const g=GAMES.find(x=>'g-'+x.id===k);return shuffle(g.items).slice(0,10).map(o=>mkGame(g,o))}
  if(k==='life')return shuffle(LIFE).slice(0,10).map(mkLife);
  if(k==='exam'){const base=QB.filter(q=>q.l>0);const per=Object.keys(LES).map(Number).flatMap(l=>shuffle(base.filter(q=>q.l===l)).slice(0,2));return shuffle(per).slice(0,20).map(mkQB)}
  const pool=GAMES.flatMap(g=>g.items.map(o=>mkGame(g,o)));
  return shuffle([...shuffle(pool).slice(0,8),...shuffle(LIFE).slice(0,4).map(mkLife)]);
}
let R=null;
function play(k){R={k,qs:gen(k),i:0,score:0,streak:0,top:0,answered:false};drawQ()}
function drawQ(){
  if(R.i>=R.qs.length)return endRound();
  const q=R.qs[R.i];R.answered=false;
  app.innerHTML=`<div style="--tc:var(--${COL(q.l)})">`+topbar(KIND[R.k],`${R.i+1}/${R.qs.length}`)+
   `<div class="prog"><i style="width:${100*R.i/R.qs.length}%"></i></div>
   <div class="card" id="qc" style="border-top:4px solid var(--${COL(q.l)})"><span class="tag">${esc(q.tag)}</span><p class="prompt">${esc(q.p)}</p>
   <div class="opts">${q.opts.map((o,j)=>`<button class="opt" data-o="${j}">${esc(o.txt)}</button>`).join('')}</div>
   <div id="fb"></div></div>
   <p class="streak">רצף: <b>${R.streak}</b> · ניקוד: <b>${R.score}</b></p></div>`;
  setBar(`<button class="btn pri" id="nx" disabled>הבא ←</button>`);
  window.scrollTo(0,0);
}
function answer(j){
  if(R.answered)return;R.answered=true;
  const q=R.qs[R.i],pick=q.opts[j],good=pick.k===q.ok;
  document.querySelectorAll('.opt').forEach((b,x)=>{b.disabled=true;if(q.opts[x].k===q.ok)b.classList.add('ok');else if(x===j)b.classList.add('no')});
  if(good){R.score++;R.streak++;R.top=Math.max(R.top,R.streak);if(R.streak>stats.best)stats.best=R.streak}else R.streak=0;
  tally(good);
  const right=q.opts.find(o=>o.k===q.ok).txt;
  const msg=good?(R.streak>=5?`נכון! רצף של ${R.streak} 🔥`:'נכון!'):`לא נכון. התשובה הנכונה: ${right}`;
  const fb=document.getElementById('fb');fb.innerHTML=`<div class="fb ${good?'ok':'no'}"><b>${esc(msg)}</b>${esc(q.e||'')}</div>`;
  document.querySelector('.streak').innerHTML=`רצף: <b>${R.streak}</b> · ניקוד: <b>${R.score}</b>`;
  const nx=document.getElementById('nx');nx.disabled=false;nx.textContent=R.i+1>=R.qs.length?'לתוצאות ←':'הבא ←';
  requestAnimationFrame(()=>fb.scrollIntoView({block:'nearest',behavior:'smooth'}));
}
function endRound(){
  const n=R.qs.length,p=Math.round(100*R.score/n);
  const line=p>=90?'שליטה מצוינת בחומר.':p>=70?'טוב מאוד. עוד סבב או שניים וזה יושב.':p>=50?'בדרך הנכונה. כדאי לחזור לכרטיסיות ולטבלאות.':'שווה לחזור לחלקים ולכרטיסיות, ואז לנסות שוב.';
  const extra=R.k==='exam'?`<p>הציון: <b>${R.score*5}</b> מתוך 100.</p>`:'';
  app.innerHTML=topbar(KIND[R.k])+`<div class="card end"><div class="big">${R.score}/${n}</div><p>${line}</p>${extra}<p>הרצף הכי ארוך בסבב: <b>${R.top}</b> · שיא כללי: <b>${stats.best}</b></p></div>`;
  setBar(`<button class="btn" data-go="home">לבית</button><button class="btn pri" data-again="1">סבב נוסף</button>`);
  window.scrollTo(0,0);
}

/* ---------- CARDS ---------- */
let C={les:0,onlyNew:false,deck:[],i:0,flip:false};
function cardsInit(){C.deck=shuffle(CARDS.filter(c=>(!C.les||c.l===C.les)&&(!C.onlyNew||!known.has(cardKey(c)))));C.i=0;C.flip=false;drawCard()}
function drawCard(){
  const chips=`<div class="chips">${[0,...Object.keys(LES).map(Number).sort((a,b)=>LORD(a)-LORD(b))].map(l=>`<button class="chip ${C.les===l?'on':''}" data-les="${l}">${l?UL(l):'הכל'}</button>`).join('')}<button class="chip ${C.onlyNew?'on':''}" data-onlynew="1">רק מה שעוד לא יודע</button></div>`;
  if(!C.deck.length||C.i>=C.deck.length){
    app.innerHTML=topbar('כרטיסיות',`${known.size}/${CARDS.length} יודע`)+chips+`<div class="card end"><div class="big">✓</div><p>${C.deck.length?'סיימת את החפיסה.':'אין כרטיסים בסינון הזה. כל הכבוד!'}</p></div>`;
    setBar(`<button class="btn" data-go="home">לבית</button><button class="btn pri" data-reshuffle="1">ערבב מחדש</button>`);return;
  }
  const c=C.deck[C.i],k=known.has(cardKey(c));
  const body=C.flip?`<div class="b">${esc(c.b)}</div>${c.x?`<div class="x"><b>דוגמה:</b> ${esc(c.x)}</div>`:''}`:`<div class="f">${esc(c.f)}</div><div class="hint">נסה להסביר לעצמך בקול, ואז הקש להפוך</div>`;
  app.innerHTML=topbar('כרטיסיות',`${C.i+1}/${C.deck.length}`)+chips+`<div class="card flash ${k?'known':''}" id="flash" style="border-top:4px solid var(--t${c.l})"><span class="lsn">${UL(c.l)} · ${LES[c.l]}</span>${body}</div><p class="note">״יודע״ שומר את הכרטיס כמשונן. ״עוד פעם״ מחזיר אותו לסוף החפיסה.</p>`;
  setBar(C.flip?`<button class="btn" data-again-card="1">עוד פעם ↺</button><button class="btn pri" data-know="1">יודע ✓</button>`:`<button class="btn pri" data-flip="1">הפוך כרטיס</button>`);
}

/* ---------- ORDER ---------- */
let O={deck:[],i:0,ans:[],pool:[],checked:false};
function orderInit(){O.deck=shuffle(ORDER);O.i=0;orderSet()}
function orderSet(){const s=O.deck[O.i];O.ans=[];let p;do{p=shuffle(s.i.map((_,j)=>j))}while(s.i.length>1&&p.every((v,j)=>v===j));O.pool=p;O.checked=false;orderDraw()}
function orderDraw(){
  const s=O.deck[O.i],good=O.ans.every((j,n)=>j===n);
  app.innerHTML=topbar('סדר נכון',`${O.i+1}/${O.deck.length}`)+`<div class="card"><span class="tag">הקש על הפריטים לפי הסדר</span><p class="prompt">${esc(s.h)}</p>
  <div class="seq">${O.ans.length?O.ans.map((j,n)=>`<button class="it ${O.checked?(j===n?'ok':'no'):''}" data-un="${n}" ${O.checked?'disabled':''}><span class="no_">${n+1}</span>${esc(s.i[j])}</button>`).join(''):'<div class="empty">התשובה שלך תיבנה כאן</div>'}</div>
  <div class="pool">${O.pool.map(j=>`<button class="it" data-in="${j}">${esc(s.i[j])}</button>`).join('')}</div>
  ${O.checked?`<div class="fb ${good?'ok':'no'}"><b>${good?'מושלם!':'הסדר הנכון:'}</b>${good?'':s.i.map((t,n)=>`${n+1}. ${esc(t)}`).join('<br>')+'<br>'}${esc(s.n)}</div>`:''}</div>`;
  setBar(O.checked?`<button class="btn" data-oretry="1">שוב</button><button class="btn pri" data-onext="1">הבא ←</button>`:`<button class="btn" data-oreset="1">איפוס</button><button class="btn pri" data-ocheck="1" ${O.pool.length?'disabled':''}>בדיקה</button>`);
}

/* ---------- TABLES ---------- */
let M={t:0,hide:true,rev:new Set()};
function matrixDraw(){
  const T=MX[M.t];
  app.innerHTML=`<div style="--tc:var(--t${T.l})">`+topbar('טבלאות לשינון',`${M.t+1}/${MX.length}`)+`<div class="chips">${MX.map((x,i)=>`<button class="chip ${M.t===i?'on':''}" data-mt="${i}">${x.t}</button>`).join('')}</div>
  <div class="chips"><button class="chip ${M.hide?'on':''}" data-mh="1">מצב שינון</button><button class="chip ${!M.hide?'on':''}" data-mh="0">הכל גלוי</button></div>
  <p class="note" style="margin-top:0">${M.hide?'נסה להיזכר בכל תא, ורק אז הקש עליו כדי לגלות.':'קרא שורה אחרי שורה.'}</p>
  <div class="mx2">${T.r.map((r,i)=>`<div class="mxr" style="border-inline-start:4px solid var(--t${T.l})"><h3>${esc(r[0])}</h3>${r.slice(1).map((v,j)=>{const key=i+':'+j,h=M.hide&&!M.rev.has(key);return `<button class="cellb ${h?'h':''}" data-cell="${key}"><small>${esc(T.h[j+1])}</small><span>${esc(v)}</span></button>`}).join('')}</div>`).join('')}</div></div>`;
  setBar(`<button class="btn" data-mreset="1">הסתר הכל</button><button class="btn pri" data-mnext="1">טבלה הבאה ←</button>`);
}

/* ---------- ROUTER ---------- */
function route(){
  const h=(location.hash||'#home').slice(1);
  if(h.startsWith('play/'))play(h.slice(5));
  else if(h.startsWith('learn/')){learn(h.split('/')[1]);return}
  else if(h==='cards')cardsInit();
  else if(h==='order')orderInit();
  else if(h==='matrix')matrixDraw();
  else home();
  window.scrollTo(0,0);
}
function go(h){if(location.hash==='#'+h)route();else location.hash=h}
window.addEventListener('hashchange',route);
document.addEventListener('click',e=>{
  const b=e.target.closest('button,#flash');if(!b)return;const d=b.dataset;
  if(d.go)return go(d.go);
  if(d.ci!==undefined){const box=b.closest('.chk');if(box.dataset.done)return;box.dataset.done=1;const q=QB[+box.dataset.qi],ok=+d.ci===0;
    box.querySelectorAll('.opt').forEach(o=>{o.disabled=true;if(+o.dataset.ci===0)o.classList.add('ok');else if(o===b)o.classList.add('no')});
    if(LS){LS.tried++;if(ok)LS.right++}tally(ok);const f=box.querySelector('.chk-fb');f.innerHTML=`<div class="fb ${ok?'ok':'no'}"><b>${ok?'נכון!':'לא נכון. התשובה הנכונה: '+esc(q.a[0])}</b>${esc(q.e)}</div>`;requestAnimationFrame(()=>f.scrollIntoView({block:'nearest',behavior:'smooth'}));return}
  if(d.lprev){if(LS.i>0){LS.i--;drawStep()}return}
  if(d.lnext2){if(LS.i<LS.steps.length-1){LS.i++;drawStep()}return}
  if(d.again)return play(R.k);
  if(d.o!==undefined)return answer(+d.o);
  if(b.id==='nx'){R.i++;return drawQ()}
  if(d.les!==undefined){C.les=+d.les;return cardsInit()}
  if(d.onlynew){C.onlyNew=!C.onlyNew;return cardsInit()}
  if(b.id==='flash'||d.flip){C.flip=!C.flip;return drawCard()}
  if(d.know){known.add(cardKey(C.deck[C.i]));store.set('ana-learn-known',[...known]);C.i++;C.flip=false;return drawCard()}
  if(d.againCard){C.deck.push(C.deck[C.i]);C.i++;C.flip=false;return drawCard()}
  if(d.reshuffle)return cardsInit();
  if(d.in!==undefined){const j=+d.in;O.pool=O.pool.filter(x=>x!==j);O.ans.push(j);return orderDraw()}
  if(d.un!==undefined){const j=O.ans.splice(+d.un,1)[0];O.pool.push(j);return orderDraw()}
  if(d.oreset){O.pool=O.pool.concat(O.ans);O.ans=[];return orderDraw()}
  if(d.ocheck){O.checked=true;tally(O.ans.every((j,n)=>j===n));return orderDraw()}
  if(d.oretry)return orderSet();
  if(d.onext){O.i=(O.i+1)%O.deck.length;orderSet();return window.scrollTo(0,0)}
  if(d.mt!==undefined){M.t=+d.mt;M.rev.clear();return matrixDraw()}
  if(d.mnext){M.t=(M.t+1)%MX.length;M.rev.clear();matrixDraw();return window.scrollTo(0,0)}
  if(d.mh!==undefined){M.hide=d.mh==='1';M.rev.clear();return matrixDraw()}
  if(d.cell){if(M.hide){M.rev.has(d.cell)?M.rev.delete(d.cell):M.rev.add(d.cell);b.classList.toggle('h',!M.rev.has(d.cell))}return}
  if(d.mreset){M.hide=true;M.rev.clear();return matrixDraw()}
});
route();

