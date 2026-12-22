"""ASGI HTTP coverage for operator and conversation workflows."""
import asyncio
import os
import tempfile
import unittest
import uuid
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

import httpx
from sqlalchemy.orm import sessionmaker

from app import main
from app.database import Base, ConversationRecord, EventRecord, MessageRecord, make_engine


class HttpApiTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory(prefix="dellivery-http-test-")
        database_path = Path(self.temp_dir.name) / "test.sqlite3"
        self.test_engine = make_engine(f"sqlite:///{database_path.as_posix()}")
        Base.metadata.create_all(self.test_engine)
        self.test_sessions = sessionmaker(bind=self.test_engine, expire_on_commit=False)
        self.session_factory_patch = patch.object(main, "SessionLocal", self.test_sessions)
        self.engine_patch = patch.object(main, "database_engine", self.test_engine)
        self.session_factory_patch.start()
        self.engine_patch.start()
        self.admin_key = f"http-test-{uuid.uuid4().hex}"
        self.env_patch = patch.dict(os.environ, {
            "ADMIN_API_KEY": self.admin_key,
            "SESSION_SECRET": f"test-session-{uuid.uuid4().hex}",
            "TMS_API_KEY": "",
        })
        self.env_patch.start()
        self.conversation_id = str(uuid.uuid4())
        with self.test_sessions() as db:
            db.add(ConversationRecord(
                id=self.conversation_id,
                awb="HTTP-TEST-001",
                status="active",
                ndr={"customer": {"name": "Integration Test"}},
                state={"messages": [{"sender": "ai", "text": "Test conversation opened."}]},
                created_at=datetime.now(timezone.utc),
                updated_at=datetime.now(timezone.utc),
            ))
            db.add(MessageRecord(
                conversation_id=self.conversation_id,
                sender="ai",
                text="Test conversation opened.",
            ))
            db.add(EventRecord(
                conversation_id=self.conversation_id,
                event_type="conversation_started",
                description="Integration test conversation seeded.",
            ))
            db.commit()
        main.conversations.clear()
        main.conversations[self.conversation_id] = {
            "conversation_id": self.conversation_id,
            "conversation": {"messages": [{"sender": "ai", "text": "Test conversation opened."}]},
            "client": None,
            "awb": "HTTP-TEST-001",
            "ndr": {"customer": {"name": "Integration Test"}},
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat(),
            "status": "active",
            "events": [{"type": "conversation_started", "description": "Integration test conversation seeded."}],
        }
        main.startup_database()

    def tearDown(self):
        main.conversations.clear()
        self.env_patch.stop()
        self.engine_patch.stop()
        self.session_factory_patch.stop()
        self.test_engine.dispose()
        self.temp_dir.cleanup()

    def test_dashboard_routes_and_operator_workflow_over_http(self):
        asyncio.run(self._exercise_http_workflow())

    async def _exercise_http_workflow(self):
        transport = httpx.ASGITransport(app=main.app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            self.assertEqual((await client.get("/health")).status_code, 200)
            self.assertEqual((await client.get("/api/operator/session")).json(), {"authenticated": False})
            listed = (await client.get("/api/conversations")).json()["items"]
            self.assertEqual(listed[0]["conversation_id"], self.conversation_id)
            self.assertEqual((await client.get("/api/brands")).status_code, 200)
            self.assertEqual((await client.get("/api/analytics")).json()["conversations"], 1)

            login = await client.post("/api/operator/login", json={"api_key": self.admin_key})
            self.assertEqual(login.status_code, 200)
            self.assertEqual((await client.get("/api/operator/session")).json(), {"authenticated": True})

            brand = {"id": "http-test-brand", "display_name": "HTTP Test Brand", "default_language": "ta", "enabled": True}
            saved_brand = await client.put(f"/api/brands/{brand['id']}", json=brand)
            self.assertEqual(saved_brand.status_code, 200)
            self.assertIn(brand["id"], [item["id"] for item in (await client.get("/api/brands")).json()["items"]])

            path = f"/api/conversations/{self.conversation_id}"
            takeover = await client.post(f"{path}/takeover", json={"enabled": True})
            self.assertEqual(takeover.json()["status"], "human_takeover")
            sent = await client.post(f"{path}/operator-messages", json={"text": "I can help with this delivery."})
            self.assertEqual(sent.status_code, 200)
            self.assertEqual(sent.json()["messages"][0]["sender"], "operator")
            detail = (await client.get(path)).json()
            self.assertEqual(detail["messages"][-1]["text"], "I can help with this delivery.")
            self.assertEqual(detail["messages"][-1]["sender"], "operator")
            self.assertIn("human_takeover_started", [event["type"] for event in detail["events"]])

            resumed = await client.post(f"{path}/takeover", json={"enabled": False})
            self.assertEqual(resumed.json()["status"], "active")
            self.assertEqual((await client.post("/api/operator/logout")).status_code, 200)
            self.assertEqual((await client.get("/api/operator/session")).json(), {"authenticated": False})

            with self.test_sessions() as db:
                saved = db.get(ConversationRecord, self.conversation_id)
                self.assertEqual(saved.status, "active")
                saved_messages = db.query(MessageRecord).filter_by(conversation_id=self.conversation_id).all()
                self.assertTrue(any(message.sender == "operator" and message.text == "I can help with this delivery." for message in saved_messages))
                saved_events = db.query(EventRecord).filter_by(conversation_id=self.conversation_id).all()
                event_types = [event.event_type for event in saved_events]
                self.assertIn("human_takeover_started", event_types)
                self.assertIn("human_takeover_ended", event_types)
                self.assertIn("operator_message_sent", event_types)


if __name__ == "__main__":
    unittest.main()
