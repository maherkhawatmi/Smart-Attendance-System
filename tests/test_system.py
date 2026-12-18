import importlib.util
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from datetime import datetime
from contextlib import closing
from openpyxl import load_workbook
from database import db_manager as db
from reports import excel_exporter as exporter

class DatabaseTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / 'database' / 'attendance.db'
        self.path.parent.mkdir()
        self.patcher = patch.object(db, 'DB_PATH', str(self.path))
        self.patcher.start()
        self.addCleanup(self.patcher.stop)
        db.init_db()

    def test_demo_seed(self):
        with closing(db.get_connection()) as conn, conn:
            self.assertEqual(conn.execute('SELECT COUNT(*) FROM students').fetchone()[0], 10)
            self.assertEqual(conn.execute('SELECT COUNT(*) FROM courses').fetchone()[0], 5)
            self.assertEqual(conn.execute('SELECT COUNT(*) FROM rfid_cards').fetchone()[0], 4)
        db.init_db()
        with closing(db.get_connection()) as conn, conn:
            self.assertEqual(conn.execute('SELECT COUNT(*) FROM students').fetchone()[0], 10)

    def test_duplicate_attendance_constraint(self):
        with closing(db.get_connection()) as conn, conn:
            sid = conn.execute("INSERT INTO attendance_sessions(course_id,week_number,session_date) VALUES(1,1,DATE('now'))").lastrowid
            conn.execute("INSERT INTO attendance_records(session_id,student_id,scan_timestamp) VALUES(?,1,?)",(sid,datetime.now().isoformat(' ')))
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute("INSERT INTO attendance_records(session_id,student_id,scan_timestamp) VALUES(?,1,?)",(sid,datetime.now().isoformat(' ')))

    def test_foreign_key_constraint(self):
        with closing(db.get_connection()) as conn, conn:
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute("INSERT INTO course_enrollments(course_id,student_id) VALUES(1,99999)")

    def test_excel_export_open_and_closed_sessions(self):
        with closing(db.get_connection()) as conn, conn:
            sid=conn.execute("INSERT INTO attendance_sessions(course_id,week_number,session_date,is_finalized) VALUES(1,1,DATE('now'),0)").lastrowid
            conn.execute("INSERT INTO attendance_records(session_id,student_id,scan_timestamp) VALUES(?,1,'2026-01-01 09:00:00')", (sid,))
            conn.execute("INSERT INTO attendance_sessions(course_id,week_number,session_date,is_finalized) VALUES(1,2,DATE('now'),1)")
        out=Path(self.temp.name)/'demo.xlsx'
        with patch.object(exporter,'__file__',str(Path(self.temp.name)/'reports'/'excel_exporter.py')):
            # The exporter resolves its sibling database directory from __file__.
            (Path(self.temp.name)/'reports').mkdir()
            ok,msg=exporter.export_course_attendance_to_excel(1,str(out))
        self.assertTrue(ok,msg)
        wb=load_workbook(out); self.addCleanup(wb.close)
        ws=wb.active
        self.assertEqual(ws['C4'].value,'Present (09:00)')
        self.assertEqual(ws['C5'].value,'Open')
        self.assertEqual(ws['D5'].value,'Absent')
        self.assertEqual(ws.max_column,19)

    @unittest.skipUnless(importlib.util.find_spec('flask'), 'Flask not installed')
    def test_scan_api(self):
        from backend.app import app
        client=app.test_client()
        def scan(uid): return client.post('/api/scan',json={'card_uid':uid})
        self.assertEqual(scan('DE AD BE 01').status_code,400)
        with closing(db.get_connection()) as conn, conn:
            conn.execute("INSERT INTO attendance_sessions(course_id,week_number,session_date) VALUES(2,1,DATE('now'))")
        self.assertEqual(scan('FF FF FF FF').status_code,404)
        self.assertEqual(scan('DE AD BE 04').status_code,403)
        self.assertEqual(scan('de ad be 01').status_code,200)
        self.assertEqual(scan('DE AD BE 01').status_code,409)
        self.assertEqual(client.post('/api/scan',json={'card_uid':None}).status_code,400)

if __name__=='__main__': unittest.main()
