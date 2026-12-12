/* מנוע התרגול, לפי זה של חדר הלימוד (aviay138/ktiva-madait, assets/quiz.js).
   קישור עמוק: #p=3&mode=exam&n=20&d=2&go=1 */
(function(){
  const C=window.QUIZ;if(!C)return;
  const $=id=>document.getElementById(id);
  const esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
  const store={get(k,d){try{const v=localStorage.getItem(k);return v?JSON.parse(v):d}catch(e){return d}},set(k,v){try{localStorage.setItem(k,JSON.stringify(v))}catch(e){}}};
  const WK=C.wrongKey||(C.key+'-wrong-v1'),SK=C.settingsKey||(C.key+'-settings-v2');
  const PW=C.partWord||'חלק',PARTS=C.parts,KINDS=C.kinds||null;
  /* display names for ids that must not read "PW id" (yoga keeps id 11; anatomy unit 11 has id 12) */
  const LAB=k=>(C.labels&&C.labels[k])||PW+' '+k;
  const COUNTS=C.counts||[10,20,40,'all'];
  const SEC=C.secPerQ||120,BOARD_MIN=C.boardMin||5;
  let BANK=[],run=null,timer=0,deadline=0,wrongSet=new Set(store.get(WK,[]));
  const saveWrong=()=>store.set(WK,[...wrongSet]);
  const shuffle=a=>{a=a.slice();for(let i=a.length-1;i>0;i--){const j=Math.floor(Math.random()*(i+1));[a[i],a[j]]=[a[j],a[i]]}return a};
  const LAST=/^(כל התשובות|כל הטענות|כל האמור|אף אחת|אף אחד|שתי התשובות|שני הפריטים|תשובות [אב] ו)/;
  function order(q){const idx=q.a.map((_,i)=>i);const fixed=idx.filter(i=>LAST.test(q.a[i].trim()));const rest=shuffle(idx.filter(i=>!fixed.includes(i)));return rest.concat(fixed)}
  const pct=(c,n)=>n?Math.round(c/n*100):0;

  /* ---------- skeleton ---------- */
  const partKeys=C.order?C.order.filter(k=>k in PARTS):Object.keys(PARTS);
  const ORD=k=>{const i=(C.order||[]).indexOf(String(k));return i<0?+k:i};
  const hasKinds=!!KINDS;
  document.getElementById('quizapp').insertAdjacentHTML('afterbegin',
   `<header class="qhead"><h1>${esc(C.title||'מאגר שאלות')}</h1><p id="intro"></p></header>
    <div>
    <section id="setup" class="panel" aria-label="הגדרות">
      <div class="field"><span class="label">מצב</span><div class="qmodes">
        <label class="chip mode"><input type="radio" name="mode" id="mode-practice" value="practice" checked><span><b>תרגול</b><small>אחרי כל שאלה רואים את התשובה הנכונה והסבר</small></span></label>
        <label class="chip mode"><input type="radio" name="mode" id="mode-exam" value="exam"><span><b>מבחן</b><small>עונים על הכל, ובסוף מקבלים ציון והסברים</small></span></label>
      </div></div>
      <div class="field"><div class="fieldhead"><span class="label">${esc(C.partsLabel||'חלקים')}</span><button type="button" class="mini" id="parts-all">הכל</button><button type="button" class="mini" id="parts-none">נקה</button></div><div class="chips" id="parts"></div></div>
      ${hasKinds?`<div class="field"><div class="fieldhead"><span class="label">${esc(C.kindsLabel||'סוג שאלות')}</span><button type="button" class="mini" id="kinds-all">הכל</button></div><div class="chips" id="kinds"></div></div>`:''}
      <div class="field" id="diff-field"><span class="label">רמת קושי</span><div class="chips">
        <label class="chip"><input type="radio" name="diff" value="0"><span>הכל</span></label>
        <label class="chip"><input type="radio" name="diff" value="1"><span>קלות (מושגים)</span></label>
        <label class="chip"><input type="radio" name="diff" value="2" checked><span>קשות (מצבים מהחיים)</span></label></div></div>
      <div class="field"><span class="label">מספר שאלות</span><div class="chips" id="counts"></div></div>
      <div class="field"><div class="chips">
        <label class="chip"><input type="checkbox" id="only-wrong"><span>רק שאלות שטעיתי בהן בעבר</span></label>
        <label class="chip" id="timer-chip" hidden><input type="checkbox" id="timer-on"><span id="timer-label">עם שעון</span></label></div></div>
      <div class="row"><span class="summary" id="avail">טוען שאלות…</span><span class="spacer"></span><button class="primary" id="start" disabled>התחל</button></div>
    </section>
    <section id="quiz" class="panel" hidden aria-live="polite">
      <div class="row"><span class="meta" id="qmeta"></span><span class="spacer"></span><button id="flag" hidden>⚑ סמן לחזרה</button><button id="quit">חזרה להגדרות</button></div>
      <div class="bar"><i id="prog" style="width:0"></i></div>
      <p class="q" id="qtext" tabindex="-1"></p>
      <ol class="opts" id="opts"></ol>
      <div id="feedback" hidden></div>
      <div class="row navbar"><button id="prev">הקודמת</button><span class="spacer"></span><button class="finish" id="finish">סיים וקבל ציון</button><button class="primary" id="next">הבאה</button></div>
      <div class="dots" id="dots"></div>
      <p class="note kbd">טיפ: אפשר לבחור תשובה במקשים 1–4 ולהתקדם ב-Enter. אפשר לסיים וקבל ציון בכל שלב, גם באמצע.</p>
    </section>
    <section id="results" class="panel" hidden>
      <div class="score"><span class="big" id="pct"></span><span id="scoreline"></span></div>
      <p class="partial" id="partial" hidden></p>
      <div style="overflow-x:auto"><table id="bypart"></table></div>
      <div class="row"><button class="primary" id="retry-wrong">לתרגל את הטעויות</button><button id="retry-rest">להמשיך בשאלות שלא נענו</button><button id="again">סבב חדש</button><span class="spacer"></span>
        <label class="chip"><input type="checkbox" id="show-wrong" checked><span>הצג רק טעויות ושאלות שלא נענו</span></label></div>
      <div class="review" id="review"></div>
    </section></div>`);
  $('intro').textContent=C.intro||'';
  const pw=$('parts');
  partKeys.forEach(k=>pw.insertAdjacentHTML('beforeend',`<label class="chip" title="${esc(PARTS[k])}"><input type="checkbox" value="${k}" checked><span>${esc(LAB(k))}: ${esc(PARTS[k])}</span></label>`));
  if(hasKinds){const kw=$('kinds');Object.keys(KINDS).forEach(k=>kw.insertAdjacentHTML('beforeend',`<label class="chip" title="${esc(KINDS[k].hint||'')}"><input type="checkbox" value="${k}" checked><span>${esc(KINDS[k].label)}</span></label>`))}
  const cw=$('counts');COUNTS.forEach((n,i)=>{const v=n==='all'?9999:n;const def=(C.defaultCount||20)===n;cw.insertAdjacentHTML('beforeend',`<label class="chip"><input type="radio" name="count" value="${v}"${def?' checked':''}><span>${n==='all'?'כל השאלות':n+(def&&C.countNote?' ('+esc(C.countNote)+')':'')}</span></label>`)});

  /* ---------- settings ---------- */
  const qa=sel=>[...document.querySelectorAll(sel)];
  function settings(){return{mode:document.querySelector('[name=mode]:checked').value,
    parts:qa('#parts input:checked').map(i=>i.value),kinds:hasKinds?qa('#kinds input:checked').map(i=>i.value):null,
    diff:+document.querySelector('[name=diff]:checked').value,count:+document.querySelector('[name=count]:checked').value,
    onlyWrong:$('only-wrong').checked,timer:$('timer-on').checked}}
  function pool(s){return BANK.filter(q=>s.parts.includes(String(q.l))&&(!s.kinds||s.kinds.includes(q.k))&&(!s.diff||q.d===s.diff)&&(!s.onlyWrong||wrongSet.has(q.id)))}
  function updateAvail(){
    const s=settings(),n=pool(s).length,take=Math.min(n,s.count);
    $('avail').textContent=n?`${n} שאלות מתאימות · ${take} ייבחרו${wrongSet.size?` · ${wrongSet.size} מסומנות כטעויות`:''}`:'אין שאלות שמתאימות לבחירה. שנה את ההגדרות.';
    $('start').disabled=!n;
    $('timer-chip').hidden=s.mode!=='exam';
    $('timer-label').textContent=`עם שעון: ${Math.max(1,Math.ceil(take*SEC/60))} דקות`;
    store.set(SK,s);
  }
  $('setup').addEventListener('change',updateAvail);
  $('parts-all').onclick=()=>{qa('#parts input').forEach(i=>i.checked=true);updateAvail()};
  $('parts-none').onclick=()=>{qa('#parts input').forEach(i=>i.checked=false);updateAvail()};
  if(hasKinds)$('kinds-all').onclick=()=>{qa('#kinds input').forEach(i=>i.checked=true);updateAvail()};
  function restore(){
    const s=store.get(SK,null);if(!s)return;
    const set=(sel,fn)=>{const e=document.querySelector(sel);if(e)fn(e)};
    set(`[name=mode][value="${s.mode}"]`,e=>e.checked=true);
    if(s.parts&&s.parts.length)qa('#parts input').forEach(i=>i.checked=s.parts.includes(i.value));
    if(hasKinds&&s.kinds&&s.kinds.length)qa('#kinds input').forEach(i=>i.checked=s.kinds.includes(i.value));
    set(`[name=diff][value="${s.diff}"]`,e=>e.checked=true);
    set(`[name=count][value="${s.count}"]`,e=>e.checked=true);
    $('only-wrong').checked=false;$('timer-on').checked=!!s.timer;
  }
  function applyHash(){
    const h=new URLSearchParams(location.hash.replace(/^#/,''));if(![...h.keys()].length)return false;
    if(h.get('mode'))document.querySelector(`[name=mode][value="${h.get('mode')}"]`)&&(document.querySelector(`[name=mode][value="${h.get('mode')}"]`).checked=true);
    if(h.get('p')){const ps=h.get('p').split(',');qa('#parts input').forEach(i=>i.checked=ps.includes(i.value))}
    if(h.get('k')&&hasKinds){const ks=h.get('k').split(',');qa('#kinds input').forEach(i=>i.checked=ks.includes(i.value))}
    if(h.get('d')){const e=document.querySelector(`[name=diff][value="${h.get('d')}"]`);if(e)e.checked=true}
    if(h.get('n')){const e=document.querySelector(`[name=count][value="${h.get('n')==='all'?9999:h.get('n')}"]`);if(e)e.checked=true}
    return h.get('go')==='1';
  }

  addEventListener('hashchange',()=>location.reload());
  /* ---------- run ---------- */
  function start(list,mode,opts){
    opts=opts||{};
    run={mode,items:list.map(q=>({q,order:order(q),ans:null,flag:false})),i:0,timed:false};
    clearInterval(timer);deadline=0;
    if(mode==='exam'&&opts.timer){run.timed=true;deadline=Date.now()+Math.ceil(run.items.length*SEC/60)*60000;timer=setInterval(tick,1000)}
    $('setup').hidden=true;$('results').hidden=true;$('quiz').hidden=false;
    $('flag').hidden=mode!=='exam';
    document.querySelector('.qhead').hidden=true;render();window.scrollTo(0,0);
  }
  function tick(){
    if(!run||!deadline){clearInterval(timer);return}
    const left=deadline-Date.now(),t=$('ttag');
    if(left<=0){clearInterval(timer);finish(true);return}
    if(t){t.textContent='⏱ '+Math.floor(left/60000)+':'+String(Math.floor(left/1000)%60).padStart(2,'0');t.classList.toggle('low',left<60000)}
  }
  $('start').onclick=()=>{const s=settings();start(shuffle(pool(s)).slice(0,s.count),s.mode,{timer:s.timer})};
  const answeredN=()=>run.items.filter(x=>x.ans!==null).length;
  function resetConfirm(){const f=$('finish'),qb=$('quit');delete f.dataset.confirm;f.classList.remove('warn');f.textContent='סיים וקבל ציון';delete qb.dataset.confirm;qb.textContent='חזרה להגדרות'}

  function render(){
    const it=run.items[run.i],q=it.q,n=run.items.length,exam=run.mode==='exam';
    const answered=answeredN(),correct=run.items.filter(x=>x.ans===0).length;
    $('qmeta').innerHTML=`<span class="tag">שאלה ${run.i+1} מתוך ${n}</span><span class="tag">${esc(LAB(q.l))}</span>`+
      (q.d?`<span class="tag ${q.d===2?'hard':'easy'}">${q.d===2?'קשה':'קלה'}</span>`:'')+
      (hasKinds&&KINDS[q.k]?`<span class="tag kind">${esc(KINDS[q.k].label)}</span>`:'')+
      (run.timed?'<span class="tag timer" id="ttag"></span>':'')+(exam?'':`<span class="tag">נכונות: ${correct}/${answered}</span>`);
    if(run.timed)tick();
    $('prog').style.width=(answered/n*100)+'%';
    $('qtext').textContent=q.q;
    const ol=$('opts');ol.innerHTML='';
    const locked=!exam&&it.ans!==null;
    it.order.forEach((oi,pos)=>{
      const li=document.createElement('li'),b=document.createElement('button');
      b.className='opt';b.id='opt-'+pos;
      b.innerHTML=`<span class="k">${pos+1}</span><span></span>`;b.lastChild.textContent=q.a[oi];
      if(exam&&it.ans===oi)b.classList.add('sel');
      if(locked){b.disabled=true;if(oi===0)b.classList.add('ok');else if(oi===it.ans)b.classList.add('no')}
      b.onclick=()=>choose(oi);li.appendChild(b);ol.appendChild(li);
    });
    const fb=$('feedback');
    if(locked){const ok=it.ans===0;fb.hidden=false;fb.className='explain'+(ok?'':' wrong');fb.innerHTML='';
      const h=document.createElement('b');h.textContent=ok?'נכון!':'לא נכון. התשובה הנכונה: '+q.a[0];fb.appendChild(h);
      const w=document.createElement('span');w.className='why';w.textContent='הסבר';fb.appendChild(w);
      const p=document.createElement('div');p.className='exptext';p.textContent=q.e;fb.appendChild(p);if(!ok&&q.r)fb.appendChild(refLink(q.r))}
    else fb.hidden=true;
    $('flag').textContent=it.flag?'⚑ מסומנת לחזרה':'⚑ סמן לחזרה';
    $('prev').disabled=run.i===0;
    $('next').textContent=run.i===n-1?'סיום':'הבאה';
    const d=$('dots');d.innerHTML='';
    run.items.forEach((x,k)=>{const b=document.createElement('button');
      b.className='dot'+(x.ans!==null?(exam?' done':(x.ans===0?' ok':' no')):'')+(x.flag?' flag':'')+(k===run.i?' cur':'');
      b.textContent=k+1;b.setAttribute('aria-label','מעבר לשאלה '+(k+1));b.onclick=()=>{run.i=k;resetConfirm();render()};d.appendChild(b)});
    $('finish').disabled=answered===0;
    $('finish').title=answered===0?'עוד לא ענית על אף שאלה':'';
  }
  function choose(oi){
    const it=run.items[run.i];resetConfirm();
    if(run.mode==='practice'){if(it.ans!==null)return;it.ans=oi;if(oi===0)wrongSet.delete(it.q.id);else wrongSet.add(it.q.id);saveWrong()}
    else it.ans=oi;
    render();
    if(run.mode==='practice'){const fb=$('feedback');requestAnimationFrame(()=>{const r=fb.getBoundingClientRect(),nb=document.querySelector('.navbar').offsetHeight;if(r.bottom>innerHeight-nb)window.scrollBy({top:r.bottom-(innerHeight-nb)+12,behavior:'smooth'})})}
  }
  $('flag').onclick=()=>{run.items[run.i].flag=!run.items[run.i].flag;render()};
  function go(delta){resetConfirm();run.i=Math.max(0,Math.min(run.items.length-1,run.i+delta));render();const t=$('quiz').getBoundingClientRect().top;if(t<0)window.scrollTo(0,window.scrollY+t-8)}
  $('next').onclick=()=>{if(run.i<run.items.length-1)go(1);else $('finish').click()};
  $('prev').onclick=()=>{if(run.i>0)go(-1)};
  $('finish').onclick=()=>{
    const left=run.items.length-answeredN(),f=$('finish');
    if(left&&f.dataset.confirm!=='1'){f.dataset.confirm='1';f.classList.add('warn');f.textContent=`${left} בלי תשובה. לחץ שוב לציון`;return}
    finish(false);
  };
  $('quit').onclick=()=>{
    const q=$('quit');
    if(run&&answeredN()>0&&q.dataset.confirm!=='1'){q.dataset.confirm='1';q.textContent='לצאת בלי ציון? לחץ שוב';return}
    clearInterval(timer);deadline=0;resetConfirm();document.querySelector('.qhead').hidden=false;run=null;
    $('quiz').hidden=true;$('results').hidden=true;$('setup').hidden=false;updateAvail();window.scrollTo(0,0);
  };

  function finish(timeUp){
    clearInterval(timer);deadline=0;resetConfirm();
    if(run.mode==='exam'){run.items.forEach(x=>{if(x.ans===null)return;if(x.ans===0)wrongSet.delete(x.q.id);else wrongSet.add(x.q.id)});saveWrong()}
    const n=run.items.length,a=answeredN(),c=run.items.filter(x=>x.ans===0).length;
    $('pct').textContent=a?pct(c,a):'—';
    $('scoreline').textContent=a?`${c} נכונות מתוך ${a} שנענו`:'לא נענו שאלות';
    const pe=$('partial');
    if(a<n){pe.hidden=false;pe.textContent=(timeUp?'הזמן נגמר. ':'')+`ענית על ${a} מתוך ${n} שאלות. הציון מחושב לפי מה שענית. אם השאלות שלא נענו נחשבות כטעות, הציון הוא ${pct(c,n)}%.`}
    else pe.hidden=true;
    if(a>=BOARD_MIN&&window.SRScore)SRScore(c,a);
    const by={};run.items.forEach(x=>{const l=x.q.l;by[l]=by[l]||{n:0,a:0,c:0};by[l].n++;if(x.ans!==null)by[l].a++;if(x.ans===0)by[l].c++});
    $('bypart').innerHTML=`<tr><th>${esc(PW)}</th><th>נושא</th><th>נכונות</th><th>אחוז</th></tr>`+Object.keys(by).sort((x,y)=>ORD(x)-ORD(y)).map(l=>{const b=by[l];
      return `<tr><td>${esc((C.labels&&C.labels[l])||l)}</td><td>${esc(PARTS[l]||'')}</td><td>${b.a?`${b.c}/${b.a}`+(b.a<b.n?` (מתוך ${b.n})`:''):'לא נענו'}</td><td>${b.a?pct(b.c,b.a)+'%':'—'}</td></tr>`}).join('');
    $('retry-wrong').disabled=!run.items.some(x=>x.ans!==null&&x.ans!==0);
    $('retry-rest').hidden=a===n;
    $('quiz').hidden=true;$('results').hidden=false;renderReview();window.scrollTo(0,0);
  }
  // קישור לקטע בסיכום שעליו השאלה. נפתח בלשונית חדשה כדי שהתרגול לא יאבד.
  function refLink(r){
    const a=document.createElement('a');a.className='reflink';a.href=r.u;a.target='_blank';a.rel='noopener';
    a.textContent='לחזור לחומר: '+r.t+' ←';return a;
  }
  function renderReview(){
    const only=$('show-wrong').checked,box=$('review');box.innerHTML='';
    run.items.forEach((x,k)=>{
      const ok=x.ans===0,skipped=x.ans===null;
      if(only&&ok)return;
      const d=document.createElement('div');d.className='ritem'+(skipped?' skipped':'');
      d.innerHTML=`<div class="meta"><span class="tag">שאלה ${k+1}</span><span class="tag">${esc(LAB(x.q.l))}</span></div><div class="rq"></div><div class="you ${ok?'ok':'bad'}"></div>${ok?'':'<div class="right"></div>'}<div class="exp"></div>`;
      d.querySelector('.rq').textContent=x.q.q;
      d.querySelector('.you').textContent=skipped?'לא ענית על השאלה הזאת':(ok?'✓ ענית נכון: ':'✗ התשובה שלך: ')+(skipped?'':x.q.a[x.ans]);
      if(!ok)d.querySelector('.right').textContent='התשובה הנכונה: '+x.q.a[0];
      d.querySelector('.exp').textContent=x.q.e;
      if(!ok&&x.q.r)d.appendChild(refLink(x.q.r));
      box.appendChild(d);
    });
    if(!box.children.length)box.innerHTML='<p class="note">אין טעויות. כל הכבוד!</p>';
  }
  $('show-wrong').onchange=renderReview;
  $('again').onclick=()=>{run.items.length&&($('quit').dataset.confirm='1');$('quit').click()};
  $('retry-wrong').onclick=()=>start(shuffle(run.items.filter(x=>x.ans!==null&&x.ans!==0).map(x=>x.q)),'practice');
  $('retry-rest').onclick=()=>{const m=run.mode,t=run.timed;start(run.items.filter(x=>x.ans===null).map(x=>x.q),m,{timer:t})};

  document.addEventListener('keydown',e=>{
    if($('quiz').hidden||e.target.tagName==='INPUT'||e.ctrlKey||e.metaKey||e.altKey)return;
    if(e.target.matches&&e.target.matches('#finish,#quit,#flag,.dot,.mini'))return;
    const n=+e.key;if(n>=1&&n<=9){const b=$('opt-'+(n-1));if(b&&!b.disabled)b.click()}
    else if(e.key==='Enter'&&!$('next').disabled){e.preventDefault();$('next').click()}
  });

  /* ---------- load ---------- */
  restore();
  fetch(C.bank,{cache:'no-cache'}).then(r=>{if(!r.ok)throw 0;return r.json()}).then(d=>{
    BANK=d;
    if(!BANK.some(q=>q.d))$('diff-field').hidden=true;
    const auto=applyHash();updateAvail();
    if(auto&&!$('start').disabled)$('start').click();
  }).catch(()=>{$('avail').textContent='לא הצלחתי לטעון את השאלות. בדוק את החיבור ורענן.'});
})();
