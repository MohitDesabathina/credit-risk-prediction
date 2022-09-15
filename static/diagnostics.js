'use strict';
const h=React.createElement;
const {useState,useEffect,useRef}=React;
const pct=n=>n==null?'—':(100*n).toFixed(1)+'%';
const fixed=(n,d=3)=>n==null?'—':n.toFixed(d);
const bounds=(pair,fmt=pct)=>pair?.length===2?pair.map(n=>fmt(n)).join(' to '):'—';
const signed=n=>(n>0?'+':'')+fixed(n);
const text=(s)=>h('p',null,s);
const titles={baseline:'Logistic baseline',raw:'Raw trees',calibrated:'Calibrated trees'};
const fields=[['Duration (months)','months',18,1,120],['Amount (DM)','amount',3000,100,50000],
  ['Installment band','band',2,1,4],['Existing credits','credits',1,1,4]];
async function call(url,body) {
  const options=body===undefined?{}:{
    method:'POST',headers:{'Content-Type':'application/json','X-Lab':'local'},body:JSON.stringify(body)
  };
  const r=await fetch(url,{...options,cache:'no-store',signal:AbortSignal.timeout(20000)});
  if(!r.ok)throw Error({
    422:'Check input limits and use only letters, numbers, spaces and hyphens in the trial label.',
    409:'That ID is already attached to another trial. Reload its saved inputs.',
    503:'Local storage unavailable. Check the registry before retrying.'
  }[r.status]||'Could not load local results. Try again.');
  return r.json();
}
function Theme(){
  const [dark,set]=useState(()=>{
    if(location.hash)return location.hash==='#dark';
    try{return localStorage.dark==='true'}catch{return false}
  });
  useEffect(()=>{
    document.body.classList.toggle('dark',dark);
    try{localStorage.dark=String(dark)}catch{}
  },[dark]);
  return h('button',{onClick:()=>set(!dark)},dark?'Light mode':'Dark mode');
}
function table(id,name,head,rows) {
  return h('div',{className:'scroll',tabIndex:0,role:'region','aria-label':name},
    h('table',{id,'aria-label':name},
      h('thead',null,h('tr',null,...head.map(k=>h('th',{key:k,scope:'col'},k)))),
      h('tbody',null,...rows.map((r,i)=>h('tr',{key:i},...r.map((v,j)=>h('td',{key:j},v)))))));
}
function metrics(pairs,cls=''){
  return h('dl',{className:'metrics '+cls},...pairs.map(([k,v])=>
    h('div',{key:k},h('dt',null,k),h('dd',null,v))));
}
function CaseForm({trial,save,busy,msg}) {
  return h('section',null,h('h2',null,'Synthetic case'),
    text('Use fictional values only. DM denotes historical German marks.'),
    h('form',{key:trial?.id,onSubmit:save},
      h('div',{className:'inputs'},...fields.map(([label,name,initial,min,max])=>
        h('label',{key:name},label,h('input',{type:'number',name,min,max,step:1,required:true,
          defaultValue:trial?.inputs[name]??initial})))),
      h('button',{disabled:busy,className:'primary'},'Score trial'),
      h('output',{role:'status'},msg),
      h('details',null,h('summary',null,'Label the next trial'),
        h('label',null,'Synthetic label only',h('input',{name:'name',id:'trial-name',maxLength:32,placeholder:'Trial',pattern:'[A-Za-z0-9 \\-]{1,32}'})))),
    text('Each submission saves a new snapshot locally. Loading a trial restores its four numeric inputs.'));
}
function Saved({trials,open,active,busy}) {
  const [query,search]=useState('');
  const rows=trials.filter(r=>(r.name+' '+r.id).toLowerCase().includes(query.trim().toLowerCase()));
  return h('section',{id:'saved'},
    h('div',{className:'row'},h('h2',null,'Recent trials'),h('span',{className:'label'},trials.length+' / 40')),
    h('label',null,'Find a saved trial',h('input',{id:'search',type:'search',placeholder:'Label or ID',value:query,onChange:e=>search(e.target.value)})),
    rows.length?h('ul',null,...rows.map(r=>h('li',{key:r.id},h('button',{disabled:busy,'aria-pressed':active===r.id,
      onClick:()=>open(r.id)},r.name,h('code',null,r.id.slice(0,8)))))):text(trials.length?'No matches. Change the search text.':'No saved trials yet.'));
}
function Explanation({trial}) {
  if (!trial) return h('section',null,h('h2',null,'Scenario explorer'),
    h('div',{className:'empty'},h('b',null,'Score a fictional case to see model contributions.'),text('The evaluation below is independent of saved trials.')));
  const max=Math.max(...trial.reasons.map(r=>Math.abs(r.weight)),.000001);
  const unsupported=trial.support?.filter(s=>s.outside);
  return h('section',{id:'scenario'},
    h('div',{className:'row'},h('h2',null,'Estimated adverse label'),h('strong',null,'Calibrated '+pct(trial.probability))),
    text(trial.inputs.name+' · '+trial.id.slice(0,8)+' · '+trial.model+' · Historical class 2 has no verified default horizon.'),
    unsupported?.length?h('div',{className:'warning',id:'support-warning',role:'status'},
      'Outside training ranges: '+unsupported.map(s=>s.feature+' '+s.value+' (observed '+s.min+'–'+s.max+')').join(', ')+'. The model is extrapolating.'):null,
    trial.support?h('details',null,h('summary',null,'Training ranges and saved inputs'),
      table('ranges','Training ranges',['Feature','Saved','Min','Max'],trial.support.map(s=>[s.feature,s.value,s.min,s.max])),
      text('Each range describes one feature. A combination inside these bounds may still be rare.')):
      h('p',{className:'warning'},'Legacy snapshot. Training support was not recorded.'),
    metrics([['Logistic baseline',pct(trial.baseline)],['Base margin',fixed(trial.base)],['Tree margin',fixed(trial.margin)]]),
    h('div',{className:'legend'},h('b',null,'TreeSHAP · raw margin'),h('span',null,'← Lower margin   /   Higher margin →')),
    ...trial.reasons.map(r=>h('div',{className:'reason',key:r.feature},
      h('span',null,r.feature),
      h('div',{className:'track','aria-hidden':true},h('span',{style:{
        background:r.weight<0?'var(--alt)':'var(--accent)',
        left:(50+Math.min(r.weight,0)*50/max)+'%',width:Math.abs(r.weight)*50/max+'%'}})),
      h('b',{className:r.weight<0?'neg':'pos'},signed(r.weight)))),
    text('Add these weights to the base margin to recover the tree margin before calibration. They do not measure causal effects or probability changes.'));
}
function Evaluation({report:r}) {
  const b=r.bootstrap;
  return h('section',{id:'evaluation'},
    h('div',{className:'row'},h('h2',null,'Held-out evaluation'),h('span',{className:'label'},r.split[2]+' records')),
    text('Statlog German Credit · '+r.split[0]+' fitting records · '+r.split[1]+' calibration records · '+r.model),
    table('evaluation-table','Holdout metrics',['Estimator','ROC AUC','95% interval','Brier loss','95% interval'],
      Object.entries(titles).map(([key,label])=>[label,fixed(r[key].auc,4),bounds(r[key].auc95,fixed),fixed(r[key].brier,5),bounds(r[key].brier95,fixed)])),
    text('Higher AUC means better ranking. Lower Brier loss means smaller squared probability errors.'),
    h('div',{className:'info'},'Calibrated minus raw Brier loss: '+fixed(b.brierDelta,5)+' · 95% interval '+bounds(b.brierDelta95,n=>fixed(n,5))+'. '+
      (b.brierDelta95[0]<=0&&b.brierDelta95[1]>=0?'This interval includes zero. The difference is inconclusive.':'This comparison describes one split.')),
    text('Paired, label-stratified bootstrap · '+b.draws+' draws · seed '+b.seed+'. Intervals describe the fixed holdout and exclude retraining uncertainty.'));
}
function Reliability({bins}){
  return h('section',{id:'calibration'},
    h('h2',null,'Calibration by probability band'),
    text('Each row groups held-out estimates in a populated tenth. Wide intervals indicate limited evidence.'),
    h('div',{className:'bar-labels'},h('b',{className:'pos'},'│ Mean estimate'),h('b',{className:'neg'},'● Observed rate'),h('span',null,'━ 95% Wilson interval')),
    table('reliability','Observed outcomes by probability band',['Band','Events / n','Estimate','0%  →  100%','Observed','95% interval'],
      bins.map(b=>[Math.round(100*b.lower)+'–'+Math.round(100*b.upper)+'%',b.events+' / '+b.n,pct(b.predicted),
        h('div',{className:'interval','aria-hidden':true},
          h('span',{style:{left:pct(b.observed95[0]),width:pct(b.observed95[1]-b.observed95[0])}}),
          h('i',{style:{left:pct(b.predicted)}}),h('b',{style:{left:pct(b.observed)}})),
        pct(b.observed),bounds(b.observed95)])),
    text('Intervals apply separately to each observed rate. They are not individual prediction intervals.'));
}
function Sensitivity({cuts}) {
  const [value,choose]=useState('0.30');
  const c=cuts.find(t=>fixed(t.threshold,2)===value)||cuts[0];
  return h('section',{id:'cutoff'},
    h('div',{className:'row'},h('h2',null,'Threshold sensitivity'),
      h('label',null,'Test threshold',h('select',{id:'threshold',value,onChange:e=>choose(e.target.value)},
        ...cuts.map(t=>h('option',{key:t.threshold,value:fixed(t.threshold,2)},pct(t.threshold)))))),
    text('This control changes the holdout confusion matrix only. A positive prediction means a score at or above the selected threshold.'),
    h('div',{'aria-live':'polite'},metrics([['True positive',c.tp],['False positive',c.fp],['False negative',c.fn],['True negative',c.tn]],'cards'),
      text('True positive rate '+pct(c.tpr)+' · False positive rate '+pct(c.fpr)+' · Precision '+pct(c.precision)+' · — means undefined.')));
}
function Groups({groups,drift}) {
  return h(React.Fragment,null,
    h('section',{id:'groups'},h('h2',null,'Age diagnostic · fixed threshold 0.30'),
      text('Age is used only for evaluation. The threshold above does not alter these subgroup rates.'),
      table('age','Age groups',['Group','Count','Observed','Predicted','FPR','FPR 95% interval','TPR','TPR 95% interval'],
        groups.map(g=>[g.group,g.n,pct(g.observed),pct(g.predicted),pct(g.fpr),bounds(g.fpr95),pct(g.tpr),bounds(g.tpr95)])),
      text('FPR and TPR are the false positive and true positive rates. Small subgroups and historical selection limit comparisons. These data cannot establish fairness.')),
    h('section',{id:'drift'},h('h2',null,'Input drift · '+drift.samples+' recent trials'),
      drift.samples<20?text('Save '+(20-drift.samples)+' more synthetic trials to calculate population stability.'):
        table('psi','Drift by feature',['Feature','PSI','Review'],Object.entries(drift.psi).map(([k,v])=>[k,fixed(v),v>.2?'Shift':'—'])),
      text('The population stability index compares up to 40 saved scenarios with training data. A value over 0.2 is a review heuristic. These inputs do not represent a live population.')));
}

function download(report,trial){
  const {recent,...evaluation}=report;
  const content=JSON.stringify({
    purpose:'Educational diagnostics only. Historical labels and fictional inputs. Never use for credit decisions.',
    generated:new Date().toISOString(),evaluation,selectedSnapshot:trial
  },null,2);
  const a=document.createElement('a');
  a.href=URL.createObjectURL(new Blob([content],{type:'application/json'}));
  a.download='risk-lab-'+(trial?.id.slice(0,8)||'evaluation')+'.json';
  a.click();
  setTimeout(()=>URL.revokeObjectURL(a.href),30000);
}
function App(){
  const [trial,set]=useState(null),[report,show]=useState(null),[msg,notify]=useState(''),[busy,wait]=useState(true);
  const [error,warn]=useState(''),[trials,list]=useState([]);
  const pending=useRef(null);
  async function execute(fn){
    wait(true);warn('');notify('');
    try {await fn()}
    catch(e){warn(e.message)}
    finally{wait(false)}
  }
  async function refresh(latest=false){
    const r=await call('/report');
    const rows=r.recent||await call('/runs');
    show(r);list(rows);
    if(latest&&rows.length)set(await call('/runs/'+rows[0].id));
  }
  useEffect(()=>{execute(()=>refresh(true))},[]);
  function save(e){
    e.preventDefault();
    const form=new FormData(e.currentTarget);
    const data={name:form.get('name').trim()||'Trial'};
    for(const [,name] of fields)data[name]=Number(form.get(name));
    const fingerprint=JSON.stringify(data);
    if(pending.current?.fingerprint!==fingerprint)pending.current={fingerprint,key:crypto.randomUUID().replaceAll('-','')};
    data.key=pending.current.key;
    execute(async()=>{
      set(await call('/runs',data));
      pending.current=null;
      notify('Trial saved.');
      await refresh();
    });
  }
  function open(id){
    execute(async()=>{set(await call('/runs/'+id));notify('Saved trial loaded.')});
  }
  return h('main',null,
    h('header',null,
      h('div',{className:'brand'},h('svg',{width:35,height:35,viewBox:'0 0 36 36','aria-hidden':true},
        h('path',{d:'M8 26h20L18 8 8 26Zm6-9 5 5 4-4',stroke:'currentColor',fill:'none',strokeWidth:2.1,strokeLinejoin:'round'})),'Risk Lab'),
      h('div',{className:'group'},h('span',{className:'label'},'Local teaching dataset'),h(Theme))),
    h('div',{className:'intro'},h('h1',null,'Credit model diagnostics'),
      text('Education only · Synthetic cases · Never use for lending decisions or real people'),
      error?h('div',{className:'warning row',role:'alert'},error,h('button',{onClick:()=>execute(()=>refresh(!trial))},'Refresh data')):null),
    h('div',{className:'layout'},
      h('aside',null,h(CaseForm,{trial,save,busy,msg}),h(Saved,{trials,active:trial?.id,open,busy})),
      h('article',null,
        h('nav',{'aria-label':'Model diagnostics'},
          ...[['evaluation','Evaluation'],['calibration','Calibration'],['cutoff','Thresholds'],['groups','Subgroups'],['drift','Drift']].map(([k,v])=>h('a',{key:k,href:'#'+k},v)),
          h('button',{id:'download',disabled:!report||busy,onClick:()=>download(report,trial)},'Export JSON ↓')),
        h(Explanation,{trial}),
        report?h(React.Fragment,null,h(Evaluation,{report}),h(Reliability,{bins:report.reliability}),h(Sensitivity,{cuts:report.thresholds}),
          h(Groups,{groups:report.groups,drift:report.drift})):text(busy?'Loading the holdout evaluation…':'Evaluation unavailable.'))),
    h('footer',null,'Exports include the selected saved snapshot and evaluation. Unsaved input edits are excluded.'));
}
ReactDOM.createRoot(document.getElementById('root')).render(h(App));

