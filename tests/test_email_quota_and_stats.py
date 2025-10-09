from datetime import date, timedelta
from app.models import User
from app.settings import get_settings

def login(client, username, password):
    r = client.post("/auth/login", data={"username": username, "password": password})
    assert r.status_code == 200
    return r.json()["access_token"]

def test_send_increments_quota_and_stats_permissions(client, session, dummy_email_service_override):
    # create two users
    client.post("/auth/register", params={"username": "admin", "password": "x"})
    client.post("/auth/register", params={"username": "u2", "password": "x"})

    # promote admin directly in DB
    admin = session.query(User).filter_by(username="admin").first()
    admin.is_admin = True
    session.add(admin)
    session.commit()

    admin_token = login(client, "admin", "x")
    user_token  = login(client, "u2", "x")

    # send one email as u2
    r = client.post("/email/send",
        headers={"Authorization": f"Bearer {user_token}"},
        json={"to":"a@b.com","subject":"s","body":"b"}
    )
    assert r.status_code == 200

    # non-admin cannot view stats
    r = client.get("/stats", headers={"Authorization": f"Bearer {user_token}"})
    assert r.status_code == 403

    # admin can view stats and sees u2 with count 1
    r = client.get("/stats", headers={"Authorization": f"Bearer {admin_token}"})
    assert r.status_code == 200
    users = r.json()["users"]
    assert any(u["username"] == "u2" and u["emails_sent_today"] == 1 for u in users)

def test_quota_enforcement_and_daily_reset(client, session, dummy_email_service_override):
    settings = get_settings()

    # register u3 and login
    client.post("/auth/register", params={"username": "u3", "password": "x"})
    token = login(client, "u3", "x")

    # Set yesterday with high count, ensure reset occurs before check
    u3 = session.query(User).filter_by(username="u3").first()
    u3.last_reset_date = (date.today() - timedelta(days=1))
    u3.emails_sent_today = 999
    session.add(u3)
    session.commit()

    # First send → should reset and succeed (emails_sent_today becomes 1)
    r = client.post("/email/send",
        headers={"Authorization": f"Bearer {token}"},
        json={"to":"a@b.com","subject":"hello","body":"world"}
    )
    assert r.status_code == 200
    session.refresh(u3)
    assert u3.emails_sent_today == 1
    assert u3.last_reset_date == date.today()

    # Now force to limit and try one more → 429
    u3.emails_sent_today = settings.EMAIL_QUOTA_PER_DAY
    session.add(u3)
    session.commit()

    r = client.post("/email/send",
        headers={"Authorization": f"Bearer {token}"},
        json={"to":"a@b.com","subject":"over","body":"limit"}
    )
    assert r.status_code == 429