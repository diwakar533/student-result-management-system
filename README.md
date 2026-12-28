# AcadTrack – Student Result Management System

AcadTrack is a Python-based student result management system designed to automate academic result calculations, manage student records, and retrieve results efficiently through an interactive web interface.

## Features

- Student registration and subject-wise marks entry.
- Automatic total marks, percentage, and grade calculation.
- Student result retrieval using a unique register number.
- Simple and detailed result reports.
- Persistent data storage using SQLite.
- Automatic record updates for existing register numbers.
- Input validation and parameterized SQL queries.
- Object-oriented programming for structured report generation.

## Technologies Used

| Technology | Purpose |
|---|---|
| Python | Business logic and result calculation |
| Streamlit | Interactive web interface |
| SQLite | Database management and persistent storage |
| sqlite3 | Python and SQLite database connectivity |
| SQL | Data storage, retrieval and updates |
| GitHub | Source code management |

## System Workflow

1. Enter the student name, register number, and subject marks.
2. Validate the entered information.
3. Calculate total marks, percentage, and grade using Python.
4. Store the academic records in SQLite.
5. Retrieve student results using the register number.
6. Display results in simple or detailed report format.

## Object-Oriented Programming

The project uses OOP concepts to maintain structured and reusable code.

- **Class and Object:** Represents individual student records.
- **Encapsulation:** Groups student data and calculation methods.
- **Inheritance:** Report classes inherit from the StudentReport class.
- **Abstraction:** Defines a common abstract report generation method.
- **Polymorphism:** Generates different report formats using the same method.
- **Method Overriding:** Provides different implementations of generate_report().

## Calculation Logic

- **Total Marks:** Sum of three subject marks.
- **Percentage:** (Total Marks / 300) × 100.
- **Grade:** Assigned using conditional statements.

### Grading Criteria

| Percentage | Grade |
|---|---|
| 90–100 | O |
| 80–<90 | A+ |
| 70–<80 | A |
| 60–<70 | B+ |
| 50–<60 | B |
| Below 50 | F |

## Database Management

SQLite stores student academic records in a local database file.

The register number is used as the primary key to uniquely identify each student.

Database operations include:

- Creating student records.
- Retrieving saved results.
- Updating existing records.
- Displaying all student records.

## Testing and Results

The Python application logic was evaluated using 421 automated test cases.

| Test Category | Passed | Failed |
|---|---:|---:|
| Result calculation across all possible totals | 301 | 0 |
| Random subject marks combinations | 100 | 0 |
| Database operations | 10 | 0 |
| Invalid marks validation | 6 | 0 |
| OOP and report generation | 4 | 0 |
| **Total** | **421** | **0** |

- **Test Pass Rate:** 100%
- **Failed Test Cases:** 0

Testing covered Python calculation logic, SQLite database operations, input constraints, and report generation. Live Streamlit interface testing was not included.

## Example Output

| Subject | Marks |
|---|---:|
| Subject 1 | 90 |
| Subject 2 | 80 |
| Subject 3 | 70 |
| Total Marks | 240/300 |
| Percentage | 80% |
| Grade | A+ |

## Project Structure

```text
student-result-management-system/
├── app.py
├── requirements.txt
├── README.md
├── .gitignore
└── student_results.db (automatically generated)
```

## Installation and Execution

### 1. Clone the repository

```bash
git clone https://github.com/diwakar533/student-result-management-system.git
```

### 2. Navigate to the project directory

```bash
cd student-result-management-system
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Run the application

```bash
streamlit run app.py
```

## Future Enhancements

- Student and administrator authentication.
- Support for multiple subjects and semesters.
- Downloadable PDF result reports.
- Academic performance analytics.
- Cloud database integration.

## Developer

**Diwakar S**

B.Tech – Information Technology

GitHub: https://github.com/diwakar533
