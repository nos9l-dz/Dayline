from datetime import datetime, timezone, timedelta
from pathlib import Path
import os, time, logging, threading, subprocess, json, sys
import psutil, sources

HOME=Path(__file__).resolve().parent
LOCAL=Path(os.environ.get('LOCALAPPDATA',str(Path.home())))/'Dayline'
TZ=timezone(timedelta(hours=8))
default={'light':60,'dark':30,'auto':False,'pause':'','code':'','notify':True,'theme':'auto','model':''}
def now():return datetime.now(TZ)
def day(t):return t.date().isoformat()
def phase(t,days):
    times=days.get(day(t),['07:00','18:00'])
    return 'light' if times[0]<=t.strftime('%H:%M')<times[1] else 'dark'
def target(t,p,days):
    if p['auto'] and p['pause']!=day(t) and day(t) in days:
        return p[phase(t,days)]
def due(t,state):
    return (state['prefs']['notify'] and t.hour>=9 and state.get('sent')!=day(t)
            and state.get('feedDate')==day(t) and state.get('feedTime','')>='09:00' and len(state['feed'])==5)
def worker(f,*a):
    threading.Thread(target=f,args=a,daemon=True).start()
def ddc(value=None,code=None):
    # Windows spawn also works from a frozen, console-free executable.
    from multiprocessing import get_context
    from monitor import probe_worker
    ctx=get_context('spawn')
    reader,writer=ctx.Pipe(duplex=False)
    proc=ctx.Process(target=probe_worker,args=(writer,value,code),daemon=True)
    try:
        proc.start()
        writer.close()
        if not reader.poll(8):
            raise TimeoutError()
        return reader.recv()
    except (OSError,EOFError):
        return {'error':'显示器未响应。请检查连接，稍后重新检测。'}
    finally:
        reader.close()
        writer.close()
        if proc.pid is not None:
            proc.join(.5)
            if proc.is_alive():
                proc.terminate()
                proc.join(1)
        proc.close()

class Engine:
    def __init__(self,folder=LOCAL,driver=ddc):
        self.file=folder/'data.json'
        folder.mkdir(exist_ok=True,parents=True)
        self.lock=threading.RLock()
        self.lightlock=threading.Lock()
        self.driver=driver
        self.db={'prefs':default.copy(),'feed':[],'days':{},'saved':{},'sent':''}
        if self.file.is_file():
            self.db.update(json.loads(self.file.read_text(encoding='utf8')))
            self.db['prefs']={**default,**self.db['prefs']}
        self.p=self.db['prefs']
        self.hw={'value':None,'name':'外接显示器','error':'','code':''}
        self.events={'solar':'','feed':''}
        self.active=set()
        self.log=[]
        self.signal=threading.Event()
        self.lastCycle=''
        self.lastRead=0
        self.lastFetch={'solar':0,'feed':0}
        self.retry=0
        self.notify=lambda title,body:False
        self.run=True
        self.pending=set()
        self.memory()
    def persist(self):
        tmp=self.file.with_suffix('.tmp')
        tmp.write_text(json.dumps(self.db,ensure_ascii=False),encoding='utf8')
        tmp.replace(self.file)
    def memory(self):
        v=psutil.virtual_memory()
        t=int(time.time())
        with self.lock:
            self.mem=dict(percent=v.percent,used=round((v.total-v.available)/2**30,1),total=round(v.total/2**30,1))
            self.log=[x for x in self.log if t-x[0]<300]+[[t,v.percent]]
    def view(self):
        with self.lock:
            t=now(); d=self.db
            return dict(prefs=self.p.copy(),day=day(t),clock=t.strftime('%H:%M'),phase=phase(t,d['days']),
                days=d['days'],solarDate=d.get('solarDate',''),errors=self.events.copy(),pending=list(self.active),
                screen=self.hw.copy(),busy=self.lightlock.locked(),memory=self.mem,history=self.log,
                feed=d['feed'],feedDate=d.get('feedDate',''),feedTime=d.get('feedTime',''),kind=d.get('kind',''),
                sent=d['sent'],saved=[dict(id=k,lang=v['lang'],desc=v['desc'],count=len(v.get('docs',[])),
                  fetching=k in self.pending) for k,v in reversed(list(d['saved'].items()))])
    def refresh(self,force=False):
        t=now()
        with self.lock:
            for what in ['solar','feed']:
                if what in self.active:continue
                need=(self.db.get('solarDate')!=day(t) if what=='solar' else
                      self.db.get('feedDate')!=day(t) or (t.hour>=9 and self.db.get('feedTime','')<'09:00'))
                key=(day(t),what=='feed' and t.hour>=9)
                when,previous=self.lastFetch[what] or (0,None)
                if not force and (not need or (previous==key and time.monotonic()-when<600)):continue
                self.active.add(what)
                self.lastFetch[what]=(time.monotonic(),key)
                worker(self.fetch,what,t)
    def fetch(self,what,t):
        try:
            if what=='solar':
                data=sources.solar()
                if day(t) not in data:raise ValueError()
                patch=dict(days=data,solarDate=day(t))
            else:
                kind,items=sources.github(t.date())
                patch=dict(feed=items,feedDate=day(t),feedTime=t.strftime('%H:%M'),kind=kind)
            with self.lock:
                self.db.update(patch);self.persist()
                self.events[what]=''
        except Exception:
            logging.exception('fetch: %s',what)
            with self.lock:self.events[what]='暂时无法更新，已保留本地数据。'
        finally:
            with self.lock:self.active.discard(what)
            self.signal.set()
    def bookmark(self,name,save):
        with self.lock:
            saved=self.db['saved']
            if not save:
                saved.pop(name,None);self.persist();return
            if name not in saved:
                item=next((x for x in self.db['feed'] if x['id']==name),None)
                if not item:raise ValueError('请刷新今日精选')
                saved[name]={**item,'docs':[]};self.persist()
            if name in self.pending:return
            self.pending.add(name)
        worker(self.index,name)
    def index(self,name):
        try:
            docs=sources.readme(name)
            with self.lock:
                if name in self.db['saved'] and docs:
                    self.db['saved'][name]['docs']=docs;self.persist()
        except Exception:logging.warning('README unavailable: %s',name)
        finally:
            with self.lock:self.pending.discard(name)
    def summary(self,q):
        with self.lock:
            saved={k:v.copy() for k,v in reversed(list(self.db['saved'].items()))}
            model=self.p['model']
        return sources.summarize(saved,q,model)

    def configure(self,patch):
        for key,v in patch.items():
            if key not in ('light','dark','notify','auto','theme','model') or type(v)!=type(default[key]):
                raise ValueError('参数无效')
            if key in ('light','dark') and not 0<=v<=100:raise ValueError('预设亮度应为 0–100')
            if key=='theme' and v not in ('light','dark','auto'):raise ValueError()
            if key=='model' and len(v)>90:raise ValueError()
        with self.lightlock,self.lock:
            if patch.get('auto'):
                if not self.hw.get('code') or self.hw.get('error'): raise ValueError('请先检测可用显示器')
                self.p.update(code=self.hw['code'],pause='')
            self.p.update(patch)
            if patch.keys() & {'auto','light','dark'}:
                self.lastCycle='';self.retry=0
            self.persist()
        self.signal.set()
    def brightness(self,manual=None,detect=False,at=None):
        if manual is not None and (type(manual)!=int or not 0<=manual<=100): raise ValueError('亮度应为 0–100')
        with self.lightlock:
            t=at or now()
            p=self.p
            cycle=day(t)+phase(t,self.db['days'])
            wanted=target(t,p,self.db['days'])
            if manual is not None:
                if not self.hw.get('code'):raise ValueError('请先检测显示器')
                with self.lock:
                    p['pause']=day(t);self.persist()
                r=self.driver(manual,self.hw['code'])
            else:
                r=self.driver()
                if not r.get('error') and wanted is not None:
                    if r['code']!=p['code']:
                        r['error']='检测到其他显示器，自动调光已停用。请重新确认设备。'
                        with self.lock:
                            p['auto']=False;self.persist()
                    elif self.lastCycle==cycle and self.hw.get('value') is not None and self.hw['value']!=r['value']:
                        # An OSD adjustment made on the physical device wins too.
                        with self.lock:
                            p['pause']=day(t);self.persist()
                    elif self.lastCycle!=cycle:
                        if r['value']!=wanted: r=self.driver(wanted,p['code'])
                        if not r.get('error'): self.lastCycle=cycle
            with self.lock:
                self.hw={'code':'','name':'外接显示器','value':None,'error':'',**r}
                self.lastRead=time.monotonic()
                self.retry=self.lastRead+180 if r.get('error') else 0
            if manual is not None and r.get('error'):raise ValueError(r['error'])
    def tick(self):
        t=now()
        self.refresh()
        cycle=day(t)+phase(t,self.db['days'])
        change=target(t,self.p,self.db['days']) is not None and self.lastCycle!=cycle
        m=time.monotonic()
        if not self.lightlock.locked() and m>=self.retry and (not self.lastRead or change or
             m-self.lastRead>=(60 if self.p['auto'] else 180)):
            worker(self.brightness)
        with self.lock:
            if due(t,self.db) and getattr(self,'nextNotice',0)<m:
                self.nextNotice=m+120
                names=' · '.join(x['id'].split('/')[1][:18] for x in self.db['feed'])
                if self.notify('昼序 · 今日 GitHub 精选 5 项',names[:126]):
                    self.db['sent']=day(t);self.persist()
    def loop(self):
        last=0
        while self.run:
            try:
                if time.monotonic()-last>=3:
                    self.memory();last=time.monotonic()
                self.tick()
            except Exception:logging.exception('scheduler')
            self.signal.wait(3);self.signal.clear()
