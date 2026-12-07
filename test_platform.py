import os
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from publishing import database, migrate, publish

PDF=b"%PDF-1.4\n%%EOF"


class PlatformTests(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        env=patch.dict(os.environ,PORTF_DB=str(Path(folder.name)/"test.db"),WHATSAPP_PUBLISHER="p",DISCORD_PUBLISHER="d")
        env.start()
        self.addCleanup(env.stop)
        migrate()
        from app import app
        self.client=app.test_client()

    def test_lifecycle(self):
        args=("whatsapp","p","a","draft|cours|Contrats|العقود",PDF)
        self.assertEqual(publish(*args),publish(*args))
        self.assertEqual(self.client.get("/files/1").status_code,404)
        publish("discord","d","b","confirm|1")
        for lang,title in [("fr","Contrats"),("ar","العقود")]:
            self.assertIn(title,self.client.get(f"/{lang}/").text)
        self.assertEqual(self.client.get("/files/1").data,PDF)
        publish("discord","d","c","replace|1",PDF+b"\n")
        self.assertEqual(self.client.get("/files/1").data,PDF+b"\n")
        publish("whatsapp","p","d","edit|1|Code|قانون")
        self.assertIn("Code",self.client.get("/fr/").text)
        publish("whatsapp","p","e","unpublish|1")
        self.assertEqual(self.client.get("/files/1").status_code,404)
        with database() as db:
            self.assertEqual(db.execute("SELECT count(*) FROM revisions").fetchone()[0],2)
            backup=sqlite3.connect(":memory:")
            db.backup(backup)
            self.assertEqual(backup.execute("SELECT pdf FROM revisions LIMIT 1").fetchone()[0],PDF)
            backup.close()

    def test_policy(self):
        with self.assertRaises(PermissionError):
            publish("discord","other","a","announce|a|b")
        with self.assertRaises(ValueError):
            publish("discord","d","b","draft|cours|a|b",b"invalid")
        publish("discord","d","b","announce|Examen|امتحان")
        publish("discord","d","c","confirm|1")
        self.assertIn("Examen",self.client.get("/fr/").text)

    def test_webhook_auth(self):
        with patch.dict(os.environ,WA_PHONE_ID="1",WA_APP_SECRET="secret",WA_VERIFY_TOKEN="verify"):
            self.assertEqual(self.client.post("/integrations/whatsapp",json={}).status_code,403)
            self.assertEqual(self.client.get("/integrations/whatsapp?hub.mode=subscribe&hub.verify_token=verify&hub.challenge=abc").text,"abc")

    def test_publishing_api(self):
        import io
        with patch.dict(os.environ,API_TOKEN="test",API_PUBLISHER="service"):
            headers={"Authorization":"Bearer test","Idempotency-Key":"1"}
            self.assertEqual(self.client.post("/api/publish").status_code,403)
            result=self.client.post("/api/publish",headers=headers,data={"command":"draft|td|Test|تمرين","pdf":(io.BytesIO(PDF),"test.pdf")})
            self.assertEqual(result.status_code,200)
            headers["Idempotency-Key"]="2"
            self.assertEqual(self.client.post("/api/publish",headers=headers,data={"command":"confirm|1"}).status_code,200)
            self.assertEqual(self.client.get("/files/1").data,PDF)

    def test_adapters_share_publication(self):
        import asyncio
        import hashlib
        import hmac
        import json
        from unittest.mock import AsyncMock, Mock
        from discord_bot import on_message
        message=Mock(id=101,content="!law draft|td|Test|تمرين",attachments=[Mock(size=len(PDF),read=AsyncMock(return_value=PDF))],reply=AsyncMock())
        message.author.id="d"
        message.author.bot=False
        asyncio.run(on_message(message))
        message.reply.assert_awaited_once()
        data=json.dumps({"entry":[{"changes":[{"value":{"metadata":{"phone_number_id":"123"},"messages":[{"from":"p","id":"abc","text":{"body":"confirm|1"}}]}}]}]}).encode()
        signature=hmac.new(b"secret",data,hashlib.sha256).hexdigest()
        with patch.dict(os.environ,WA_PHONE_ID="123",WA_APP_SECRET="secret",WA_TOKEN="test",WA_GRAPH_VERSION="vTEST"), patch("whatsapp.requests.post") as send:
            result=self.client.post("/integrations/whatsapp",data=data,content_type="application/json",headers={"X-Hub-Signature-256":"sha256="+signature})
            self.assertEqual(result.status_code,204)
            send.assert_called_once()
        self.assertEqual(self.client.get("/files/1").data,PDF)
