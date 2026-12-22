import unittest
from unittest.mock import patch
from app import main
from app.database import SessionLocal, ConversationRecord, MessageRecord, EventRecord

class ConversationRoutePersistenceTests(unittest.TestCase):
    def setUp(self):
        main.conversations.clear()
        with SessionLocal() as db:
            db.query(EventRecord).delete(); db.query(MessageRecord).delete(); db.query(ConversationRecord).delete(); db.commit()

    def test_route_functions_persist_and_restore_messages_events_state(self):
        ndr = {"awb":"TEST-AWB", "reason_code":"CUSTOMER_NOT_REACHABLE", "customer":{"name":"Test","preferred_language":"en"}}
        class MockClient:
            def get_ndr(self, awb): return ndr
        created = main.create_conversation("TEST-AWB", MockClient())
        cid = created["conversation_id"]
        main.process_customer_message(cid, "hello")
        main.process_customer_message(cid, "hello")
        main.conversations.clear()
        main.startup_database()
        detail = main.get_conversation_detail(cid)
        self.assertEqual(detail["status"], "active")
        self.assertEqual([m["text"] for m in detail["messages"]].count("hello"), 2)
        self.assertTrue(any(e["type"] == "conversation_started" for e in detail["events"]))
        self.assertEqual(main.get_conversations()["items"][0]["conversation_id"], cid)

if __name__ == "__main__": unittest.main()
