from fastapi import FastAPI
from app.routes import auth_routes

app = FastAPI(
    title="Sirius Email API",
    swagger_ui_parameters={"persistAuthorization": True})

app.include_router(auth_routes.router)

@app.get("/")
def read_root():
    return {"message": "Email Service API is running."}

from app.db import Base, engine
from app import models

Base.metadata.create_all(bind=engine)

from app.auth import get_current_user
from app.models import User
from fastapi import Depends

@app.get("/me")
def read_current_user(current_user: User = Depends(get_current_user)):
    return {"username": current_user.username, "is_admin": current_user.is_admin}