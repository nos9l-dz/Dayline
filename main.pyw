if __name__ == '__main__':
    from multiprocessing import freeze_support
    freeze_support()

from core import *
import win32api,win32con as wc,win32gui as wg,webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.request import build_opener, ProxyHandler, Request

PORT=47653
HOST='127.0.0.1:'+str(PORT)
URL='http://'+HOST
META={'/':('index.html','text/html'),'/style.css':('style.css','text/css'),'/ui.js':('ui.js','application/javascript'),'/logo.png':('logo.png','image/png')}
def open_ui():
    for path in [os.environ['ProgramFiles']+r'\Google\Chrome\Application\chrome.exe',
                 os.environ['ProgramFiles(x86)']+r'\Microsoft\Edge\Application\msedge.exe']:
        if os.path.isfile(path):
            subprocess.Popen([path,'--app='+URL+'/', '--window-size=1210,860','--no-first-run'])
            return
    webbrowser.open(URL)

class Api(BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def reply(self,data,status=200,mime='application/json'):
        if not isinstance(data,bytes):data=json.dumps(data,ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header('Content-Type',mime+'; charset=utf-8')
        self.send_header('Content-Length',str(len(data)))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('Content-Security-Policy',"default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; form-action 'none'; base-uri 'none'")
        self.end_headers()
        try:self.wfile.write(data)
        except OSError:pass
    def valid(self):
        return self.headers.get('Host')==HOST and self.headers.get('X-Dayline')=='1' and self.headers.get('Origin',URL)==URL
    def do_GET(self):
        if self.headers.get('Host')==HOST and self.path in META:
            name,mime=META[self.path]
            return self.reply((HOME/name).read_bytes(),mime=mime)
        if self.valid() and self.path=='/api/state':return self.reply(engine.view())
        self.reply({},404)
    def do_POST(self):
        if not self.valid():return self.reply({},403)
        try:
            size=int(self.headers.get('Content-Length',0))
            if not 0<=size<=10000:raise ValueError()
            d=json.loads(self.rfile.read(size) or b'{}')
            if type(d)!=dict:raise ValueError()
            path=self.path
            if path=='/api/open': open_ui()
            elif path=='/api/brightness':
                if type(d.get('value'))!=int:raise ValueError()
                engine.brightness(d['value'])
            elif path=='/api/settings': engine.configure(d)
            elif path=='/api/refresh':engine.refresh(True)
            elif path=='/api/detect':engine.brightness(detect=True)
            elif path=='/api/bookmark':engine.bookmark(d['id'],d.get('save') is True)
            elif path=='/api/summary':return self.reply(engine.summary(str(d.get('q',''))[:300]))
            elif path=='/api/quit':
                self.reply({'ok':True});wg.PostMessage(tray.hwnd,wc.WM_CLOSE,0,0);return
            else:return self.reply({},404)
            self.reply(engine.view())
        except (ValueError,KeyError,TypeError) as ex:self.reply({'error':str(ex) or '请检查输入'},400)
        except Exception:
            logging.exception('POST failed');self.reply({'error':'操作失败，请稍后重试'},500)

class Tray:
    def __init__(self):
        c=wg.WNDCLASS()
        c.hInstance=win32api.GetModuleHandle(None)
        c.lpszClassName='DaylineWindow'
        c.lpfnWndProc={wc.WM_USER+20:self.event,wc.WM_DESTROY:self.shutdown,
            wc.WM_CLOSE:self.close,wc.WM_COMMAND:self.command,
            wg.RegisterWindowMessage('TaskbarCreated'):self.add}
        self.hwnd=wg.CreateWindow(wg.RegisterClass(c),'昼序',0,0,0,0,0,0,0,c.hInstance,None)
        self.icon=wg.LoadImage(0,str(HOME/'dayline.ico'),wc.IMAGE_ICON,0,0,wc.LR_LOADFROMFILE|wc.LR_DEFAULTSIZE)
        self.add()
    def add(self,*args):
        try:wg.Shell_NotifyIcon(wg.NIM_ADD,(self.hwnd,1,wg.NIF_ICON|wg.NIF_MESSAGE|wg.NIF_TIP,wc.WM_USER+20,self.icon,'昼序 Dayline · 左键打开，右键退出'))
        except Exception:logging.exception('tray')
        return 0
    def notify(self,title,body):
        try:
            wg.Shell_NotifyIcon(wg.NIM_MODIFY,(self.hwnd,1,wg.NIF_INFO,wc.WM_USER+20,self.icon,'昼序',body,10000,title,wg.NIIF_INFO))
            return True
        except Exception:logging.exception('notify');return False
    def command(self,h,m,w,l):
        if w==1:open_ui()
        if w==2:self.close(h)
        return 0
    def event(self,h,m,w,l):
        if l in (wc.WM_LBUTTONUP,0x405):open_ui()
        if l==wc.WM_RBUTTONUP:
            menu=wg.CreatePopupMenu()
            wg.AppendMenu(menu,wc.MF_STRING,1,'打开昼序')
            wg.AppendMenu(menu,wc.MF_STRING,2,'退出昼序')
            x,y=wg.GetCursorPos()
            wg.SetForegroundWindow(h)
            wg.TrackPopupMenu(menu,wc.TPM_LEFTALIGN,x,y,0,h,None)
            wg.PostMessage(h,wc.WM_NULL,0,0)
            wg.DestroyMenu(menu)
        return 0
    def close(self,h,*args):
        wg.DestroyWindow(h);return 0
    def shutdown(self,*args):
        engine.run=False;engine.signal.set()
        try:wg.Shell_NotifyIcon(wg.NIM_DELETE,(self.hwnd,1))
        finally:wg.PostQuitMessage(0)
        return 0

def self_test():
    """Use temporary data and a free loopback port, even if the tray app is running."""
    global HOST,URL,engine
    from tempfile import TemporaryDirectory
    with TemporaryDirectory() as folder:
        engine=Engine(Path(folder))
        engine.brightness()
        with ThreadingHTTPServer(('127.0.0.1',0),Api) as check:
            HOST='127.0.0.1:'+str(check.server_port)
            URL='http://'+HOST
            worker(check.serve_forever)
            client=build_opener(ProxyHandler({}))
            try:
                for path in META:
                    with client.open(URL+path,timeout=4) as reply:
                        if not reply.read(): raise RuntimeError(path)
                req=Request(URL+'/api/state',headers={'X-Dayline':'1'})
                with client.open(req,timeout=4) as reply:
                    view=json.load(reply)
                if not (HOME/'dayline.ico').is_file() or view['memory']['total']<=0:
                    raise RuntimeError('Missing icon or memory reading')
                if view['screen']['value'] is None: return 2
            finally:
                check.shutdown()
    return 0

if __name__=='__main__':
    if '--self-test' in sys.argv:
        sys.exit(self_test())
    LOCAL.mkdir(parents=True,exist_ok=True)
    from logging.handlers import RotatingFileHandler
    logging.basicConfig(handlers=[RotatingFileHandler(LOCAL/'dayline.log',maxBytes=160000,backupCount=1,encoding='utf8')],format='%(asctime)s %(message)s',level=logging.WARNING)
    try:
        try:
            import socket
            class Exclusive(ThreadingHTTPServer):
                allow_reuse_address=False
                def server_bind(self):
                    self.socket.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1)
                    super().server_bind()
            server=Exclusive(('127.0.0.1',PORT),Api)
        except OSError:
            build_opener(ProxyHandler({})).open(Request(URL+'/api/open',data=b'{}',headers={'X-Dayline':'1'}),timeout=5)
            sys.exit(0)
        engine=Engine()
        tray=Tray()
        engine.notify=tray.notify
        worker(server.serve_forever);worker(engine.loop)
        if '--background' not in sys.argv:open_ui()
        wg.PumpMessages()
        server.shutdown();server.server_close()
    except Exception as e:
        logging.exception('boot')
        wg.MessageBox(0,'启动遇到问题，请检查 47653 端口和本机数据目录。\n'+str(e),'昼序',wc.MB_ICONERROR)
