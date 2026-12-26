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
            db = sqlite3.connect(home/'state.db')
            db.executescript("""
                create table sessions(id,source,title,started_at,hidden);
                create table messages(id,session_id,timestamp,role,content,_compressed_summary);
                insert into sessions values(1,'desktop','Sample',1609459200,0),(2,'cron','Job',1609459200,0);
            """)
            t = datetime.fromisoformat('2024-02-29T23:30:00+00:00').timestamp()
            db.executemany('insert into messages values(?,?,?,?,?,?)', [
                (1,1,t,'user','Sketch a kite<memory-context>hidden',0),
                (2,1,t,'user','Sketch a kite<memory-context>hidden',0),
                (3,2,t,'user','Job',0),(4,1,t,'tool','Tool',0),
                (5,1,t,'user','Summary',1),(6,1,t+1,'assistant','Kite',0)])
            db.commit()
            db.close()
            app = FastAPI()
            app.include_router(api.router)
            client = TestClient(app)
            url = '/day?anchor=2025-03-01&tz=Asia/Tokyo'
            with patch.object(api,'HOME',home), patch.object(api,'get_hermes_home',return_value=home) as current:
                result = client.get(url)
                self.assertEqual(result.headers['cache-control'],'private, no-store')
                self.assertEqual(len(result.json()['groups'][0]['cards']),1)
                self.assertEqual([m['text'] for m in client.get(url+'&detail=2024:0').json()['turns']],['Sketch a kite','Kite'])
                self.assertFalse(client.get(url.replace('Asia/Tokyo','UTC')).json()['groups'])
                self.assertEqual(client.get(url.replace('Asia/Tokyo','../bad')).status_code,400)
                current.return_value = home/'other'
                self.assertEqual(client.get(url).status_code,403)

    def test_overlap(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            a, b = home/'a.md', home/'b.md'
            prefix = '---\ntitle: Sample\n---\n# Sample\n## User _2021-01-01T00:00:00Z_\nHello\n'
            a.write_text(prefix+'## Assistant _2021-01-01T00:00:01Z_ `model-a`\nHi')
            b.write_text(prefix+'## Assistant _2021-01-01T00:00:02Z_ `model-b`\nHi\n## User _2021-01-01T00:00:03Z_\nMore')
            self.assertEqual([r for _,r,_ in api.parse(a)], ['user','assistant'])
            rows = list(api.archived_day([a,b],api.date(2021,1,1),api.ZoneInfo('UTC')))
            self.assertEqual(len(rows),1)
            self.assertEqual(rows[0][1],'Sample')
            self.assertEqual([s for _,_,s in rows[0][2]],['Hello','Hi','More'])

    def test_import(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)/'sample.md'
            p.write_text('# Sample\n## User _2021-01-01T00:00:00Z_\nHello\n')
            self.assertEqual(next(api.parse(p))[1],'user')
