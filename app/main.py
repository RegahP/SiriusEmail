from fastapi import FastAPI
from app.routes import auth_routes
from app.db import Base, engine
from app import models
from app.auth import get_current_user
from app.models import User
from fastapi import Depends
from app.routes import email_routes
from app.routes.stats_routes import router as stats_router
from app.settings import get_settings
from app.db import SessionLocal
settings = get_settings()

app = FastAPI(
    title="Sirius Email API",
    swagger_ui_parameters={"persistAuthorization": True})

app.include_router(auth_routes.router)
app.include_router(email_routes.router)
app.include_router(stats_router)

@app.get("/")
def read_root():
    return {"message": "Email Service API is running."}

Base.metadata.create_all(bind=engine)

if settings.SEED_ADMIN_USERNAME:
    from app.utils import get_password_hash
    db = SessionLocal()
    try:
        u = db.query(models.User).filter(models.User.username == settings.SEED_ADMIN_USERNAME).first()
        if u:
            if settings.SEED_ADMIN_PASSWORD:
                u.password_hash = get_password_hash(settings.SEED_ADMIN_PASSWORD)
            u.is_admin = True
            db.add(u)
            db.commit()
        else:
            if not settings.SEED_ADMIN_PASSWORD:
                print("SEED_ADMIN_PASSWORD not set; cannot create seed admin.")
            else:
                u = models.User(
                    username=settings.SEED_ADMIN_USERNAME,
                    password_hash=get_password_hash(settings.SEED_ADMIN_PASSWORD),
                    is_admin=True
                )
                db.add(u)
                db.commit()
    finally:
        db.close()

@app.get("/me")
def read_current_user(current_user: User = Depends(get_current_user)):
    return {"username": current_user.username, "is_admin": current_user.is_admin}