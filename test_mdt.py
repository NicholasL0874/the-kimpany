"""Regression tests for fictional dispatch records and optional-service boundaries."""
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import AsyncMock, patch

import httpx
from fastapi.testclient import TestClient

import local_ollama_backend as backend
import demo_scenarios as showcase
import voice_routes


class DispatchBoundaryTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.enterContext(patch.object(backend, "DB_PATH", Path(temporary.name) / "demo.sqlite3"))

    @staticmethod
    def address(street="Juniper Lantern Dr", unit="307"):
        return {"street_number": "1864", "street_name": street, "unit_number": unit}

    def test_address_aliases_and_unit_isolation(self):
        backend.seed_database()
        for street, unit in [("Juniper Lantern Drive", "Apt 307"), ("juniper lantern dr.", "#307"),
                             ("Juniper  Lantern Dr", "Unit #307")]:
            with self.subTest(street=street, unit=unit):
                request = backend.BriefRequest(**self.address(street, unit))
                data = backend.snapshot(request)
                self.assertEqual(data["call_id"], "SHOW-DOOR")
                self.assertEqual([alert["source_id"] for alert in data["alerts"]], ["SHOW-DOOR-P01-REC"])
                self.assertEqual(data["history"], {"unit": 3, "building": 40})
                self.assertEqual({record["record_id"] for record in data["sources"]},
                                 {"SHOW-DOOR-CAD", "SHOW-DOOR-P01-REC", "SHOW-DOOR-P02-REC", "SHOW-DOOR-P03-REC"})
        neighbor = backend.snapshot(backend.BriefRequest(**self.address(unit="Apt. 308")))
        self.assertEqual(neighbor["alerts"], [])
        self.assertIn("pried patio door", neighbor["sources"][0]["body_text"])
        unresolved = backend.snapshot(backend.BriefRequest(**self.address(unit="")))
        self.assertEqual(unresolved["alerts"], [])
        self.assertEqual(unresolved["sources"], [])
        self.assertIn("No unit provided", unresolved["address_warning"])
        typo = backend.snapshot(backend.BriefRequest(**self.address(street="Juniper Lant ern Drive")))
        self.assertEqual(typo["alerts"], [])
        self.assertEqual(typo["sources"], [])
        self.assertIn("Check the street spelling", typo["address_warning"])

    def test_coordinate_upgrade_preserves_preexisting_alert_and_location(self):
        old_schema = backend.SCHEMA.replace(
            "    longitude REAL CHECK (longitude BETWEEN -180 AND 180),\n", ""
        ).replace(
            "    latitude REAL CHECK (latitude BETWEEN -85 AND 85),\n", ""
        ).replace("    label TEXT NOT NULL,\n    source_id TEXT", "    label TEXT NOT NULL").replace(
            "    revision INTEGER NOT NULL DEFAULT 1,\n    archived INTEGER NOT NULL DEFAULT 0 CHECK (archived IN (0, 1))",
            "    revision INTEGER NOT NULL DEFAULT 1",
        )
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
            civic = backend.call_row(db, "SHOW-PLAZA")
            self.assertIsNotNone(civic["longitude"])
            self.assertIsNotNone(civic["latitude"])

    def test_latest_note_shortcut_does_not_answer_unrelated_questions(self):
        backend.seed_database()
        sources = backend.snapshot(backend.BriefRequest(**self.address()))["sources"]
        self.assertIsNone(backend.simple_answer("What color is the moon in this call?", sources))
        self.assertIsNone(backend.simple_answer("What was the apartment color in the latest dispatch note?", sources))
        latest = backend.simple_answer("What does the latest dispatch note report?", sources)
        self.assertEqual(latest["source_case_number"], "SHOW-DOOR-CAD")

    def test_showcase_calls_and_exact_apartment_history(self):
        backend.seed_database()
        backend.seed_database()
        calls = backend.calls()
        self.assertEqual(len(calls), 25)
        self.assertEqual(len({call["incident"] for call in calls}), 25)
        codes = backend.load_codes()
        scripted = {item["call_id"]: item for item in showcase.scripts()}
        for call in calls:
            with self.subTest(call=call["call_id"]):
                request = backend.BriefRequest(**{key: call[key] for key in
                                                      ("street_number", "street_name", "unit_number", "call_id")})
                data = backend.snapshot(request)
                preview = scripted[call["call_id"]]
                self.assertEqual(data["history"], preview["history"])
                self.assertGreaterEqual(data["history"]["unit"], 2)
                self.assertIn(data["sources"][0]["body_text"].split(".", 1)[0], codes)
                for bullet in preview["bullets"]:
                    self.assertTrue(backend.has_quote(data["sources"], bullet["citation"], bullet["quote"]))
        self.assertEqual(scripted["SHOW-ARGUMENT"]["history"], {"unit": 2, "building": 40})
        self.assertEqual(scripted["SHOW-DOOR"]["history"], {"unit": 3, "building": 40})
        self.assertNotIn("schizophrenia", scripted["SHOW-DOOR"]["spoken_brief"])
        for key, unit_count in (("SHOW-DOOR", 3), ("SHOW-ARGUMENT", 2)):
            with closing(backend.connect()) as db:
                saved = db.execute("SELECT COUNT(*) FROM dispatch_calls WHERE archived = 1 AND call_id LIKE ?",
                                   (key + "-P%",)).fetchone()[0]
            self.assertEqual(saved, 40)
            self.assertEqual(len(scripted[key]["sources"]), unit_count + 1)

    def test_old_showcase_is_retired_without_deleting_user_calls_and_updates(self):
        with closing(backend.connect()) as db, db:
            db.executescript(backend.SCHEMA)
            db.execute("""INSERT INTO master_locations (location_id, street_number, street_name, unit_number)
                          VALUES (99, '41', 'Test Rd', '')""")
            db.executemany(
                """INSERT INTO dispatch_calls (call_id, location_id, incident, priority, created_at)
                   VALUES (?, 99, 'Example', 2, '2026-09-19T12:00:00Z')""",
                [(key,) for key in ("DEMO-DOMESTIC", "DEMO-WELFARE", "DEMO-custom")],
            )
            db.executemany(
                """INSERT INTO source_records VALUES
                   (?, 99, 'CAD', 'Example', '2026-09-19T12:00:00Z', 'Example note.', ?, ?)""",
                [("HPD-26-051488", "DEMO-DOMESTIC", 1), ("HPD-26-084419", "DEMO-WELFARE", 1),
                 ("DEMO-CAD-user-update", "DEMO-WELFARE", 2), ("DEMO-CAD-user-initial", "DEMO-custom", 1)],
            )
        backend.seed_database()
        keys = {call["call_id"] for call in backend.calls()}
        self.assertIn("DEMO-custom", keys)
        self.assertNotIn("DEMO-DOMESTIC", keys)
        self.assertNotIn("DEMO-WELFARE", keys)
        with closing(backend.connect()) as db:
            self.assertIsNone(db.execute("SELECT 1 FROM source_records WHERE record_id = 'HPD-26-051488'").fetchone())
            self.assertIsNotNone(db.execute("SELECT 1 FROM source_records WHERE record_id = 'DEMO-CAD-user-update'").fetchone())
            self.assertEqual(db.execute("SELECT archived FROM dispatch_calls WHERE call_id = 'DEMO-WELFARE'").fetchone()[0], 1)
            self.assertEqual(db.execute("PRAGMA foreign_key_check").fetchall(), [])

    def test_break_in_update_keeps_observers_and_uncertainty_separate(self):
        backend.seed_database()
        note = ("UPDATE: Maintenance reports a loose latch knocking against the shared metal gate. "
                "Maintenance reports no visible damage to Unit 307's door. RP has not seen anyone at the door.")
        backend.add_update("SHOW-DOOR", backend.DispatchNote(note=note))
        data = backend.snapshot(backend.BriefRequest(**self.address()))
        misleading = {"id": "R1", "text": "Caller reports no one is at the door.",
                      "quote": "RP has not seen anyone at the door."}
        with patch.object(backend.app.state, "codes", backend.load_codes(), create=True):
            with self.assertRaisesRegex(ValueError, "limits of the observation"):
                backend.checked(misleading, data["sources"], True)
            spoken, bullets = backend.validated_brief(
                {"current": [misleading], "past": []}, data["sources"], data["history"]["unit"], data["alerts"],
            )
        self.assertIn("Maintenance reports a loose latch", spoken)
        self.assertIn("no visible damage", spoken)
        self.assertNotIn("no one is at the door", spoken)
        self.assertEqual(bullets[0]["quote"], note)

    def test_past_records_are_described_together(self):
        with TestClient(backend.app, base_url="http://127.0.0.1:8000") as client:
            def ask(question, **address):
                return client.post("/api/ask", json=self.address(**address) | {"question": question}).json()

            for question in ("Describe the past records from this unit.", "What happened here before?", "Any past records?"):
                with self.subTest(question=question):
                    answer = ask(question)["answer"]
                    self.assertTrue(answer.startswith("There are 3 past records at this unit."))
                    self.assertIn("split door jamb", answer)
                    self.assertIn("loose metal latch", answer)
                    self.assertIn("requested a welfare check", answer)
                    self.assertNotIn("schizophrenia", answer)
            for note in ("Officers logged a noise complaint.", "Long note. " + "More words here. " * 20):
                report = {"title": "Prior report", "happened_at": "2026-12-30T12:00:00Z", "note": note}
                self.assertEqual(client.post("/api/reports", json=self.address() | report).status_code, 201)
            answer = ask("Describe the past records")["answer"]
            self.assertIn("There are 5 past records", answer)
            self.assertIn("Here is the newest.", ask("Describe the last record")["answer"])
            self.assertIn("Here are the newest 3.", answer)
            self.assertLess(len(answer), 900)  # The longest text that the voice accepts.
            self.assertIsNone(backend.ASKS_PAST.fullmatch("Describe the past reports of noise"))
            self.assertIsNone(backend.ASKS_PAST.fullmatch("Describe the past records from unit 308"))

    def test_gate_code_is_given_only_when_a_record_has_one(self):
        with TestClient(backend.app, base_url="http://127.0.0.1:8000") as client:
            def ask(address):
                return client.post("/api/ask", json=address | {"question": "Is a gate code documented?"}).json()

            self.assertIn("don't give a gate or door code", ask(self.address())["answer"])
            for number, note in (("901", "Gate code is 0000."), ("902", "Use code 0000 for the front gate."),
                                 ("903", "Front door PIN is 0000."), ("904", "Lockbox at the rear, passcode 0000.")):
                with self.subTest(note=note):
                    address = {"street_number": number, "street_name": "Test Ln", "unit_number": "1"}
                    call = address | {"incident": "Noise", "priority": 3, "note": "Caller reports loud music. " + note}
                    self.assertEqual(client.post("/api/calls", json=call).status_code, 201)
                    self.assertEqual(ask(address)["verbatim_quote"], note)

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
