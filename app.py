"""AcadTrack — Streamlit interface."""
import os
import time
import pandas as pd
import streamlit as st
from core import Database, Student, Subject, SEMESTERS, SimpleStudentReport, DetailedStudentReport, summarize, subject_averages
from pdf_report import generate_pdf
from theme import THEME


# Sample IT curriculum for demonstration, not an official university syllabus.
# Each semester contains exactly five subjects, all out of 100.
SUBJECT_CATALOG = {
    1: (
        ("IT101", "Engineering Mathematics I"),
        ("IT102", "Programming Fundamentals"),
        ("IT103", "Engineering Physics"),
        ("IT104", "Communication Skills"),
        ("IT105", "Computer Fundamentals"),
    ),
    2: (
        ("IT201", "Engineering Mathematics II"),
        ("IT202", "Object-Oriented Programming"),
        ("IT203", "Digital Logic"),
        ("IT204", "Engineering Chemistry"),
        ("IT205", "Environmental Science"),
    ),
    3: (
        ("IT301", "Data Structures"),
        ("IT302", "Database Management Systems"),
        ("IT303", "Computer Organization"),
        ("IT304", "Discrete Mathematics"),
        ("IT305", "Web Technologies"),
    ),
    4: (
        ("IT401", "Design and Analysis of Algorithms"),
        ("IT402", "Operating Systems"),
        ("IT403", "Computer Networks"),
        ("IT404", "Software Engineering"),
        ("IT405", "Java Programming"),
    ),
    5: (
        ("IT501", "Artificial Intelligence"),
        ("IT502", "Cloud Computing"),
        ("IT503", "Cyber Security"),
        ("IT504", "Human-Computer Interaction"),
        ("IT505", "Full Stack Development"),
    ),
    6: (
        ("IT601", "Machine Learning"),
        ("IT602", "Deep Learning"),
        ("IT603", "Data Analytics"),
        ("IT604", "Internet of Things"),
        ("IT605", "Mobile Application Development"),
    ),
    7: (
        ("IT701", "Big Data Analytics"),
        ("IT702", "Distributed Systems"),
        ("IT703", "Information Security"),
        ("IT704", "DevOps and Automation"),
        ("IT705", "Natural Language Processing"),
    ),
    8: (
        ("IT801", "Advanced Software Development"),
        ("IT802", "Emerging Technologies"),
        ("IT803", "IT Project Management"),
        ("IT804", "Professional Ethics"),
        ("IT805", "Capstone Project"),
    ),
}

st.set_page_config(page_title="AcadTrack", page_icon="🎓", layout="wide")
st.markdown(THEME, unsafe_allow_html=True)

db = Database()
db.initialize()

if not db.admin_exists():
    bootstrap = os.environ.get("ACADTRACK_ADMIN_PASSWORD")
    if bootstrap:
        try:
            db.setup_admin(bootstrap)
        except ValueError as error:
            if not db.admin_exists():
                st.error(str(error))
                st.stop()
    else:
        st.info("Administrator setup required. Run python admin_setup.py in your terminal, then reload this page.")
        st.stop()

if "user" not in st.session_state:
    with st.container(key="login_panel"):
        st.title("AcadTrack")
        st.caption("Academic management portal")
        st.subheader("Sign in")
        with st.form("login", clear_on_submit=False):
            username = st.text_input("Username / Register number", key="login_username")
            password = st.text_input("Password", type="password", key="login_password")
            login = st.form_submit_button("Sign in", type="primary", width="stretch")
        if login:
            if time.monotonic() < st.session_state.get("login_retry_at", 0):
                st.warning("Please wait a few seconds before trying again.")
            else:
                user = db.authenticate(username, password)
                if user:
                    st.session_state.clear()
                    st.session_state.user = user
                    st.rerun()
                else:
                    st.session_state.login_retry_at = time.monotonic() + 3
                    st.error("Invalid username or password.")
    st.stop()

user = st.session_state.user
admin = user.role == "admin"
st.sidebar.markdown("## AcadTrack")
st.sidebar.caption("Administrator portal" if admin else "Student portal")
st.sidebar.write(user.username)
pages = ["Dashboard", "Student Accounts", "Marks Entry", "View Results"] if admin else ["My Results"]
page = st.sidebar.radio("Navigation", pages, label_visibility="collapsed")
if st.sidebar.button("Sign out", width="stretch"):
    st.session_state.clear()
    st.rerun()


def display_result(record):
    title = f'Semester {record["semester"]} · {record["register_number"]}'
    with st.container(border=True):
        st.subheader(record["name"])
        st.caption(title + (" · Draft" if record["status"] == "draft" else " · Published"))
        mode = st.radio("Report format", ["Simple Report", "Detailed Report"], horizontal=True, key="format_" + title)
        cols = st.columns(3)
        cols[0].metric("Total marks", f'{record["total"]}/{record["maximum"]}')
        cols[1].metric("Percentage", f'{record["percentage"]:.2f}%')
        cols[2].metric("Grade", record["grade"])
        if mode == "Detailed Report":
            report = DetailedStudentReport().generate_report(record)
            table = pd.DataFrame(record["subjects"]).rename(columns={
                "code":"Code","name":"Subject","marks":"Obtained","maximum":"Maximum"})
            st.dataframe(table, hide_index=True, width="stretch")
            st.caption("Average marks per subject: " + report["Average Marks"])
        else:
            report = SimpleStudentReport().generate_report(record)
            st.write(f'{report["Student Name"]} · Semester {report["Semester"]} · {report["Percentage"]} · Grade {report["Grade"]}')
        if record["status"] == "published":
            st.download_button("Download PDF report", generate_pdf(record),
                file_name=f'acadtrack_semester_{record["semester"]}.pdf',
                mime="application/pdf", key="pdf_" + title, type="primary")
        elif admin:
            if st.button("Publish result", key="publish_" + title, type="primary"):
                try:
                    db.publish_result(user, record["register_number"], record["semester"])
                    st.session_state.published_notice = "Result published. The student can now view and download it."
                    st.rerun()
                except ValueError as error:
                    st.error(str(error))


def dashboard(records):
    published = [r for r in records if r["status"] == "published"]
    summary = summarize(published)
    a,b,c,d = st.columns(4)
    a.metric("Students with records",len({r["register_number"] for r in records}))
    b.metric("Published results",len(published))
    c.metric("Draft results",len(records)-len(published))
    d.metric("Average percentage",f'{summary["average"]:.2f}%' if published else "—")
    if not published:
        st.info("Publish a result to see performance analytics.")
        return
    data = pd.DataFrame(published)
    left,right = st.columns(2)
    with left:
        with st.container(border=True):
            st.subheader("Semester performance")
            trend = data.groupby("semester")["percentage"].mean().rename("Average %")
            st.line_chart(trend, color="#2459A7", height=255)
    with right:
        with st.container(border=True):
            st.subheader("Grade distribution")
            counts = pd.DataFrame({"Grade":list(summary["grades"]), "Records":list(summary["grades"].values())})
            st.bar_chart(counts,x="Grade",y="Records",color="#2459A7",height=255)
    with st.container(border=True):
        st.subheader("Subject performance")
        marks = pd.DataFrame(subject_averages(published))
        st.bar_chart(marks,x="Subject",y="Average %",horizontal=True,color="#2459A7",
                     height=min(800,max(230,len(marks)*27)))
        st.caption(f'Grade pass rate: {summary["pass_rate"]:.1f}% of published results.')


if page == "Dashboard":
    st.title("Dashboard")
    st.caption("Published results and academic performance")
    chosen = st.selectbox("Semester", ["All semesters",*SEMESTERS], width=230)
    dashboard(db.get_results(user,semester=None if chosen=="All semesters" else chosen))

elif page == "Marks Entry":
    st.title("Marks entry")
    st.caption("Select the student and semester. The five subjects are automatically loaded.")
    with st.container(border=True):
        left, right = st.columns([2, 1])
        with left:
            reg = st.text_input("Register number", max_chars=40).strip()
        with right:
            semester = st.selectbox("Semester", SEMESTERS, format_func=lambda value: f"Semester {value}")
        student_results = db.get_results(user, reg) if reg else []
        old = next((r for r in student_results if r["semester"] == semester), None)
        prefix = f"entry_{reg}_{semester}"
        known_name = old["name"] if old else (student_results[-1]["name"] if student_results else "")
        name = st.text_input("Student name", value=known_name, max_chars=100, key=prefix+"_name")
    courses = SUBJECT_CATALOG[semester]
    previous_marks = { (s["code"], s["name"], s["maximum"]): s["marks"]
                       for s in old["subjects"] } if old else {}
    expected = {(code, subject_name, 100) for code, subject_name in courses}
    different_catalog = bool(old and set(previous_marks) != expected)
    if old and old["status"] == "published":
        st.warning("Saving changes to this published result as a draft will hide it until republished.")
    if different_catalog:
        st.warning("This older result uses a different subject list. It is preserved until you explicitly confirm replacement. Only exactly matching subjects are prefilled.")
    with st.container(border=True, key="marks_grid"):
        st.subheader(f"Semester {semester} · Subject marks")
        st.caption("Five predefined demo subjects · Each out of 100")
        code_col, name_col, max_col, mark_col = st.columns([1.1, 3, 1, 1])
        code_col.markdown("**Code**")
        name_col.markdown("**Subject**")
        max_col.markdown("**Max.**")
        mark_col.markdown("**Marks**")
        inputs = []
        for i, (code, subject_name) in enumerate(courses):
            code_col, name_col, max_col, mark_col = st.columns([1.1, 3, 1, 1])
            code_col.write(code)
            name_col.write(subject_name)
            max_col.write("100")
            with mark_col:
                mark = st.number_input(f"Marks for {code}", min_value=0, max_value=100,
                    value=previous_marks.get((code, subject_name, 100)), step=1,
                    placeholder="—", label_visibility="collapsed", key=f"{prefix}_{i}_mark")
            inputs.append((code, subject_name, mark))
    with st.container(border=True):
        st.subheader("Result preview")
        complete = all(mark is not None for _, _, mark in inputs)
        candidate = None
        if complete:
            try:
                candidate = Student(reg, name, [Subject(code, subject_name, mark, 100)
                                    for code, subject_name, mark in inputs], semester)
            except ValueError:
                pass
        a, b, c = st.columns(3)
        a.metric("Total marks", f"{sum(mark for _,_,mark in inputs)}/500" if complete else "— / 500")
        b.metric("Percentage", f"{sum(mark for _,_,mark in inputs)/5:.2f}%" if complete else "—")
        c.metric("Grade", candidate.calculate_grade() if candidate else "—")
        confirmed = not different_catalog
        if different_catalog:
            confirmed = st.checkbox("Replace the previous subject list with today's preset curriculum.")
        if st.button("Save result", type="primary", disabled=not confirmed):
            if not complete:
                st.error("Enter marks for all five subjects. Zero is allowed; blank is not.")
            elif candidate is None:
                st.error("Enter a valid register number and student name.")
            else:
                try:
                    record = db.save_student(user, candidate, status="draft")
                    st.success(f'Draft saved: {record["total"]}/500 · {record["percentage"]:.2f}% · Grade {record["grade"]}. Open View Results to publish.')
                except ValueError as error:
                    st.error(str(error))

elif page == "Student Accounts":
    st.title("Student accounts")
    st.caption("Create or reset a student's login using their exact register number.")

    def save_account():
        reg = st.session_state.get("account_reg", "").strip()
        password = st.session_state.get("account_password", "")
        confirm = st.session_state.get("account_confirm", "")
        if not reg:
            st.session_state.account_status = ("error", "Please enter the student register number.")
            return
        if len(password) < 10:
            st.session_state.account_status = ("error", "Password must contain at least 10 characters.")
            return
        if password != confirm:
            st.session_state.account_status = ("error", "Passwords do not match.")
            return
        try:
            db.set_student_account(user, reg, password)
            # Confirm that the credentials work before reporting success.
            account = db.authenticate(reg, password)
            if account is None or account.role != "student" or account.register_number != reg:
                st.session_state.account_status = ("error", "Login could not be verified. Please try again.")
                return
            st.session_state.account_status = ("success", f"Student login saved and verified. Username: {reg}")
            # Only clear the passwords after successful storage and verification.
            st.session_state.account_password = ""
            st.session_state.account_confirm = ""
        except (ValueError, PermissionError) as error:
            st.session_state.account_status = ("error", str(error))

    with st.form("account", clear_on_submit=False,border=True):
        st.text_input("Register number", max_chars=40, key="account_reg")
        st.text_input("Initial password (minimum 10 characters)", type="password", key="account_password")
        st.text_input("Confirm password", type="password", key="account_confirm")
        st.form_submit_button("Create / reset login", type="primary", on_click=save_account)

    status = st.session_state.pop("account_status", None)
    if status:
        level, message = status
        if level == "success":
            st.success(message)
            st.write("Use this register number and your chosen password to sign in as a student.")
        else:
            st.error(message)

    st.subheader("Registered students")
    accounts=db.list_student_accounts(user)
    if accounts:
        st.dataframe(pd.DataFrame(accounts).rename(columns={"username":"Username","register_number":"Register number"}),
                     hide_index=True,width="stretch")
    else:
        st.caption("No student accounts yet.")

else:
    st.title("Result management" if admin else "My results")
    if admin:
        st.caption("Review drafts and publish results for students.")
        notice=st.session_state.pop("published_notice",None)
        if notice:
            st.success(notice)
        reg=st.text_input("Search by register number",max_chars=40).strip()
    else:
        st.caption(f"Register number: {user.register_number}")
        reg=user.register_number
    left,right=st.columns(2)
    with left:
        chosen=st.selectbox("Semester",["All semesters",*SEMESTERS])
    with right:
        visibility=st.selectbox("Status",["All results","Draft","Published"]) if admin else "Published"
    results=db.get_results(user,reg or None,None if chosen=="All semesters" else chosen,
                           status=None if visibility=="All results" else visibility.lower())
    if not results:
        st.info("No matching results found." if admin else "No published results yet.")
    else:
        table=pd.DataFrame(results)[["register_number","name","semester","total","maximum","percentage","grade","status"]].copy()
        table["total"]=table["total"].astype(str)+"/"+table.pop("maximum").astype(str)
        table["percentage"]=table["percentage"].round(2)
        table["status"]=table["status"].str.title()
        st.dataframe(table.rename(columns={"register_number":"Register number","name":"Student name",
            "semester":"Semester","total":"Total marks","percentage":"Percentage","grade":"Grade","status":"Status"}),
            hide_index=True,width="stretch")
        selected=st.selectbox("Select result",range(len(results)),
            format_func=lambda i:f'{results[i]["register_number"]} · Semester {results[i]["semester"]}')
        display_result(results[selected])
