from tempfile import TemporaryDirectory
from pathlib import Path
import os
import unittest
from unittest.mock import patch
from alembic import command
from alembic.config import Config
from sqlalchemy import inspect
from sqlalchemy.orm import sessionmaker
from app.database import Base, make_engine, normalize_database_url, ConversationRecord, MessageRecord, EventRecord, TmsWriteRecord

class PersistenceTests(unittest.TestCase):
    def test_alembic_upgrade_creates_brand_and_conversation_tables(self):
        with TemporaryDirectory() as tmp:
            db_path = (Path(tmp) / "migrations.db").as_posix()
            url = f"sqlite:///{db_path}"
            config = Config(str(Path(__file__).parents[1] / "alembic.ini"))
            with patch.dict(os.environ, {"DATABASE_URL": url}):
                command.upgrade(config, "head")
            engine = make_engine(url)
            try:
                tables = set(inspect(engine).get_table_names())
                self.assertTrue({
                    "alembic_version", "conversations", "messages", "operational_events",
                    "tms_write_results", "brand_configurations",
                }.issubset(tables))
            finally:
                engine.dispose()

    def test_postgres_urls_select_psycopg_three(self):
        self.assertEqual(
            normalize_database_url("postgres://user:pass@host/db"),
            "postgresql+psycopg://user:pass@host/db",
        )
        self.assertEqual(
            normalize_database_url("postgresql://user:pass@host/db"),
            "postgresql+psycopg://user:pass@host/db",
        )

    def test_records_survive_engine_restart(self):
        with TemporaryDirectory() as tmp:
            url = f"sqlite:///{Path(tmp) / 'test.db'}"
            engine = make_engine(url)
            Base.metadata.create_all(engine)
            Session = sessionmaker(bind=engine, expire_on_commit=False)
            with Session() as db:
                db.add(ConversationRecord(id="c1", awb="A1", ndr={"reason_code":"WRONG_ADDRESS"}, state={"status":"collecting_address"}))
                db.flush()
                db.add(MessageRecord(conversation_id="c1", sender="agent", text="hello"))
                db.add(EventRecord(conversation_id="c1", event_type="started", description="started"))
                db.add(TmsWriteRecord(conversation_id="c1", action="reattempt", operation_id="c1-reattempt", result={"ok":True}))
                db.commit()
            engine.dispose()
            engine2 = make_engine(url)
            with sessionmaker(bind=engine2)() as db:
                self.assertEqual(db.get(ConversationRecord,"c1").state["status"], "collecting_address")
                self.assertEqual(db.query(MessageRecord).filter_by(conversation_id="c1").count(), 1)
                self.assertEqual(db.query(EventRecord).filter_by(conversation_id="c1").count(), 1)
                self.assertEqual(db.query(TmsWriteRecord).filter_by(operation_id="c1-reattempt").one().result,{"ok":True})
            engine2.dispose()

if __name__ == "__main__": unittest.main()
