"""Run after upgrading a disposable PostgreSQL database. All fixtures roll back."""
import unittest
from datetime import timedelta
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.config import FRONTEND_URL
from app.db.session import engine, get_db
from app.main import app
from app.models.accounts import Device, FaultEvent, LoginSession, Measurement, SolarSystem, User
from app.services.sessions import COOKIE, now

PASSWORD = "This test uses fifteen or more characters"


class Accounts(unittest.TestCase):
    def setUp(self):
        connection = engine.connect()
        self.addCleanup(connection.close)
        transaction = connection.begin()
        self.addCleanup(transaction.rollback)
        self.db = Session(bind=connection, join_transaction_mode="create_savepoint")
        self.addCleanup(self.db.close)

        def isolated_db():
            try:
                yield self.db
            finally:
                self.db.rollback()

        app.dependency_overrides[get_db] = isolated_db
        self.addCleanup(app.dependency_overrides.clear)
        sender = patch("app.services.verification.send_code")
        self.send = sender.start()
        self.addCleanup(sender.stop)

    def client(self):
        client = TestClient(app, base_url="https://testserver/api/v1/",
                            headers={"Origin": FRONTEND_URL, "X-SolarGuard": "1"})
        self.addCleanup(client.close)
        return client

    def signup(self, name):
        client = self.client()
        email = f"{name}@example.org"
        self.assertEqual(client.post("auth/register", json={"email":email}).status_code, 202)
        data = dict(email=email, code=self.send.call_args.args[1], password=PASSWORD)
        result = client.post("auth/verify", json=data)
        self.assertEqual(result.status_code, 201, result.text)
        self.assertIn("HttpOnly", result.headers["set-cookie"])
        self.assertEqual(set(result.json()), {"id", "email"})
        self.assertEqual(client.post("auth/verify", json=data).status_code, 400)
        return client

    def test_owner_scope(self):
        a, b, anonymous = self.signup("first"), self.signup("second"), self.client()
        uid = self.db.scalar(select(User.id).where(User.email=="first@example.org"))
        system = SolarSystem(owner_id=uid, name="Roof")
        self.db.add(system)
        self.db.flush()
        device = Device(system_id=system.id, serial="SG-test")
        self.db.add(device)
        self.db.flush()
        reading = Measurement(device_id=device.id, sampled_at=now(), power_w=12)
        event = FaultEvent(device_id=device.id, started_at=now(), code="shade")
        self.db.add_all([reading, event])
        self.db.commit()
        for path in ["systems", "devices"]:
            self.assertEqual(len(a.get(path).json()), 1)
            self.assertEqual(b.get(path).json(), [])
        for path in [f"systems/{system.id}", f"devices/{device.id}",
                     f"devices/{device.id}/latest", f"devices/{device.id}/measurements",
                     f"devices/{device.id}/faults", f"measurements/{reading.id}", f"faults/{event.id}"]:
            self.assertEqual(a.get(path).status_code, 200, path)
            self.assertEqual(b.get(path).status_code, 404, path)
            self.assertEqual(anonymous.get(path).status_code, 401, path)

    def test_session(self):
        c = self.signup("session")
        self.assertEqual(c.get("auth/me").status_code, 200)
        old = c.cookies.get(COOKIE)
        self.assertEqual(c.post("auth/logout", headers={"Origin":"https://other.example"}).status_code,403)
        self.assertEqual(c.post("auth/logout").status_code, 200)
        self.assertEqual(c.get("auth/me", headers={"Cookie": f"{COOKIE}={old}"}).status_code,401)
        data = dict(email="SESSION@example.org", password=PASSWORD)
        self.assertEqual(c.post("auth/login", json={**data,"password":PASSWORD+"?"}).status_code,401)
        self.assertEqual(c.post("auth/login", json=data).status_code,200)
        self.assertNotEqual(old, c.cookies.get(COOKIE))
        self.db.execute(update(LoginSession).values(expires_at=now()-timedelta(seconds=1)))
        self.db.commit()
        self.assertEqual(c.get("auth/me").status_code,401)

    def test_limit_and_redaction(self):
        c = self.client()
        data = dict(email="nobody@example.org", code="123456", password=PASSWORD)
        result = c.post("auth/verify", json={**data,"password":"tiny-secret"})
        self.assertEqual(result.status_code,422)
        self.assertNotIn("tiny-secret",result.text)
        for _ in range(5):
            self.assertEqual(c.post("auth/verify",json=data).status_code,400)
        self.assertEqual(c.post("auth/verify",json=data).status_code,429)
