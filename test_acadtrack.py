"""Automated regression, authorization, PDF and Streamlit flow tests."""
import math
import random
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core import (Database, Student, Subject, StudentReport, SimpleStudentReport,
                  DetailedStudentReport, User, summarize, subject_averages, password_hash)
from pdf_report import generate_pdf

ADMIN = User("admin", "admin")
ALICE = User("A01", "student", "A01")
PASSWORD = "test-only-password"


def legacy_student(reg,name,m1,m2,m3,semester=1):
    return Student(reg,name,[Subject(f"SUB{i}",f"Subject {i}",m) for i,m in enumerate((m1,m2,m3),1)],semester)


class CalculationTests(unittest.TestCase):
    def test_invalid_marks(self):
        for index in range(3):
            for v in (-1, 101, 3.5, "90", True):
                marks = [80]*3
                marks[index] = v
                with self.subTest(marks=marks), self.assertRaises(ValueError):
                    legacy_student("A01", "Alice", *marks)

    def test_invalid_semester_and_blank_fields(self):
        for sem in (0, 9, 1.5, True):
            with self.assertRaises(ValueError):
                legacy_student("A", "Alice", 80,80,80,sem)
        for reg,name in ((" ","Alice"),("A"," ")):
            with self.assertRaises(ValueError):
                legacy_student(reg,name,80,80,80)

    def test_report_overriding(self):
        record = legacy_student("A01","Alice",90,80,70,2).to_record()
        simple = SimpleStudentReport().generate_report(record)
        detailed = DetailedStudentReport().generate_report(record)
        self.assertEqual(simple["Grade"], "A+")
        self.assertEqual(detailed["Total Marks"], "240/300")
        self.assertEqual(detailed["Average Marks"], "80.00")
        self.assertNotIn("Total Marks", simple)
        self.assertEqual(detailed["Semester"], 2)
        self.assertIsInstance(SimpleStudentReport(), StudentReport)
        with self.assertRaises(TypeError):
            StudentReport()

    def test_pdf(self):
        data = generate_pdf(legacy_student("A01","Alice & Bob <test>",90,80,70,2).to_record())
        self.assertTrue(data.startswith(b"%PDF-"))
        self.assertTrue(data.rstrip().endswith(b"%%EOF"))
        self.assertGreater(len(data), 1000)


def calc_case(marks):
    def test(self):
        s = legacy_student("A01","Alice",*marks)
        expected_total = sum(marks)
        expected_grade = next(g for t,g in [(270,"O"),(240,"A+"),(210,"A"),(180,"B+"),(150,"B"),(0,"F")] if expected_total >= t)
        self.assertEqual(s.calculate_total(), expected_total)
        self.assertTrue(math.isclose(s.calculate_percentage(), 100*expected_total/300))
        self.assertTrue(math.isclose(s.calculate_average(), expected_total/3))
        self.assertEqual(s.calculate_grade(), expected_grade)
    return test

for total in range(301):
    setattr(CalculationTests,f"test_total_{total:03d}",calc_case((min(total,100),min(max(total-100,0),100),max(total-200,0))))
rng = random.Random(42)
for i in range(100):
    setattr(CalculationTests,f"test_random_{i:03d}",calc_case(tuple(rng.randrange(101) for _ in range(3))))


class DatabaseTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db = Database(Path(self.tmp.name)/"test.db")
        self.db.initialize()

    def add_results(self):
        self.db.save_student(ADMIN,legacy_student("A01","Alice",90,80,70,1))
        self.db.save_student(ADMIN,legacy_student("A01","Alice",100,100,100,2))
        self.db.save_student(ADMIN,legacy_student("B01","Bob",20,30,40,1))

    def test_admin_auth_and_hash(self):
        self.assertFalse(self.db.admin_exists())
        self.db.setup_admin(PASSWORD)
        self.assertTrue(self.db.admin_exists())
        self.assertEqual(self.db.authenticate("ADMIN",PASSWORD),ADMIN)
        self.assertIsNone(self.db.authenticate("admin","wrong"))
        self.assertIsNone(self.db.authenticate("unknown",PASSWORD))
        with self.db.connection() as conn:
            digest = conn.execute("SELECT password_hash FROM users").fetchone()[0]
        self.assertNotIn(PASSWORD,digest)
        with self.assertRaises(ValueError):
            self.db.setup_admin(PASSWORD)

    def test_student_login_and_reset(self):
        self.db.set_student_account(ADMIN,"A01",PASSWORD)
        self.assertEqual(self.db.authenticate("A01",PASSWORD), ALICE)
        self.db.set_student_account(ADMIN,"A01","new-test-password")
        self.assertIsNone(self.db.authenticate("A01",PASSWORD))
        self.assertEqual(self.db.authenticate("A01","new-test-password"),ALICE)

    def test_reject_weak_password_and_reserved_username(self):
        with self.assertRaises(ValueError):
            self.db.setup_admin("short")
        with self.assertRaises(ValueError):
            self.db.set_student_account(ADMIN,"admin",PASSWORD)

    def test_student_permissions(self):
        self.add_results()
        self.assertEqual(len(self.db.get_results(ALICE)),2)
        with self.assertRaises(PermissionError):
            self.db.get_results(ALICE,"B01")
        with self.assertRaises(PermissionError):
            self.db.save_student(ALICE,legacy_student("A01","Alice",90,90,90))
        with self.assertRaises(PermissionError):
            self.db.set_student_account(ALICE,"B01",PASSWORD)

    def test_semester_unique_key_and_update(self):
        self.add_results()
        self.db.save_student(ADMIN,legacy_student("A01","Alice",80,80,80,1))
        self.assertEqual(len(self.db.get_results(ADMIN,"A01")),2)
        self.assertEqual(self.db.get_results(ADMIN,"A01",1)[0]["total"],240)
        self.assertEqual(self.db.get_results(ADMIN,"A01",2)[0]["total"],300)
        self.assertEqual(len(self.db.get_results(ADMIN,semester=1)),2)

    def test_reopen_and_parameterized_query(self):
        self.add_results()
        self.db.initialize()
        self.assertEqual(len(Database(self.db.path).get_results(ADMIN)),3)
        self.assertEqual(self.db.get_results(ADMIN,"' OR 1=1 --"),[])

    def test_sql_constraint(self):
        self.add_results()
        with self.assertRaises(sqlite3.IntegrityError), self.db.connection() as c:
            c.execute("UPDATE subject_marks SET marks=maximum+1")

    def test_analytics(self):
        self.add_results()
        stats = summarize(self.db.get_results(ADMIN))
        self.assertEqual(stats["students"],2)
        self.assertEqual(stats["records"],3)
        self.assertAlmostEqual(stats["average"],70)
        self.assertAlmostEqual(stats["pass_rate"],200/3)
        self.assertEqual(stats["grades"]["F"],1)
        self.assertEqual(summarize([])["average"],0)

    def test_legacy_migration(self):
        path = Path(self.tmp.name)/"legacy.db"
        with sqlite3.connect(path) as c:
            c.execute("CREATE TABLE student_results(register_number TEXT PRIMARY KEY,name TEXT,mark1 INTEGER,mark2 INTEGER,mark3 INTEGER,total INTEGER,percentage REAL,grade TEXT)")
            c.execute("INSERT INTO student_results VALUES ('A01','Alice',90,80,70,240,80,'A+')")
        old = Database(path)
        old.initialize()
        self.assertEqual(old.get_results(ADMIN)[0]["semester"],1)
        old.save_student(ADMIN,legacy_student("A01","Alice",100,100,100,1))
        old.initialize()
        self.assertEqual(old.get_results(ADMIN)[0]["total"],300)
        with old.connection() as c:
            self.assertEqual(c.execute("SELECT total FROM student_results").fetchone()[0],240)


class DynamicSubjectTests(unittest.TestCase):
    def test_weighted_percentage(self):
        s=Student("A","Alice",[Subject("PY","Python",90,100),Subject("LAB","Lab",25,50)])
        self.assertEqual(s.calculate_total(),115)
        self.assertEqual(s.calculate_maximum(),150)
        self.assertAlmostEqual(s.calculate_percentage(),100*115/150)
        self.assertEqual(s.calculate_grade(),"A")
        self.assertEqual(s.calculate_average(),57.5)

    def test_single_subject(self):
        s=Student("A","Alice",[Subject("X","Lab",25,50)])
        self.assertEqual(s.calculate_percentage(),50)
        self.assertEqual(s.calculate_grade(),"B")

    def test_one_hundred_subjects_and_pdf(self):
        s=Student("A","Alice",[Subject(f"S{i}",f"Course {i}",50,50) for i in range(100)])
        self.assertEqual(s.calculate_total(),5000)
        self.assertEqual(s.calculate_percentage(),100)
        self.assertEqual(s.calculate_grade(),"O")
        self.assertTrue(generate_pdf(s.to_record()).startswith(b"%PDF-"))

    def test_duplicate_codes(self):
        with self.assertRaisesRegex(ValueError,"unique"):
            Student("A","Alice",[Subject(" py ","Python",90),Subject("PY","Python lab",10)])

    def test_empty_and_excessive_subjects(self):
        for subjects in ([],[Subject(f"S{i}",f"Course {i}",1,1) for i in range(101)]):
            with self.assertRaises(ValueError):
                Student("A","Alice",subjects)

    def test_invalid_subject_details(self):
        for args in [("","Lab",1,10),("X","",1,10),("X","Lab",5,0),
                     ("X","Lab",51,50),("X","Lab",-1,50),("X","Lab",1,2.5)]:
            with self.assertRaises(ValueError):
                Subject(*args)

    def test_subject_analytics_normalizes_maximum(self):
        a=Student("A","Alice",[Subject("PY","Python",50,50)]).to_record()
        b=Student("B","Bob",[Subject("PY","Python",50,100)]).to_record()
        self.assertEqual(subject_averages([a,b]),[{"Subject":"PY — Python","Average %":75}])

    def test_dynamic_database_update_isolated(self):
        with tempfile.TemporaryDirectory() as tmp:
            db=Database(Path(tmp)/"dynamic.db")
            db.initialize()
            db.save_student(ADMIN,Student("A","Alice",[Subject("S1","One",50,50),Subject("S2","Two",60)],1))
            db.save_student(ADMIN,Student("A","Alice",[Subject("S1","One",25,50)],2))
            expected=db.save_student(ADMIN,Student("A","Alice",[Subject("NEW","New",70)],1))
            self.assertEqual(db.get_results(ADMIN,"A",1),[expected])
            self.assertEqual(db.get_results(ADMIN,"A",2)[0]["total"],25)
            self.assertEqual(len(db.get_results(ADMIN,"A")),2)
            with db.connection() as c:
                self.assertEqual(c.execute("SELECT COUNT(*) FROM subject_marks").fetchone()[0],2)

    def test_v2_migration_preserves_semester_and_users(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"v2.db"
            with sqlite3.connect(path) as c:
                c.execute("CREATE TABLE users(username TEXT PRIMARY KEY COLLATE NOCASE,password_hash TEXT NOT NULL,role TEXT NOT NULL,register_number TEXT UNIQUE)")
                c.execute("INSERT INTO users VALUES ('admin',?,'admin',NULL)", (password_hash(PASSWORD),))
                c.execute("INSERT INTO users VALUES ('A01',?,'student','A01')", (password_hash(PASSWORD),))
                c.execute("CREATE TABLE semester_results(register_number TEXT,name TEXT,semester INTEGER,mark1 INTEGER,mark2 INTEGER,mark3 INTEGER,total INTEGER,percentage REAL,grade TEXT,PRIMARY KEY(register_number,semester))")
                c.execute("INSERT INTO semester_results VALUES ('A01','Alice',4,80,90,100,270,90,'O')")
                c.execute("CREATE TABLE student_results(register_number TEXT,name TEXT,mark1 INTEGER,mark2 INTEGER,mark3 INTEGER,total INTEGER,percentage REAL,grade TEXT)")
                c.execute("INSERT INTO student_results VALUES ('A01','Alice',5,5,5,15,5,'F')")
            db=Database(path)
            db.initialize()
            db.initialize()
            self.assertTrue(db.admin_exists())
            self.assertEqual(db.authenticate("admin",PASSWORD),ADMIN)
            result=db.get_results(ALICE)[0]
            self.assertEqual(result["semester"],4)
            self.assertEqual(result["total"],270)
            self.assertEqual(result["subjects"][0]["code"],"SUB1")
            self.assertEqual(len(db.get_results(ALICE)),1)
            self.assertEqual(db.authenticate("A01",PASSWORD),ALICE)
            with db.connection() as c:
                self.assertEqual(c.execute("SELECT COUNT(*) FROM semester_results").fetchone()[0],1)



class PublicationTests(unittest.TestCase):
    def test_draft_visibility_and_publish(self):
        with tempfile.TemporaryDirectory() as tmp:
            db=Database(Path(tmp)/"publication.db")
            db.initialize()
            student=Student("A01","Alice",[Subject("IT01","Python",85)],1)
            db.save_student(ADMIN,student,status="draft")
            self.assertEqual(db.get_results(ALICE),[])
            self.assertEqual(db.get_results(ALICE,status="draft"),[])
            self.assertEqual(db.get_results(ADMIN,status="draft")[0]["status"],"draft")
            with self.assertRaises(PermissionError):
                db.publish_result(ALICE,"A01",1)
            db.publish_result(ADMIN,"A01",1)
            self.assertEqual(db.get_results(ALICE)[0]["status"],"published")
            self.assertEqual(db.get_results(ALICE)[0]["total"],85)
            db.save_student(ADMIN,student,status="draft")
            self.assertEqual(db.get_results(ALICE),[])

    def test_v3_upgrade_defaults_to_published(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"v3.db"
            with sqlite3.connect(path) as c:
                c.execute("CREATE TABLE academic_results(register_number TEXT,name TEXT,semester INTEGER,PRIMARY KEY(register_number,semester))")
                c.execute("CREATE TABLE subject_marks(register_number TEXT,semester INTEGER,code TEXT,name TEXT,marks INTEGER,maximum INTEGER,position INTEGER,PRIMARY KEY(register_number,semester,code))")
                c.execute("INSERT INTO academic_results VALUES ('A01','Alice',3)")
                c.execute("INSERT INTO subject_marks VALUES ('A01',3,'IT01','Python',90,100,1)")
            db=Database(path)
            db.initialize()
            db.initialize()
            self.assertEqual(db.get_results(ALICE)[0]["status"],"published")
            self.assertEqual(db.get_results(ALICE)[0]["total"],90)

    def test_account_listing_permissions(self):
        with tempfile.TemporaryDirectory() as tmp:
            db=Database(Path(tmp)/"accounts.db")
            db.initialize()
            db.set_student_account(ADMIN,"A01",PASSWORD)
            self.assertEqual(db.list_student_accounts(ADMIN),[{"username":"A01","register_number":"A01"}])
            with self.assertRaises(PermissionError):
                db.list_student_accounts(ALICE)


class StreamlitTests(unittest.TestCase):
    def test_admin_and_student_workflow(self):
        from streamlit.testing.v1 import AppTest
        with tempfile.TemporaryDirectory() as tmp:
            db = Database(Path(tmp)/"ui.db")
            db.initialize()
            db.setup_admin(PASSWORD)
            with patch("core.Database", return_value=db):
                at = AppTest.from_file(str(Path(__file__).with_name("app.py")), default_timeout=20).run()
                self.assertEqual(len(at.exception),0)
                at.text_input[0].set_value("admin")
                at.text_input[1].set_value(PASSWORD)
                at.button[0].click().run()
                self.assertEqual(len(at.exception),0)
                at.sidebar.radio[0].set_value("Marks Entry").run()
                at.text_input[0].set_value("A01")
                at.selectbox[0].set_value(2)
                at.run()
                self.assertEqual(len(at.number_input),5)
                self.assertEqual([w.label for w in at.number_input],[f"Marks for IT20{i}" for i in range(1,6)])
                at.text_input(key="entry_A01_2_name").set_value("Alice")
                next(b for b in at.button if b.label=="Save result").click().run()
                self.assertIn("all five subjects",at.error[0].value)
                self.assertEqual(db.get_results(ADMIN),[])
                for i,mark in enumerate((90,80,70,95,90)):
                    at.number_input(key=f"entry_A01_2_{i}_mark").set_value(mark)
                next(b for b in at.button if b.label=="Save result").click().run()
                self.assertEqual(len(at.exception),0)
                record=db.get_results(ADMIN)[0]
                self.assertEqual(record["semester"],2)
                self.assertEqual(len(record["subjects"]),5)
                self.assertEqual(record["subjects"][1]["name"],"Object-Oriented Programming")
                self.assertEqual(record["total"],425)
                self.assertEqual(record["maximum"],500)
                at.sidebar.radio[0].set_value("Dashboard").run()
                self.assertEqual(len(at.exception),0)
                self.assertEqual(len(at.metric),4)
                at.sidebar.radio[0].set_value("Marks Entry").run()
                at.text_input[0].set_value("A01")
                at.selectbox[0].set_value(2)
                at.run()
                self.assertEqual(len(at.number_input),5)
                self.assertEqual(at.number_input(key="entry_A01_2_4_mark").value,90)
                at.number_input(key="entry_A01_2_4_mark").set_value(100)
                next(b for b in at.button if b.label=="Save result").click().run()
                self.assertEqual(len(at.exception),0)
                self.assertEqual(db.get_results(ADMIN)[0]["total"],435)
                at.sidebar.radio[0].set_value("View Results").run()
                self.assertEqual(len(at.exception),0)
                self.assertEqual(len(at.get("download_button")),0)
                next(b for b in at.button if b.label=="Publish result").click().run()
                self.assertEqual(len(at.exception),0)
                self.assertEqual(db.get_results(ADMIN)[0]["status"],"published")
                self.assertEqual(len(at.get("download_button")),1)
                at.sidebar.radio[0].set_value("Student Accounts").run()
                for widget,value in zip(at.text_input,("A01",PASSWORD,"mismatched-password")):
                    widget.set_value(value)
                next(b for b in at.button if b.label=="Create / reset login").click().run()
                self.assertEqual(at.error[0].value,"Passwords do not match.")
                self.assertEqual(at.text_input(key="account_reg").value,"A01")
                at.text_input(key="account_confirm").set_value(PASSWORD)
                next(b for b in at.button if b.label=="Create / reset login").click().run()
                self.assertEqual(len(at.exception),0)
                self.assertIn("saved and verified",at.success[0].value)
                self.assertEqual(at.text_input(key="account_reg").value,"A01")
                self.assertEqual(at.text_input(key="account_password").value,"")
                db.save_student(ADMIN,legacy_student("B01","Bob",100,100,100))
                at.sidebar.radio[0].set_value("Dashboard").run()
                self.assertEqual(len(at.exception),0)
                self.assertEqual(len(at.metric),4)
                at.sidebar.button[0].click().run()
                at.text_input[0].set_value("A01")
                at.text_input[1].set_value(PASSWORD)
                at.button[0].click().run()
                self.assertEqual(len(at.exception),0)
                self.assertEqual(at.sidebar.radio[0].options,["My Results"])
                at.sidebar.radio[0].set_value("My Results").run()
                self.assertEqual(len(at.exception),0)
                self.assertEqual(len(at.dataframe[0].value),1)
                self.assertEqual(at.dataframe[0].value.iloc[0]["Register number"],"A01")
                report=next(r for r in at.radio if r.label=="Report format")
                self.assertEqual(report.options,["Simple Report","Detailed Report"])
                report.set_value("Detailed Report").run()
                self.assertEqual(len(at.exception),0)
                self.assertEqual(len(at.dataframe[1].value),5)

    def test_every_semester_has_five_presets_and_old_result_is_preserved(self):
        from streamlit.testing.v1 import AppTest
        with tempfile.TemporaryDirectory() as tmp:
            db=Database(Path(tmp)/"ui.db")
            db.initialize()
            db.setup_admin(PASSWORD)
            old=db.save_student(ADMIN,legacy_student("A01","Alice",80,90,70))
            with patch("core.Database",return_value=db):
                at=AppTest.from_file(str(Path(__file__).with_name("app.py")),default_timeout=20).run()
                at.text_input[0].set_value("admin")
                at.text_input[1].set_value(PASSWORD)
                at.button[0].click().run()
                at.sidebar.radio[0].set_value("Marks Entry").run()
                at.text_input[0].set_value("A01").run()
                self.assertTrue(next(b for b in at.button if b.label=="Save result").disabled)
                self.assertEqual(db.get_results(ADMIN),[old])
                for semester in range(1,9):
                    at.selectbox[0].set_value(semester).run()
                    self.assertEqual(len(at.exception),0)
                    self.assertEqual(len(at.number_input),5)
                    self.assertEqual([w.label for w in at.number_input],[f"Marks for IT{semester}0{i}" for i in range(1,6)])
                    self.assertTrue(all(w.value is None for w in at.number_input))
                    self.assertEqual(db.get_results(ADMIN),[old])


if __name__ == "__main__":
    unittest.main()
