"""Run once locally to create a password-protected administrator."""
from getpass import getpass
from core import Database

if __name__ == "__main__":
    db = Database()
    db.initialize()
    if db.admin_exists():
        raise SystemExit("Administrator already exists.")
    password = getpass("New admin password (at least 10 characters): ")
    if password != getpass("Confirm password: "):
        raise SystemExit("Passwords do not match.")
    try:
        db.setup_admin(password)
    except ValueError as error:
        raise SystemExit(str(error))
    print("Admin created. Sign in with username admin.")
