'use strict'
const $=id=>document.getElementById(id), all=s=>[...document.querySelectorAll(s)]
const shapes={
monitor:'M4 4h16a2 2 0 0 1 2 2v10H2V6a2 2 0 0 1 2-2M12 16v4M7 20h10',
chip:'M5 5h14v14H5z M9 9h6v6H9z M9 2v3m6-3v3M9 19v3m6-3v3M2 9h3m-3 6h3M19 9h3m-3 6h3',
bell:'M18 9a6 6 0 0 0-12 0c0 5-2 6-2 8h16c0-2-2-3-2-8M10 20q2 3 4 0M12 2v1',
map:'M20 10c0 5-8 12-8 12S4 15 4 10a8 8 0 1 1 16 0M15 10a3 3 0 1 1-6 0 3 3 0 1 1 6 0',
arrow:'M6 18 18 6M7 6h11v11',chevron:'M9 5l7 7-7 7',close:'M5 5l14 14M5 19 19 5',
moon:'M20.8 14A9 9 0 0 1 10 3.2 9 9 0 1 0 20.8 14Z',
sun:'M17 12a5 5 0 1 0-10 0 5 5 0 1 0 10 0M12 1v2m0 18v2M1 12h2m18 0h2M4 4l2 2m12 12 2 2M4 20l2-2M18 6l2-2',
dim:'M15.5 12a3.5 3.5 0 1 0-7 0 3.5 3.5 0 1 0 7 0M12 3v1m0 16v1M3 12h1m16 0h1M6 6l.5.5m11 11 .5.5M6 18l.5-.5M18 6l-.5.5',
sunrise:'M2 17h20M4 21h16M6 17a6 6 0 1 1 12 0M12 8V2M9 5l3-3 3 3M3 9l2 2M21 9l-2 2',
auto:'M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0M12 3v18M12 6l3-2M12 10l6-4M12 14l8-5M12 18l9-6M14 20l6-4',
refresh:'M21 4v6h-6M3 20v-6h6M4 10a8.3 8.3 0 0 1 14-4l3 4M20 14a8.3 8.3 0 0 1-14 4l-3-4',
mark:'M6 3h12a1 1 0 0 1 1 1v17l-7-4-7 4V4a1 1 0 0 1 1-1Z',
star:'M12 2l3 6.5 7 1-5 5 1.2 7-6.2-3.4-6.2 3.4 1.2-7-5-5 7-1Z',
spark:'M10 4Q11 13 19 13 11 14 10 22 9 14 1 13 9 12 10 4ZM19 2v7M15.5 5.5h7',
github:'M12 1C5.9 1 1 6 1 12.1c0 4.8 3.15 9 7.54 10.45.55.1.75-.24.75-.53v-2.1c-3.07.66-3.72-1.32-3.72-1.32-.5-1.28-1.22-1.62-1.22-1.62-1-.68.08-.67.08-.67 1.1.08 1.68 1.15 1.68 1.15.98 1.7 2.57 1.2 3.21.92.1-.72.4-1.2.7-1.48-2.45-.27-5.02-1.23-5.02-5.5 0-1.2.42-2.2 1.13-2.97-.12-.27-.5-1.4.1-2.92 0 0 .92-.3 3.03 1.14a10.6 10.6 0 0 1 5.52 0c2.1-1.44 3.03-1.14 3.03-1.14.6 1.52.22 2.65.1 2.92.7.77 1.12 1.77 1.12 2.98 0 4.27-2.58 5.21-5.03 5.49.4.34.75 1 .75 2.04v3c0 .3.2.63.76.53C19.89 21.08 23 16.9 23 12.1 23 6 18.1 1 12 1Z'
}
function icon(n){return '<svg class="ico" aria-hidden="true" viewBox="0 0 24 24" stroke-linecap="round" stroke-linejoin="round" '+(n==='github'?'fill="currentColor"':'fill="none" stroke="currentColor" stroke-width="1.75"')+'><path d="'+shapes[n]+'"/></svg>'}
all('[data-i]').forEach(n=>n.innerHTML=icon(n.dataset.i))
let seed=923
function rand(){seed=seed*16807%2147483647;return seed/2147483647}
$('stars').innerHTML=Array.from({length:97},()=>'<circle cx="'+rand()*600+'" cy="'+rand()*133+'" r="'+(.25+rand()*.98)+'" opacity="'+(.25+.7*rand())+'" fill="#fff"/>').join('')
$('pines').innerHTML=Array.from({length:181},(_,i)=>{
 const x=i*3.35,y=x<300?159+66*x/300:225-56*Math.pow((x-300)/300,2),h=4+rand()*27*(.3+Math.abs(x-310)/290)
 return '<use href="#pine" transform="translate('+x+','+(y-h)+') scale('+h/38+')" />'
}).join('')
let state,drag=false,lock=false,loadSeq=0,tab='home',timer,lastList='',editing='',lastMode='',modelInit=false
function toast(t){
 $('toast').hidden=false;$('toast').textContent=t;clearTimeout(timer);timer=setTimeout(()=>$('toast').hidden=true,3600)
}
function txt(id,t){$(id).textContent=t}
function esc(s){return String(s??'').replace(/[&<>"']/g,c=>'&#'+c.charCodeAt(0)+';')}
function setSlider(id,v){
 const s=$(id);s.value=v;s.style.setProperty('--v',v+'%')
}
async function api(path='state',data){
 const opt={headers:{'X-Dayline':'1','Content-Type':'application/json'}}
 if(data!==undefined){opt.method='POST';opt.body=JSON.stringify(data)}
 const res=await fetch('/api/'+path,opt)
 const r=await res.json()
 if(!res.ok)throw Error(r.error||'请求失败')
 return r
}
async function poll(){
 if(lock)return
 let n=++loadSeq
 try{const r=await api();if(n===loadSeq&&!lock)render(r)}
 catch(e){txt('sync','本地服务未连接，请重新启动昼序');$('sync').className='warn'}
}
async function act(path,data={},msg){
 if(lock){toast('请稍候，正在处理上一项操作');return}
 lock=true;loadSeq++
 try{
  const r=await api(path,data);render(r); if(msg)toast(msg)
 }catch(e){toast(e.message)}
 finally{lock=false;poll()}
}
function navigate(name){
 tab=name
 all('.page').forEach(el=>el.hidden=el.id!==name)
 all('nav button').forEach(el=>el.classList.toggle('active',el.dataset.tab===name))
 window.scrollTo(0,0)
 if(state)render(state)
}
all('[data-tab]').forEach(el=>el.onclick=()=>navigate(el.dataset.tab))
const colors={Python:'#528eca',TypeScript:'#508ce1',JavaScript:'#e5c337',Rust:'#d58958',Go:'#32b4ca','C++':'#e46d9f',Java:'#bf8159',HTML:'#f47642',Shell:'#81bb50',C:'#91a2bb',Ruby:'#e14f61'}
function repo(r,i,saved,lib=false){
 const id=esc(r.id), [user,name]=id.split('/')
 const lang=esc(r.lang)
 const note=lib?(r.fetching?'读取中…':r.count?'README · '+r.count+' 段':'<button class="link" data-index="'+id+'">重试读取 README</button>'):
 r.stars!=null?icon('star')+Number(r.stars).toLocaleString('en-US')+(state.kind==='trending'?' 今日新增':' 总星标'):''
 return '<div class="repo '+(lib?'card':'')+'">'+(lib?'':'<span class="index">0'+(i+1)+'</span>')+
 '<div class="copy"><a class="repoTitle" title="'+id+'" target="_blank" rel="noopener" href="https://github.com/'+id+'"><span class="owner">'+user+' / </span>'+name+'</a><p class="desc" title="'+esc(r.desc)+'">'+esc(r.desc||'前往 GitHub 查看项目详情')+'</p><div class="line info">'+(lang?'<span class="lang" style="--color:'+(colors[r.lang]||'#8c83de')+'"></span>'+lang:'')+note+'</div></div><button class="mark '+(saved?'selected':'')+'" data-save="'+id+'" title="'+(saved?'取消收藏':'收藏')+'" aria-pressed="'+saved+'" aria-label="'+(saved?'取消收藏':'收藏')+id+'">'+icon('mark')+'</button></div>'
}
function drawLists(s){
 const sig=JSON.stringify([s.feed,s.saved,s.kind,s.pending.includes('feed')])
 if(lastList===sig)return
 lastList=sig
 const ids=new Set(s.saved.map(x=>x.id))
 $('repos').classList.toggle('empty',!s.feed.length)
 $('repos').innerHTML=s.feed.length?s.feed.map((x,i)=>repo(x,i,ids.has(x.id))).join(''):'<div class="blank">'+(s.pending.includes('feed')?'正在获取 GitHub 精选…':'暂未获取项目，请检查网络后刷新。')+'</div>'
 $('saved').innerHTML=s.saved.length?s.saved.map((x,i)=>repo(x,i,true,true)).join(''):'<div class="blank">还没有收藏。点击今日精选旁的书签，即可保存项目和 README 摘录。</div>'
 $('summarize').disabled=!s.saved.length
}
function drawChart(history){
 const start=history[0][0],span=history.at(-1)[0]-start, nums=history.map(x=>x[1])
 txt('windowLabel',span<6?'正在采样':span<60?'最近 '+span+' 秒':span>=295?'最近 5 分钟':'最近 '+Math.floor(span/60)+' 分钟')
 const hi=Math.min(101,Math.max(...nums)+3),lo=Math.max(-1,Math.min(...nums)-3)
 const pts=history.map(([t,v])=>[2+296*(t-start)/Math.max(6,span),66-(v-lo)*60/(hi-lo)])
 const line='M'+pts.map(([x,y])=>x.toFixed(1)+','+y.toFixed(1)).join(' L')
 $('trace').setAttribute('d',line)
 $('area').setAttribute('d',line+' V72 H'+pts[0][0]+'Z')
 $('tip').setAttribute('cx',pts.at(-1)[0]);$('tip').setAttribute('cy',pts.at(-1)[1])
 $('chart').setAttribute('aria-label',history.length+' 个实测样本，内存占用 '+Math.min(...nums)+'% 至 '+Math.max(...nums)+'%')
}

function render(s){
 state=s
 const p=s.prefs,h=s.screen,period=s.phase,day=period==='light',times=s.days[s.day],paused=p.pause===s.day,hr=+s.clock.slice(0,2)
 const dark=(p.theme==='auto'?period:p.theme)==='dark'
 document.body.className=dark?'dark':'light'
 $('sky').classList.toggle('day',!dark)
 if(p.theme!==lastMode){
  $('theme').innerHTML=icon(({auto:'auto',light:'sun',dark:'moon'})[p.theme])+({auto:'自动外观',light:'日间外观',dark:'夜间外观'})[p.theme]
  lastMode=p.theme
 }
 txt('hello',hr<5?'夜深了':hr<12?'早上好':hr<14?'中午好':hr<18?'下午好':'晚上好')
 txt('time',s.clock)
 const dt=new Date(s.day+'T12:00:00+08:00')
 txt('date',new Intl.DateTimeFormat('zh-CN',{timeZone:'Asia/Shanghai',month:'long',day:'numeric',weekday:'short'}).format(dt))
 txt('period',p.theme==='auto'?(day?'日间':'夜间'):(day?'北京 · 日间':'北京 · 夜间'))
 if(!drag){
  txt('bright',h.value??'—');setSlider('manual',h.value??0)
  $('manual').disabled=h.value==null||s.busy
 }
 txt('device',s.busy?'正在读取显示器…':h.name+(h.value==null?' · 暂无读数':'  ·  DDC/CI'))
 $('auto').checked=p.auto
 $('auto').disabled=!p.auto&&(!h.code||!!h.error)
 $('resume').hidden=!(paused&&p.auto)
 txt('rise',times?.[0]||'--:--');txt('set',times?.[1]||'--:--')
 for(const id of ['dayVal','cfgDay'])txt(id,p.light+'%')
 for(const id of ['nightVal','cfgNight'])txt(id,p.dark+'%')
 let note=p.auto?(paused?'手动优先，明日 00:00 恢复自动调光':!times?'等待日出日落数据，自动调光已暂停':day?'日落后将调至 '+p.dark+'%':'日出后将调至 '+p.light+'%'):'拖动调节当前亮度，点击时段修改预设'
 txt('status',h.error||note)
 $('status').classList.toggle('warn',!!h.error)
 $('detect').disabled=s.busy
 txt('detect',s.busy?'检测中…':'重新检测')
 txt('percent',s.memory.percent.toFixed(1)+'%');txt('bytes',s.memory.used.toFixed(1)+' / '+s.memory.total.toFixed(1)+' GB')
 drawChart(s.history)
 txt('count',s.saved.length);txt('alarm',p.notify?'09:00':'已关闭')
 txt('feedInfo',s.pending.includes('feed')?'正在更新项目…':(s.feedDate?(s.kind==='recent'?'近 7 天新仓 · 按总星标':'GitHub Trending · 日榜')+'  /  '+(s.feedDate===s.day?'今天':s.feedDate.slice(5))+' '+s.feedTime:'')+(s.errors.feed?' · 更新失败':''))
 $('seeMore').href=s.kind==='recent'?'https://github.com/search?q=created%3A%3E'+new Date(Date.parse(s.feedDate)-604800000).toISOString().slice(0,10)+'+archived%3Afalse+fork%3Afalse&type=repositories&s=stars&o=desc':'https://github.com/trending?since=daily'
 $('seeMore').innerHTML=(s.kind==='recent'?'查看 GitHub 搜索':'查看 GitHub 趋势榜')+icon('arrow')
 $('refresh').classList.toggle('busy',s.pending.length>0)
 $('refresh').disabled=!!s.pending.length
 txt('sync',s.errors.feed||s.errors.solar?'部分数据未更新，正在使用可用缓存':s.pending.length?'正在同步数据':'本地服务运行中')
 $('sync').className=s.errors.feed||s.errors.solar?'warn':''
 const days=Object.keys(s.days).sort()
 txt('weather',days.length?'日出日落已缓存至 '+days.at(-1).slice(5).replace('-',' 月 ')+' 日  ›':'等待日出日落数据')
 $('dates').innerHTML=days.map(d=>'<div class="row '+(s.day===d?'today':'')+'"><span>'+d+(s.day===d?' · 今天':'')+'</span><span class="line">'+icon('sunrise')+s.days[d][0]+'</span><span class="line">'+icon('moon')+s.days[d][1]+'</span></div>').join('')||'暂无缓存'
 $('themeSelect').value=p.theme;$('notify').checked=p.notify
 if(!modelInit){$('model').value=p.model;modelInit=true}
 txt('summaryHint',p.model?'使用本机 '+p.model+' 整理检索结果，并提供可核对的原文。':'本地搜索项目简介与 README，每次最多整理 12 个项目。可在设置中连接 Ollama 生成中文总结。')
 drawLists(s)
}
document.addEventListener('click',e=>{
 const b=e.target.closest('button')
 if(!b||!state)return
 if(b.dataset.save||b.dataset.index){
  const id=b.dataset.save||b.dataset.index,save=!b.classList.contains('selected')
  $('result').hidden=true
  act('bookmark',{id,save},b.dataset.index?'正在重读 README':save?'已添加到项目收藏':'已取消收藏')
 }
 if(b.dataset.edit){
  editing=b.dataset.edit
  txt('editTitle',editing==='light'?'日出后亮度':'日落后亮度')
  setSlider('editValue',state.prefs[editing]);txt('editText',state.prefs[editing]+'%')
  $('editor').showModal()
 }
})
$('editValue').oninput=e=>{setSlider('editValue',e.target.value);txt('editText',e.target.value+'%')}
$('presetForm').onsubmit=e=>{e.preventDefault();$('editor').close();act('settings',{[editing]:+$('editValue').value},'预设已保存')}
$('cancel').onclick=()=>$('editor').close()
$('refresh').onclick=()=>act('refresh')
$('notifyLink').onclick=$('weather').onclick=()=>navigate('settings')
$('theme').onclick=()=>{if(state)act('settings',{theme:({auto:'light',light:'dark',dark:'auto'})[state.prefs.theme]})}
$('themeSelect').onchange=e=>act('settings',{theme:e.target.value})
$('auto').onchange=e=>act('settings',{auto:e.target.checked})
$('notify').onchange=e=>act('settings',{notify:e.target.checked})
$('resume').onclick=()=>act('settings',{auto:true})
$('detect').onclick=()=>act('detect')
$('manual').oninput=e=>{drag=true;txt('bright',e.target.value);setSlider('manual',e.target.value)}
$('manual').onchange=async e=>{
 const value=+e.target.value
 txt('device','正在调节并核验…')
 $('manual').disabled=true
 drag=false
 await act('brightness',{value},'已核验设备亮度')
}
$('manual').onpointercancel=()=>{drag=false;poll()}
$('manual').onblur=()=>{drag=false}
$('modelForm').onsubmit=e=>{
 e.preventDefault();$('result').hidden=true;act('settings',{model:$('model').value.trim()},'已保存')
}
let summarySeq=0
$('ask').onsubmit=async e=>{
 e.preventDefault()
 const n=++summarySeq
 $('result').hidden=false
 txt('result','正在检索本地收藏…')
 try{
  const r=await api('summary',{q:$('query').value.trim()})
  if(n!==summarySeq)return
  $('result').innerHTML='<b>'+esc(r.mode)+'</b><p class="warn">'+esc(r.warning)+'</p><p>'+esc(r.answer)+'</p>'+
   r.hits.map((x,i)=>'<section><a target="_blank" rel="noopener" href="https://github.com/'+esc(x.id)+'#readme"><b>['+(i+1)+'] '+esc(x.id)+' ↗</b></a> · '+esc(x.source)+'<p class="muted">'+esc(x.excerpt)+(x.extra?'\n'+esc(x.extra):'')+'</p></section>').join('')
 }catch(e){txt('result',e.message)}
}
$('quit').onclick=async()=>{
 if(!confirm('退出后将停止调光和日报服务，确定退出昼序？'))return
 await api('quit',{})
 clearInterval(poller);document.querySelector('main').innerHTML='<div class="blank">昼序已退出，可以关闭窗口。</div>'
}
poll()
const poller=setInterval(poll,2600)
document.addEventListener('visibilitychange',()=>{if(!document.hidden)poll()})
