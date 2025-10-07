from sqlalchemy import Column, Integer, String, Boolean, Date
from app.db import Base
from datetime import date

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, nullable=False)
    password_hash = Column(String, nullable=False)
    is_admin = Column(Boolean, default=False)
    emails_sent_today = Column(Integer, default=0)
    last_reset_date = Column(Date, default=date.today)