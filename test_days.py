import tempfile
import sqlite3
import unittest
from pathlib import Path
from unittest.mock import patch
from datetime import datetime
from fastapi import FastAPI
from fastapi.testclient import TestClient
from dashboard import plugin_api as api


class Days(unittest.TestCase):
    def test_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp).resolve()
            (home/'on-this-day').mkdir()
            (home/'on-this-day'/'include-chatgpt').touch()
            db = sqlite3.connect(home/'state.db')
            db.executescript("""
                create table sessions(id,source,title,started_at,hidden);
                create table messages(id,session_id,timestamp,role,content,_compressed_summary,active);
                insert into sessions values(1,'chatgpt','Sample',1609459200,0),(2,'cron','Job',1609459200,0);
            """)
            t = datetime.fromisoformat('2024-02-29T23:30:00+00:00').timestamp()
            db.executemany('insert into messages values(?,?,?,?,?,?,?)', [
                (1,1,t,'user','Sketch a kite\n@image:/data/images/kite.png<memory-context>hidden',0,1),
                (2,1,t,'user','Sketch a kite<memory-context>hidden',0,1),
                (3,2,t,'user','Job',0,1),(4,1,t,'tool','Tool',0,1),(7,1,t+2,'assistant','Rewound reply',0,0),(8,1,t+3,'assistant','MEDIA:/data/attachments/kite.pdf',0,1),
                (5,1,t,'user','Summary',1,1),(6,1,t+1,'assistant','Kite',0,1)])
            db.commit()
            db.close()
            app = FastAPI()
            app.include_router(api.router)
            client = TestClient(app)
            url = '/day?anchor=2025-03-01&tz=Asia/Tokyo'
            with patch.object(api,'HOME',home), patch.object(api,'get_hermes_home',return_value=home) as current:
                result = client.get(url)
                self.assertEqual(result.headers['cache-control'],'private, no-store')
                self.assertEqual(result.json()['groups'][0]['cards'][0]['source'],'chatgpt')
                self.assertEqual(len(result.json()['groups'][0]['cards']),1)
                self.assertEqual([m['text'] for m in client.get(url+'&detail=2024:0').json()['turns']],['Sketch a kite','Kite'])
                self.assertTrue(client.get(url+'&detail=2024:0').json()['title'])
                self.assertFalse(client.get(url.replace('Asia/Tokyo','UTC')).json()['groups'])
                self.assertEqual(client.get(url.replace('Asia/Tokyo','../bad')).status_code,400)
                current.return_value = home/'other'
                self.assertEqual(client.get(url).status_code,403)
