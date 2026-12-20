import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from scripts import brain


class BrainTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temporary.name) / "brain.db"
        brain.init(self.db_path)

    def tearDown(self):
        self.temporary.cleanup()

    def test_init_creates_wal_fts5_and_expected_tables(self):
        result = brain.stats(self.db_path)

        self.assertTrue(result["fts5"])
        self.assertEqual(result["counts"]["memoria_episodica"], 0)
        self.assertFalse(result["vectors"])

    def test_remember_recall_and_context_redaction(self):
        episode_id = brain.remember(
            "La idea alpha mejora el proyecto de automatización.",
            tipo="observacion",
            contexto={"api_key": "do-not-store", "source": "person@example.org"},
            importancia=4,
            tags=["automatizacion"],
            db_path=self.db_path,
        )

        results = brain.recall("alpha automatización", db_path=self.db_path)

        self.assertEqual(results[0]["id"], episode_id)
        self.assertEqual(results[0]["contexto"]["api_key"], "[DATO_SENSIBLE_REDACTADO]")
        self.assertEqual(results[0]["contexto"]["source"], "[CORREO_REDACTADO]")
        self.assertGreater(results[0]["score"], 0)

    def test_recall_weights_recent_results_and_keyword_matches(self):
        old_id = brain.remember(
            "shared topic", importancia=1, db_path=self.db_path
        )
        recent_id = brain.remember(
            "shared topic", importancia=1, db_path=self.db_path
        )
        old_timestamp = (datetime.now(timezone.utc) - timedelta(days=365)).isoformat()
        with brain.connect(self.db_path) as connection:
            connection.execute(
                "UPDATE memoria_episodica SET ts=? WHERE id=?",
                (old_timestamp, old_id),
            )

        results = brain.recall("shared", db_path=self.db_path)

        self.assertEqual(results[0]["id"], recent_id)
        self.assertEqual({row["id"] for row in results}, {old_id, recent_id})

    def test_working_memory_supports_ttl_and_json_null(self):
        brain.working("temporary", {"state": "ready"}, ttl_seconds=0, db_path=self.db_path)
        self.assertIsNone(brain.working("temporary", db_path=self.db_path))

        brain.working("explicit-null", None, db_path=self.db_path)
        self.assertIsNone(brain.working("explicit-null", db_path=self.db_path))
        self.assertEqual(brain.stats(self.db_path)["counts"]["memoria_trabajo"], 1)

    def test_facts_skills_and_extractive_consolidation(self):
        brain.remember_fact(
            "producto", "nicho", "software", confianza=0.8, fuente="humano", db_path=self.db_path
        )
        brain.remember_skill("testing", ["run unit tests"], success=True, db_path=self.db_path)
        brain.remember("Aprobación humana pendiente.", tipo="decision", db_path=self.db_path)

        facts = brain.recall_facts("producto", db_path=self.db_path)
        skill = brain.recall_skill("testing", db_path=self.db_path)
        summary = brain.consolidate(db_path=self.db_path)

        self.assertEqual(facts[0]["valor"], "software")
        self.assertEqual(skill["exito_count"], 1)
        self.assertEqual(summary["method"], "extractive")
        self.assertIn("Aprobación humana", summary["summary"])

    def test_expired_work_and_episode_are_deleted(self):
        now = datetime.now(timezone.utc)
        brain.working("old", "temporary", ttl_seconds=0, db_path=self.db_path)
        brain.remember("expired event", expire_days=0, db_path=self.db_path)

        result = brain.forget_expired(now=now + timedelta(seconds=1), db_path=self.db_path)

        self.assertEqual(result, {"working_deleted": 1, "episodes_deleted": 1})
        self.assertEqual(brain.recall("expired event", db_path=self.db_path), [])

    def test_model_consolidation_requires_explicit_free_provider_opt_in(self):
        brain.remember("approved factual note", db_path=self.db_path)
        with self.assertRaisesRegex(RuntimeError, "proveedor gratuito"):
            brain.consolidate(use_model=True, db_path=self.db_path)

    def test_large_database_is_snapshotted_before_vacuum(self):
        brain.remember("archive-safe note", db_path=self.db_path)
        archive = Path(self.temporary.name) / "archive.json"
        with (
            patch("scripts.brain.MAX_DB_BYTES", 0),
            patch("scripts.brain.safe_path", return_value=archive),
        ):
            result = brain.archive_if_large(
                self.db_path,
                now=datetime(2026, 12, 20, tzinfo=timezone.utc),
            )

        self.assertTrue(result["archived"])
        self.assertIn("memoria_episodica", archive.read_text(encoding="utf-8"))

    def test_rejects_non_finite_numbers_and_invalid_episode_types(self):
        with self.assertRaises(ValueError):
            brain.remember("bad importance", importancia=float("inf"), db_path=self.db_path)
        with self.assertRaises(ValueError):
            brain.remember("bad type", tipo="command", db_path=self.db_path)


if __name__ == "__main__":
    unittest.main()
