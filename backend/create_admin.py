"""Creates the first administrator. Run once:  python create_admin.py
The password is typed at the prompt, so it is never saved in any file."""
import getpass

from sqlalchemy import select

from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models import User


def main():
    username = input("Administrator username: ").strip()
    email = input("Administrator email: ").strip()
    password = getpass.getpass("Password (at least 8 characters): ")
    again = getpass.getpass("Repeat password: ")

    if len(username) < 3 or "@" not in email:
        raise SystemExit("Please enter a username (3+ characters) and a valid email.")
    if password != again:
        raise SystemExit("Passwords do not match.")
    if len(password) < 8 or len(password.encode("utf-8")) > 72:
        raise SystemExit("Password must be 8 characters or more (72 bytes maximum).")

    db = SessionLocal()
    try:
        if db.scalar(select(User).where((User.username == username) | (User.email == email))):
            raise SystemExit("That username or email already exists.")
        db.add(User(username=username, email=email,
                    hashed_password=hash_password(password), role="administrator"))
        db.commit()
        print("Administrator created. You can now log in.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
