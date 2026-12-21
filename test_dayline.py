"""Offline checks. Never opens a real display or shows a notification."""
from core import Engine, TZ, target, due, phase, sources
from datetime import datetime
import unittest,tempfile
from pathlib import Path
from unittest.mock import patch

def at(h,m=0,d=21):return datetime(2026,12,d,h,m,tzinfo=TZ)
class Checks(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.writes=[]
        self.value=40
        def driver(v=None,code=None):
            if v is not None:
                self.writes.append(v);self.value=v
            return dict(value=self.value,code='mock',name='test',error='')
        self.e=Engine(Path(self.tmp.name),driver)
        self.e.db['days']={str(at(0,d=i).date()):['07:32','16:52'] for i in range(21,28)}
        self.e.brightness(at=at(9))
        self.assertEqual(self.writes,[])
        self.e.configure({'auto':True})
    def test_transitions(self):
        for t in [at(7,31),at(7,32),at(16,51),at(16,52),at(17)]:self.e.brightness(at=t)
        self.assertEqual(self.writes,[30,60,30])
    def test_midnight_and_restart(self):
        self.e.brightness(42,at=at(10))
        self.e.brightness(at=at(23,59))
        self.assertEqual(self.writes,[42])
        e=Engine(self.e.file.parent,self.e.driver)
        e.brightness(at=at(23,59))
        e.brightness(at=at(0,d=22))
        self.assertEqual(self.writes,[42,30])
        self.assertEqual(len(e.db['days']),7)
    def test_physical_adjust(self):
        self.e.brightness(at=at(8));self.value=51
        self.e.brightness(at=at(10));self.e.brightness(at=at(18))
        self.assertEqual(self.writes,[60])
        self.assertEqual(self.e.p['pause'],'2026-12-21')
    def test_expired(self):
        self.e.brightness(at=at(12,d=28))
        self.assertFalse(self.writes)
    def test_notification(self):
        d=self.e.db;d.update(feed=[{}]*5,feedDate='2026-12-21',feedTime='09:00')
        self.assertFalse(due(at(8,59),d));self.assertTrue(due(at(9),d));self.assertTrue(due(at(22),d))
        d['sent']='2026-12-21'
        self.assertFalse(due(at(22),d));self.assertFalse(due(at(12,d=22),d))
    def test_morning_feed_rollover(self):
        self.e.db.update(feedDate='',solarDate='2026-12-21')
        fake=[dict(id='test/project'+str(i)) for i in range(5)]
        with patch('core.worker',side_effect=lambda f,*a:f(*a)),patch('sources.github',return_value=('trending',fake)):
            with patch('core.now',return_value=at(8,59)):self.e.refresh()
            self.assertFalse(due(at(9),self.e.db))
            with patch('core.now',return_value=at(9)):self.e.refresh()
            self.assertTrue(due(at(9),self.e.db))
    def test_device_change(self):
        self.e.driver=lambda *a:dict(value=96,code='other')
        self.e.brightness(at=at(10))
        self.assertFalse(self.e.p['auto'])
        self.assertEqual(self.writes,[])
    def test_offline(self):
        before=self.e.db['days'].copy()
        with self.assertLogs(level='ERROR'),patch('sources.solar',side_effect=TimeoutError()):
            self.e.fetch('solar',at(9))
        self.assertEqual(before,self.e.db['days'])
        self.assertEqual(target(at(10),self.e.p,self.e.db['days']),60)
    def test_failure(self):
        self.e.driver=lambda *a:{'error':'HDR'}
        self.e.brightness(at=at(12))
        self.assertEqual(self.e.hw['error'],'HDR')
        self.assertIsNone(self.e.hw['value'])
        self.assertEqual(self.e.lastCycle,'')
    def test_invalid(self):
        for n in [-1,101,True,'40']:
            with self.assertRaises(ValueError):self.e.brightness(n)
    def test_retrieval(self):
        saved={'demo/a':dict(desc='local offline knowledge',lang='C',docs=['text retrieval with RAG']),
               'demo/b':dict(desc='camera device',lang='C',docs=[])}
        r=sources.summarize(saved,'知识库')
        self.assertEqual([x['id'] for x in r['hits']],['demo/a'])
        self.assertEqual(sources.summarize(saved,'unmatched')['hits'],[])
    def test_rag(self):
        class Client:
            def open(self,*args,**kw):
                import io
                return io.BytesIO(b'{"message":{"content":"Demo [1]"}}')
        with patch.object(sources,'build_opener',return_value=Client()):
            r=sources.summarize({'demo/a':dict(desc='retrieval',lang='C')},'','mock')
            self.assertIn('RAG',r['mode'])
            self.assertEqual(r['answer'],'Demo [1]')
if __name__=='__main__':unittest.main()
