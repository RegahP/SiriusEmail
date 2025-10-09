from app.db import SessionLocal
from app.models import User

if __name__ == "__main__":
    import sys
    username = sys.argv[1] if len(sys.argv) > 1 else "andres"
    db = SessionLocal()
    try:
        u = db.query(User).filter_by(username=username).first()
        if not u:
            print(f"User {username} not found")
            raise SystemExit(1)
        u.is_admin = True
        db.add(u)
        db.commit()
        print(f"{username} is now admin")
    finally:
        db.close()