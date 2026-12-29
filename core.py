"""AcadTrack domain logic, authorization and SQLite persistence."""
import hashlib
import hmac
import secrets
import sqlite3
from abc import ABC, abstractmethod
from collections import Counter
from contextlib import contextmanager
from dataclasses import dataclass, asdict
from pathlib import Path

DB_PATH = Path(__file__).with_name("student_results.db")
ROUNDS = 600_000
SEMESTERS = tuple(range(1, 9))


def clean_text(value, label, limit=100):
    value = value.strip()
    if not value or len(value) > limit or any(ord(c) < 32 for c in value):
        raise ValueError(f"{label} must contain 1–{limit} printable characters.")
    return value


@dataclass(frozen=True)
class Subject:
    code: str
    name: str
    marks: int
    maximum: int = 100

    def __post_init__(self):
        object.__setattr__(self, "code", clean_text(self.code, "Subject code", 30).upper())
        object.__setattr__(self, "name", clean_text(self.name, "Subject name"))
        if type(self.maximum) is not int or not 1 <= self.maximum <= 10000:
            raise ValueError("Maximum marks must be a whole number from 1 to 10,000.")
        if type(self.marks) is not int or not 0 <= self.marks <= self.maximum:
            raise ValueError(f"{self.code}: marks must be a whole number from 0 to {self.maximum}.")


class Student:
    """One student result containing a variable-length collection of subjects."""
    def __init__(self, register_number, name, subjects, semester=1):
        self.register_number = clean_text(register_number, "Register number", 40)
        self.name = clean_text(name, "Name")
        if type(semester) is not int or semester not in SEMESTERS:
            raise ValueError("Semester must be 1–8.")
        self.semester = semester
        self.subjects = tuple(subjects)
        if not 1 <= len(self.subjects) <= 100:
            raise ValueError("Enter 1–100 subjects per semester.")
        if not all(isinstance(s, Subject) for s in self.subjects):
            raise ValueError("Every subject must be a valid Subject.")
        if len({s.code for s in self.subjects}) != len(self.subjects):
            raise ValueError("Subject codes must be unique within a result.")

    def calculate_total(self):
        return sum(s.marks for s in self.subjects)

    def calculate_maximum(self):
        return sum(s.maximum for s in self.subjects)

    def calculate_percentage(self):
        return 100 * self.calculate_total() / self.calculate_maximum()

    def calculate_average(self):
        return self.calculate_total() / len(self.subjects)

    def calculate_grade(self):
        points = 100 * self.calculate_total()
        maximum = self.calculate_maximum()
        if points >= 90 * maximum:
            return "O"
        elif points >= 80 * maximum:
            return "A+"
        elif points >= 70 * maximum:
            return "A"
        elif points >= 60 * maximum:
            return "B+"
        elif points >= 50 * maximum:
            return "B"
        return "F"

    def to_record(self):
        return dict(register_number=self.register_number, name=self.name,
                    semester=self.semester, subjects=[asdict(s) for s in self.subjects],
                    total=self.calculate_total(), maximum=self.calculate_maximum(),
                    average=self.calculate_average(), percentage=self.calculate_percentage(),
                    grade=self.calculate_grade())


class StudentReport(ABC):
    @abstractmethod
    def generate_report(self, student_record):
        raise NotImplementedError


class SimpleStudentReport(StudentReport):
    def generate_report(self, record):
        return {"Student Name": record["name"], "Semester": record["semester"],
                "Percentage": f'{record["percentage"]:.2f}%', "Grade": record["grade"]}


class DetailedStudentReport(StudentReport):
    def generate_report(self, record):
        report = {"Register Number": record["register_number"], "Student Name": record["name"],
                  "Semester": record["semester"]}
        for subject in record["subjects"]:
            report[f'{subject["code"]} — {subject["name"]}'] = f'{subject["marks"]}/{subject["maximum"]}'
        report.update({"Total Marks": f'{record["total"]}/{record["maximum"]}',
                       "Average Marks": f'{record["average"]:.2f}',
                       "Percentage": f'{record["percentage"]:.2f}%', "Grade": record["grade"]})
        return report


@dataclass(frozen=True)
class User:
    username: str
    role: str
    register_number: str | None = None


def password_hash(password):
    if not isinstance(password, str) or not 10 <= len(password) <= 256:
        raise ValueError("Password must be 10–256 characters.")
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), ROUNDS)
    return f"{ROUNDS}${salt}${digest.hex()}"


def verify_password(password, encoded):
    if not isinstance(password, str) or len(password) > 256:
        return False
    rounds, salt, expected = encoded.split("$")
    actual = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), int(rounds))
    return hmac.compare_digest(actual.hex(), expected)


def require_admin(user):
    if user.role != "admin":
        raise PermissionError("Administrator access required.")


class Database:
    def __init__(self, path=DB_PATH):
        self.path = path

    @contextmanager
    def connection(self):
        conn = sqlite3.connect(self.path, timeout=10)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    def initialize(self):
        with self.connection() as conn:
            conn.execute("BEGIN IMMEDIATE")
            conn.execute("""CREATE TABLE IF NOT EXISTS users (
                username TEXT PRIMARY KEY COLLATE NOCASE,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('admin','student')),
                register_number TEXT UNIQUE,
                CHECK((role='admin' AND register_number IS NULL)
                   OR (role='student' AND register_number IS NOT NULL))
            )""")
            existing = conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='academic_results'").fetchone()
            conn.execute("""CREATE TABLE IF NOT EXISTS academic_results (
                register_number TEXT NOT NULL, name TEXT NOT NULL,
                semester INTEGER NOT NULL CHECK(semester BETWEEN 1 AND 8),
                status TEXT NOT NULL DEFAULT 'published' CHECK(status IN ('draft','published')),
                PRIMARY KEY(register_number, semester)
            )""")
            if "status" not in {r["name"] for r in conn.execute("PRAGMA table_info(academic_results)")}:
                conn.execute("ALTER TABLE academic_results ADD COLUMN status TEXT NOT NULL DEFAULT 'published' CHECK(status IN ('draft','published'))")
            conn.execute("""CREATE TABLE IF NOT EXISTS subject_marks (
                register_number TEXT NOT NULL, semester INTEGER NOT NULL,
                code TEXT NOT NULL COLLATE NOCASE, name TEXT NOT NULL,
                marks INTEGER NOT NULL CHECK(typeof(marks)='integer' AND marks>=0 AND marks<=maximum),
                maximum INTEGER NOT NULL CHECK(typeof(maximum)='integer' AND maximum BETWEEN 1 AND 10000),
                position INTEGER NOT NULL,
                PRIMARY KEY(register_number,semester,code),
                UNIQUE(register_number,semester,position),
                FOREIGN KEY(register_number,semester) REFERENCES academic_results(register_number,semester)
                    ON DELETE CASCADE
            )""")
            # Only migrate on the first successful V3 initialization. V2 takes precedence.
            if not existing:
                tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
                if "semester_results" in tables:
                    old = conn.execute("SELECT register_number,name,semester,mark1,mark2,mark3 FROM semester_results")
                elif "student_results" in tables:
                    old = conn.execute("SELECT register_number,name,1 AS semester,mark1,mark2,mark3 FROM student_results")
                else:
                    old = []
                for row in old:
                    conn.execute("INSERT INTO academic_results (register_number,name,semester) VALUES (?,?,?)",
                                 (row["register_number"],row["name"],row["semester"]))
                    conn.executemany("INSERT INTO subject_marks VALUES (?,?,?,?,?,?,?)",
                        [(row["register_number"],row["semester"],f"SUB{i}",f"Subject {i}",row[f"mark{i}"],100,i)
                         for i in range(1,4)])

    def admin_exists(self):
        with self.connection() as conn:
            return conn.execute("SELECT 1 FROM users WHERE role='admin' LIMIT 1").fetchone() is not None

    def setup_admin(self, password):
        encoded = password_hash(password)
        with self.connection() as conn:
            conn.execute("BEGIN IMMEDIATE")
            if conn.execute("SELECT 1 FROM users WHERE role='admin'").fetchone():
                raise ValueError("Administrator already exists.")
            conn.execute("INSERT INTO users VALUES ('admin', ?, 'admin', NULL)", (encoded,))

    def authenticate(self, username, password):
        with self.connection() as conn:
            row = conn.execute("SELECT * FROM users WHERE username=? COLLATE NOCASE", (username.strip(),)).fetchone()
        # Perform the expensive hash even for an unknown account.
        encoded = row["password_hash"] if row else f"{ROUNDS}${'0'*32}${'0'*64}"
        if not verify_password(password, encoded) or not row:
            return None
        return User(row["username"], row["role"], row["register_number"])

    def set_student_account(self, user, register_number, password):
        require_admin(user)
        reg = clean_text(register_number, "Register number", 40)
        if reg.lower() == "admin":
            raise ValueError("This username is reserved.")
        encoded = password_hash(password)
        with self.connection() as conn:
            conn.execute("BEGIN IMMEDIATE")
            existing = conn.execute("SELECT role,register_number FROM users WHERE username=? COLLATE NOCASE", (reg,)).fetchone()
            if existing and (existing["role"] != "student" or existing["register_number"] != reg):
                raise ValueError("Username is already in use. Match the exact register number.")
            conn.execute("""INSERT INTO users VALUES (?, ?, 'student', ?)
                          ON CONFLICT(username) DO UPDATE SET password_hash=excluded.password_hash""",
                         (reg, encoded, reg))

    def list_student_accounts(self, user):
        require_admin(user)
        with self.connection() as conn:
            return [dict(r) for r in conn.execute(
                "SELECT username,register_number FROM users WHERE role='student' ORDER BY register_number")]

    def save_student(self, user, student, status="published"):
        require_admin(user)
        if status not in ("draft", "published"):
            raise ValueError("Invalid result status.")
        record = student.to_record()
        record["status"] = status
        key = (record["register_number"],record["semester"])
        with self.connection() as conn:
            conn.execute("""INSERT INTO academic_results (register_number,name,semester,status)
                VALUES (?,?,?,?) ON CONFLICT(register_number,semester) DO UPDATE SET name=excluded.name,status=excluded.status""",
                (student.register_number,student.name,student.semester,status))
            # Replace only this semester's subject list, in one transaction.
            conn.execute("DELETE FROM subject_marks WHERE register_number=? AND semester=?",key)
            conn.executemany("INSERT INTO subject_marks VALUES (?,?,?,?,?,?,?)",
                [(*key,s["code"],s["name"],s["marks"],s["maximum"],i)
                 for i,s in enumerate(record["subjects"],1)])
        return record

    def publish_result(self, user, register_number, semester):
        require_admin(user)
        with self.connection() as conn:
            changed = conn.execute("UPDATE academic_results SET status='published' WHERE register_number=? AND semester=? AND status='draft'",
                                   (register_number,semester)).rowcount
            if not changed:
                raise ValueError("No draft result found.")

    def get_results(self, user, register_number=None, semester=None, status=None):
        if user.role == "student":
            if not user.register_number or (register_number is not None and register_number != user.register_number):
                raise PermissionError("Students may view only their own results.")
            register_number = user.register_number
            status = "published"
        elif user.role != "admin":
            raise PermissionError("Access denied.")
        conditions, args = [], []
        if register_number is not None:
            conditions.append("r.register_number=?")
            args.append(register_number)
        if semester is not None:
            conditions.append("r.semester=?")
            args.append(semester)
        if status is not None:
            if status not in ("draft", "published"):
                raise ValueError("Invalid result status.")
            conditions.append("r.status=?")
            args.append(status)
        query = """SELECT r.register_number,r.name AS student_name,r.semester,r.status,
                          s.code,s.name AS subject_name,s.marks,s.maximum
                   FROM academic_results r JOIN subject_marks s
                   ON r.register_number=s.register_number AND r.semester=s.semester"""
        if conditions:
            query += " WHERE " + " AND ".join(conditions)
        query += " ORDER BY r.semester,r.register_number,s.position"
        grouped = {}
        with self.connection() as conn:
            for row in conn.execute(query, args):
                key = (row["register_number"],row["semester"])
                if key not in grouped:
                    grouped[key] = (row["student_name"],[],row["status"])
                grouped[key][1].append(Subject(row["code"],row["subject_name"],row["marks"],row["maximum"]))
        return [dict(Student(reg,name,subjects,sem).to_record(),status=result_status) for (reg,sem),(name,subjects,result_status) in grouped.items()]


def summarize(records):
    return {
        "students": len({r["register_number"] for r in records}),
        "records": len(records),
        "average": sum(r["percentage"] for r in records) / len(records) if records else 0,
        "pass_rate": 100 * sum(r["grade"] != "F" for r in records) / len(records) if records else 0,
        "grades": {g: Counter(r["grade"] for r in records)[g] for g in ("O", "A+", "A", "B+", "B", "F")},
    }


def subject_averages(records):
    """Average normalized percentages by subject code and name."""
    scores = {}
    for record in records:
        for s in record["subjects"]:
            key = (s["code"],s["name"])
            scores.setdefault(key,[]).append(100*s["marks"]/s["maximum"])
    return [{"Subject": f"{code} — {name}", "Average %": sum(values)/len(values)}
            for (code,name),values in sorted(scores.items())]
