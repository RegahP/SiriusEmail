import os, tempfile, time
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from fastapi.testclient import TestClient

from app.main import app
from app.db import Base
from app.utils import get_db
from app.services.email_service import EmailService
from app.providers.base import EmailProvider, OutgoingEmail

class DummyProvider(EmailProvider):
    name = "dummy"
    async def send(self, email: OutgoingEmail) -> None:
        return

@pytest.fixture(scope="session")
def db_engine_and_sessionmaker():
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    url = f"sqlite:///{path}"
    engine = create_engine(url, connect_args={"check_same_thread": False})
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)
    try:
        yield engine, TestingSessionLocal
    finally:
        try:
            engine.dispose()
        except Exception:
            pass
        for _ in range(10):
            try:
                os.remove(path)
                break
            except PermissionError:
                time.sleep(0.1)

@pytest.fixture
def session(db_engine_and_sessionmaker):
    _, SessionLocal = db_engine_and_sessionmaker
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@pytest.fixture(autouse=True)
def override_db(session):
    def _get_db():
        try:
            yield session
        finally:
            pass
    app.dependency_overrides[get_db] = _get_db
    yield
    app.dependency_overrides.clear()

@pytest.fixture
def client():
    return TestClient(app)

@pytest.fixture
def dummy_email_service_override():
    def _provide():
        return EmailService([DummyProvider()])
    from app.services.email_service import get_email_service
    app.dependency_overrides[get_email_service] = _provide
    yield
    app.dependency_overrides.pop(get_email_service, None)