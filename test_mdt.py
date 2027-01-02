"""Regression tests for fictional dispatch records and optional-service boundaries."""
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import AsyncMock, patch

import httpx
from fastapi.testclient import TestClient

import local_ollama_backend as backend
import voice_routes


class DispatchBoundaryTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.enterContext(patch.object(backend, "DB_PATH", Path(temporary.name) / "demo.sqlite3"))

    @staticmethod
    def address(street="Sunset Vista Dr", unit="204"):
        return {"street_number": "412", "street_name": street, "unit_number": unit}

    def test_address_aliases_and_unit_isolation(self):
        backend.seed_database()
        for street, unit in [("Sunset Vista Drive", "Apt 204"), ("sunset vista dr.", "#204"),
                             ("Sunset  Vista Dr", "Unit #204")]:
            with self.subTest(street=street, unit=unit):
                request = backend.BriefRequest(**self.address(street, unit))
                data = backend.snapshot(request)
                self.assertEqual(data["call_id"], "DEMO-DOMESTIC")
                self.assertEqual([alert["hazard_id"] for alert in data["alerts"]], [1, 2])
                self.assertNotIn("HPD-26-110209", {record["record_id"] for record in data["sources"]})
                self.assertEqual(data["weapons_now"]["label"], "Caller has not seen a weapon")
        neighbor = backend.snapshot(backend.BriefRequest(**self.address(unit="Apt. 108")))
        self.assertEqual([alert["hazard_id"] for alert in neighbor["alerts"]], [5])
        unresolved = backend.snapshot(backend.BriefRequest(**self.address(unit="")))
        self.assertEqual(unresolved["alerts"], [])
        self.assertEqual(unresolved["sources"], [])
        self.assertIn("No unit provided", unresolved["address_warning"])
        typo = backend.snapshot(backend.BriefRequest(**self.address(street="Sunset Vitsa Drive")))
        self.assertEqual(typo["alerts"], [])
        self.assertEqual(typo["sources"], [])
        self.assertIn("Check the street spelling", typo["address_warning"])

    def test_coordinate_upgrade_preserves_preexisting_alert_and_location(self):
        old_schema = backend.SCHEMA.replace(
            "    longitude REAL CHECK (longitude BETWEEN -180 AND 180),\n", ""
        ).replace(
            "    latitude REAL CHECK (latitude BETWEEN -85 AND 85),\n", ""
        ).replace("    label TEXT NOT NULL,\n    source_id TEXT", "    label TEXT NOT NULL")
        with closing(backend.connect()) as db, db:
            db.executescript(old_schema)
            db.execute("INSERT INTO master_locations VALUES (99, '41', 'Test Rd', '')")
            db.execute("INSERT INTO premise_hazards VALUES (99, 99, 'hazard', 'Preexisting fixture')")
        backend.seed_database()
        backend.seed_database()
        with closing(backend.connect()) as db:
            location = db.execute("SELECT * FROM master_locations WHERE location_id = 99").fetchone()
            self.assertIsNone(location["longitude"])
            self.assertIsNone(location["latitude"])
            self.assertEqual(db.execute("SELECT label FROM premise_hazards WHERE hazard_id = 99").fetchone()[0],
                             "Preexisting fixture")
            civic = backend.call_row(db, "DEMO-CIVIC")
            self.assertIsNotNone(civic["longitude"])
            self.assertIsNotNone(civic["latitude"])

    def test_latest_note_shortcut_does_not_answer_unrelated_questions(self):
        backend.seed_database()
        sources = backend.snapshot(backend.BriefRequest(**self.address()))["sources"]
        self.assertIsNone(backend.simple_answer("What color is the moon in this call?", sources))
        self.assertIsNone(backend.simple_answer("What was the apartment color in the latest dispatch note?", sources))
        latest = backend.simple_answer("What does the latest dispatch note report?", sources)
        self.assertEqual(latest["source_case_number"], "HPD-26-051488")

    def test_local_config_and_paid_route_origin(self):
        settings = {name: "" for name in voice_routes.SETTINGS}
        settings["ELEVENLABS_API_KEY"] = "test-secret"
        settings["MAPBOX_TOKEN"] = "pk.public-fixture"
        with patch.object(voice_routes, "local_settings", return_value=settings):
            with TestClient(backend.app, base_url="http://127.0.0.1:8000") as client:
                config = client.get("/api/voice/config")
                self.assertEqual(config.json(), {"voice": True, "mapbox_token": "pk.public-fixture"})
                self.assertEqual(config.headers["cache-control"], "no-store")
                blocked = client.post("/api/voice/speak", json={"text": "Demo"},
                                      headers={"Origin": "https://example.test"})
                self.assertEqual(blocked.status_code, 403)
                blocked_write = client.post("/api/calls", json={
                    **self.address(), "incident": "Demo", "priority": 2, "note": "Fictional note",
                }, headers={"Origin": "null"})
                self.assertEqual(blocked_write.status_code, 403)
                settings["MDT_OFFLINE"] = "1"
                self.assertEqual(client.get("/api/voice/config").json(), {"voice": False, "mapbox_token": ""})
                self.assertEqual(client.post("/api/voice/speak", json={"text": "Demo"}).status_code, 503)

    def test_voice_routes_only_send_recording_or_playback_text(self):
        settings = {name: "" for name in voice_routes.SETTINGS}
        settings["ELEVENLABS_API_KEY"] = "test-secret"
        audio = httpx.Response(200, content=b"demo-audio", headers={"content-type": "audio/mpeg"})
        transcript = httpx.Response(200, json={"text": "What did the caller report?"})
        with patch.object(voice_routes, "local_settings", return_value=settings):
            with TestClient(backend.app, base_url="http://127.0.0.1:8000") as client:
                with patch.object(backend.app.state.cloud, "post", AsyncMock(side_effect=[audio, transcript])) as post:
                    spoken = client.post("/api/voice/speak", json={"text": "Fictional dispatch brief"})
                    self.assertEqual(spoken.content, b"demo-audio")
                    result = client.post("/api/voice/transcribe", content=b"demo-mic",
                                         headers={"Content-Type": "audio/webm;codecs=opus"})
                    self.assertEqual(result.json(), {"text": "What did the caller report?"})
                    self.assertEqual(post.await_args_list[0].kwargs["json"]["text"], "Fictional dispatch brief")
                    self.assertEqual(post.await_args_list[1].kwargs["files"]["file"][1], b"demo-mic")


if __name__ == "__main__":
    unittest.main()
