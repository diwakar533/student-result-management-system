# AcadTrack 5.0 – Student Result Management System

AcadTrack is a Python-based academic result management system that automates marks calculation, stores semester-wise records, and provides role-based access, performance analytics and downloadable result reports.

## Features

- Administrator and student authentication with hashed passwords.
- Administrator-only marks entry, result updates and student account management.
- Student access restricted to their own published results; no separate student analytics dashboard.
- Navy, blue and white interface with medium square marks inputs and compact layouts.
- Draft, review and publish workflow for administrators.
- Student account listing, password reset and explicit login verification.
- Semester-wise storage for semesters 1–8, with exactly five preset demo subjects for new entries.
- Automatic subject codes and names from the semester catalog; admin enters only marks (0–100).
- Existing matching results prefill marks. Old custom-subject records remain readable; replacing them requires explicit confirmation.
- Automatic total, average, percentage and grade calculation.
- Register-number search and semester filters.
- Simple and detailed reports using object-oriented programming.
- Individual PDF report cards.
- Administrator performance dashboard with semester trends, grade distribution and subject averages for published results.
- SQLite persistence and parameterized SQL.
- Input validation for marks, semester numbers and required fields.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Application logic, validation and OOP |
| Streamlit | Interactive interface and session state |
| SQLite / sqlite3 | Local database, SQL queries and connectivity |
| Pandas | Tabular data and dashboard summaries |
| ReportLab | Downloadable PDF result reports |
| hashlib / secrets / hmac | Salted password hashing and comparison |
| unittest / Streamlit AppTest | Automated regression and UI-flow testing |

## System Workflow

1. An administrator signs in and enters a student's register number, name and semester. The five preset codes and names load automatically for the selected semester. Enter the student's five marks, each out of 100.
2. Python validates and calculates the result.
3. SQLite saves the record as a draft using the composite primary key (register number, semester). The administrator reviews and publishes it from View Results.
4. The administrator creates a student login using the student's exact register number.
5. The student signs in to view their own published semester results and download PDF reports.
6. The administrator may view all records and aggregate analytics.

## OOP Concepts

- Class and object: Student represents an individual result.
- Encapsulation: Student combines a collection of Subject objects and calculation methods.
- Inheritance and abstraction: SimpleStudentReport and DetailedStudentReport extend the abstract StudentReport class.
- Polymorphism and method overriding: both report classes implement generate_report() with different outputs.

## Calculation Logic

New results contain exactly five subjects, each out of 100. The reusable calculation engine also supports historical records with different maximums.

- Total = sum of obtained marks.
- Maximum total = sum of subject maximum marks.
- Average marks per subject = total / number of subjects (raw marks).
- Percentage = (total / maximum total) × 100. This weights subjects by their maximum marks. The grade uses the unrounded percentage.
- Grade is assigned using a descending if/elif decision chain.

| Percentage | Grade |
|---|---|
| 90–100 | O |
| 80 to below 90 | A+ |
| 70 to below 80 | A |
| 60 to below 70 | B+ |
| 50 to below 60 | B |
| Below 50 | F |

For marks 85, 90, 80, 75 and 95, total = 425/500, average = 85, percentage = 85%, and grade = A+. Dashboard subject averages normalize each mark to a percentage before averaging by code and name.

## Preset Subject Catalog

The app uses a demonstration IT curriculum defined in SUBJECT_CATALOG in app.py. It is not an official university syllabus. Each of the eight semesters contains exactly five unique sample subjects. Administrators only enter marks; blank marks must be completed, and zero is accepted as a valid mark.

Grade pass rate on the dashboard is the proportion of result records assigned a grade other than F. It is based on overall percentage, not a separate subject-wise pass rule.

## Database Design

- users: unique case-insensitive username, salted password hash, role, and student register number.
- academic_results: one row per register number and semester (composite primary key), including draft/published status.
- subject_marks: one row per subject; composite primary key (register_number, semester, code) and foreign key to academic_results.
- Total, maximum, percentage and grade are calculated from the saved subject marks, avoiding stale or duplicated aggregate values.
- Saving an existing result updates its entire subject list atomically. Other semesters remain unchanged. Editing a published result and saving as a draft temporarily hides that semester from the student until republished; there is no separate historical published revision.
- Migration: V3 academic_results gains a status column; existing records are treated as published and users remain intact. V2 semester_results is copied into the normalized tables, keeping the exact semester and existing users. If only V1 student_results exists, its records are copied to Semester 1 because V1 did not track semesters. Legacy subject names are retained as generic Subject 1–3 with codes SUB1–SUB3 and maximum 100. Existing legacy tables remain unchanged. The migration runs once; back up student_results.db before upgrading.

## Authentication

The administrator is created locally using admin_setup.py. There are no preset credentials. Passwords are hashed using PBKDF2-HMAC-SHA256 with 600,000 iterations and a random salt.

Student usernames are their register numbers. The administrator creates or resets passwords and shares them privately. The signed-in role restricts which application operations are available.

For a public deployment, configure ACADTRACK_ADMIN_PASSWORD as a private environment variable for first-run administrator creation (then remove it). Do not commit passwords, secret files or database files.

## Project Structure

```text
student-result-management-system/
├── app.py               # Streamlit application
├── core.py              # OOP, calculations, authentication, SQLite
├── pdf_report.py        # PDF generation
├── theme.py             # Navy-and-white interface styling
├── admin_setup.py       # One-time administrator setup
├── test_acadtrack.py    # Automated tests
├── .streamlit/config.toml # Light theme settings
├── requirements.txt
├── README.md
└── .gitignore
```

## Installation

Python 3.12 or 3.13 is recommended. Tested with Python 3.12. The pinned Pandas version is incompatible with Python 3.14.

```bash
git clone https://github.com/diwakar533/student-result-management-system.git
cd student-result-management-system
python -m venv .venv
```

Activate the virtual environment:

Windows PowerShell:
```powershell
.venv\Scripts\Activate.ps1
```

macOS/Linux:
```bash
source .venv/bin/activate
```

Install dependencies and create the initial administrator:

```bash
python -m pip install -r requirements.txt
python admin_setup.py
python -m streamlit run app.py
```

On Windows with Python 3.13 installed, you can also use:

```powershell
py -3.13 -m pip install -r requirements.txt
py -3.13 admin_setup.py
py -3.13 -m streamlit run app.py
```

Sign in using username **admin** and the password you chose. If upgrading an existing installation, back up and preserve the original student_results.db file beside the application; skip administrator setup if an admin already exists. The GitHub clone command applies after uploading this version; alternatively extract the ZIP and execute commands from the extracted directory.

## Automated Testing

```bash
python -m unittest -v
```

| Test group | Tests passed |
|---|---:|
| All possible totals and random mark combinations | 401 |
| Input validation, OOP reports and PDF | 4 |
| Database, migration, authentication and analytics | 9 |
| Streamlit admin-to-student integration workflow | 1 |
| Dynamic subjects, mixed maximums, analytics and V2 migration | 9 |
| Publication workflow, V3 migration and account listing | 3 |
| All eight preset semester lists and prior-result protection | 1 |
| **Total** | **428** |

All 428 tests passed in the local test environment. Tests use temporary databases and include data isolation, mark validation, duplicate updates, legacy migration and a simulated Streamlit workflow. Full rendered-browser visual testing was not available in the test environment. These results are not a claim of comprehensive security or production readiness.

## Current Limitations and Future Enhancements

- Add an institution-wide subject catalog and configurable credit weights, subject-wise pass criteria and grading rules. The sample subject catalog is defined in app.py; an institution could replace it with its own approved curriculum.
- Add student self-service password changes, password recovery and administrator account management.
- Add persistent login throttling, session revocation, HTTPS deployment and audit logs before public use.
- Add CSV/Excel import and export.
- Use a managed persistent database and stronger deployment controls for multi-user production use.
- Extend PDF font support for non-Latin scripts.

## Developer

**Diwakar S**  
B.Tech – Information Technology  
GitHub: https://github.com/diwakar533
