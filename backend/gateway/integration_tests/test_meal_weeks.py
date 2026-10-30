"""Real transaction checks using the disposable schema from persistence tests."""

import unittest
from datetime import date
from uuid import uuid4

import psycopg
import test_retry_persistence as persistence

from gateway.services.meal_plans import Ingredient, PlannedMeal, saved_plan_shopping_items
from gateway.services.meal_weeks import (
    WeekAssignment,
    WeekEdit,
    assign_plan,
    edit_plan,
    plan_payload,
    read_plan,
)
from gateway.store import meal_weeks


@unittest.skipUnless(persistence.DSN, "Set ZIA_TEST_DATABASE_URL for isolated PostgreSQL checks")
class MealWeekPersistenceTests(unittest.TestCase):
    fetch = persistence.RetryPersistenceTests.fetch
    concurrent = persistence.RetryPersistenceTests.concurrent

    @classmethod
    def setUpClass(cls):
        persistence.RetryPersistenceTests.setUpClass.__func__(cls)

    @classmethod
    def tearDownClass(cls):
        persistence.RetryPersistenceTests.tearDownClass.__func__(cls)

    def setUp(self):
        persistence.RetryPersistenceTests.setUp(self)
        self.profile = {"preferences": {}, "pantry": {"items": []}}
        self.start = date(2026, 10, 26)
        def dinner(day, name, quantity, unit):
            return PlannedMeal(day=day, recipe_id=name, title=f"{name} dinner", servings=2,
                               ingredients=[Ingredient(name=name, quantity=quantity, unit=unit, source_text=name)],
                               instructions=[f"Cook {name} according to packet instructions."])
        self.plan = plan_payload([dinner(1, "rice", 0.75, "cup"), dinner(2, "salt", None, "")], self.profile)
        self.source_id = self.artifacts.create_artifact(1, "meal_plan", "Synthetic original", self.plan)

    def builder(self, cur, ids, current):
        source = meal_weeks.read_artifact(cur, self.source_id, ids)
        assignment = WeekAssignment(source_artifact_id=self.source_id, starts_on=self.start, timezone="UTC",
                                    meals=[{"source_day": 1, "date": "2026-10-26"},
                                           {"source_day": 2, "date": "2026-10-28"}])
        return assign_plan(source["payload"], assignment, self.profile)

    def preview(self, expected=None, builder=None, uid=1):
        return meal_weeks.revise_week(uid, self.start, "UTC", expected, {"operation": "assign"}, builder or self.builder)

    def save(self, preview, key=None, expected=None, builder=None, uid=1, data=None):
        return meal_weeks.revise_week(uid, self.start, "UTC", expected,
                                      data or {"operation": "assign", "preview_hash": preview["preview_hash"]},
                                      builder or self.builder, key or uuid4(), preview["preview_hash"])

    def first_week(self):
        return self.save(self.preview())

    def move_builder(self, cur, ids, current):
        return edit_plan(current["payload"], self.start,
                         WeekEdit(operation="move", date="2026-10-26", target_date="2026-10-27"), self.profile)

    def test_preview_does_not_create_a_week_and_concurrent_retries_create_one_receipt(self):
        preview = self.preview()
        self.assertEqual(self.fetch("SELECT count(*) FROM ai_artifacts")[0], 1)
        key = uuid4()
        results = self.concurrent([lambda: self.save(preview, key) for _ in range(5)])
        self.assertEqual(len({result["artifact"]["id"] for result in results}), 1)
        self.assertEqual(self.fetch("SELECT count(*) FROM ai_artifacts")[0], 2)
        self.assertEqual(results[0]["meal_dates"], [{"day": 1, "date": "2026-10-26"}, {"day": 3, "date": "2026-10-28"}])

    def test_household_members_racing_to_assign_cannot_create_two_active_heads(self):
        first, second = self.preview(uid=1), self.preview(uid=2)
        def save(uid, preview):
            try:
                return self.save(preview, uid=uid)
            except meal_weeks.WeekConflict:
                return None
        results = self.concurrent([lambda: save(1, first), lambda: save(2, second)])
        self.assertEqual(sum(result is not None for result in results), 1)
        self.assertEqual(meal_weeks.get_week(1, self.start)["artifact"]["id"], meal_weeks.get_week(2, self.start)["artifact"]["id"])

    def test_concurrent_dinner_edits_have_one_winner_without_lost_updates(self):
        first = self.first_week()
        artifact_id = first["artifact"]["id"]
        preview = self.preview(artifact_id, self.move_builder)
        def save():
            try:
                return self.save(preview, expected=artifact_id, builder=self.move_builder)
            except meal_weeks.WeekConflict as exc:
                return exc
        results = self.concurrent([save, save])
        self.assertEqual(sum(isinstance(result, dict) for result in results), 1)
        winner = next(result for result in results if isinstance(result, dict))
        conflict = next(result for result in results if isinstance(result, meal_weeks.WeekConflict))
        self.assertEqual(conflict.current_artifact_id, winner["artifact"]["id"])
        self.assertEqual(winner["revision"], 2)

    def test_old_version_and_active_trip_keep_original_recipe_quantities(self):
        first = self.first_week()
        original_id = first["artifact"]["id"]
        items = saved_plan_shopping_items(read_plan(first["artifact"]["payload"]), self.profile, False)
        sid = self.groceries.create_grocery_session(1, items, artifact_id=original_id)
        before = self.groceries.get_session(sid, 1)
        original = self.artifacts.get_artifact(original_id, 1)
        preview = self.preview(original_id, self.move_builder)
        changed = self.save(preview, expected=original_id, builder=self.move_builder)
        self.assertNotEqual(changed["artifact"]["id"], original_id)
        self.assertEqual(self.artifacts.get_artifact(original_id, 1), original)
        self.assertEqual(self.groceries.get_session(sid, 1), before)
        self.assertEqual(self.artifacts.get_artifact(self.source_id, 1)["payload"], self.plan)

    def test_preview_drift_cannot_save_unreviewed_recipe_or_quantity_changes(self):
        preview = self.preview()
        def changed(cur, ids, current):
            payload = self.builder(cur, ids, current)
            payload["meal_plan"]["meals"][0]["title"] = "Changed after preview"
            return payload
        with self.assertRaises(meal_weeks.WeekConflict):
            self.save(preview, builder=changed)
        self.assertIsNone(meal_weeks.get_week(1, self.start))

    def test_failed_commit_rolls_back_then_same_operation_can_retry(self):
        preview = self.preview()
        with psycopg.connect(self.dsn, autocommit=True) as conn:
            conn.execute("""CREATE FUNCTION reject_week() RETURNS TRIGGER AS $$
                BEGIN RAISE EXCEPTION 'synthetic after-write failure'; END; $$ LANGUAGE plpgsql;
                CREATE TRIGGER reject_week AFTER INSERT ON ai_artifacts FOR EACH ROW EXECUTE FUNCTION reject_week();""")
        key = uuid4()
        with self.assertRaises(psycopg.errors.RaiseException):
            self.save(preview, key)
        self.assertEqual(self.fetch("SELECT count(*) FROM ai_artifacts")[0], 1)
        with psycopg.connect(self.dsn, autocommit=True) as conn:
            conn.execute("DROP TRIGGER reject_week ON ai_artifacts")
        self.assertEqual(self.save(preview, key)["revision"], 1)

    def test_lost_response_retry_returns_original_receipt_after_another_edit(self):
        preview = self.preview()
        key = uuid4()
        first = self.save(preview, key)
        base = first["artifact"]["id"]
        edit_preview = self.preview(base, self.move_builder)
        self.save(edit_preview, expected=base, builder=self.move_builder)
        self.assertEqual(self.save(preview, key), first)
        with self.assertRaises(meal_weeks.WeekConflict):
            self.save(preview, key, data={"operation": "different"})

    def test_other_household_cannot_read_or_assign_an_unauthorized_source(self):
        self.first_week()
        self.assertIsNone(meal_weeks.get_week(3, self.start))
        with self.assertRaises(LookupError):
            self.preview(uid=3)

    def test_ordinary_artifact_writes_cannot_forge_week_metadata_or_delete_revisions(self):
        first = self.first_week()
        fake = {**self.plan, "_zia_week": self.artifacts.get_artifact(first["artifact"]["id"], 1)["payload"]["_zia_week"]}
        fake_id = self.artifacts.create_artifact(1, "meal_plan", "Ordinary copy", fake)
        self.assertNotIn("_zia_week", self.artifacts.get_artifact(fake_id, 1)["payload"])
        self.assertFalse(self.artifacts.delete_artifact(first["artifact"]["id"], 1))
        self.assertTrue(self.artifacts.delete_artifact(fake_id, 1))

    def test_an_earlier_snapshot_can_be_restored_as_a_new_revision(self):
        first = self.first_week()
        base = first["artifact"]["id"]
        moved = self.save(self.preview(base, self.move_builder), expected=base, builder=self.move_builder)
        def restore(cur, ids, current):
            return {key: value for key, value in meal_weeks.read_artifact(cur, base, ids)["payload"].items()
                    if not key.startswith("_zia_")}
        preview = self.preview(moved["artifact"]["id"], restore)
        restored = self.save(preview, expected=moved["artifact"]["id"], builder=restore)
        self.assertEqual(restored["revision"], 3)
        self.assertEqual(restored["meal_dates"], first["meal_dates"])
        self.assertEqual(restored["week_id"], first["week_id"])

    def test_real_http_routes_preview_commit_move_and_replay_against_postgres(self):
        import os
        from unittest.mock import patch

        from cryptography.hazmat.primitives import serialization
        from cryptography.hazmat.primitives.asymmetric import rsa
        from fastapi import FastAPI
        from fastapi.testclient import TestClient

        from gateway.services.meal_plans import PlanRecipe

        key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        keys = {
            "JWT_PRIVATE_PEM": key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                                  serialization.NoEncryption()).decode(),
            "JWT_PUBLIC_PEM": key.public_key().public_bytes(serialization.Encoding.PEM,
                                                             serialization.PublicFormat.SubjectPublicKeyInfo).decode(),
        }
        with patch.dict(os.environ, keys):
            from gateway.auth.dependencies import get_current_user
            from gateway.routes import meal_weeks as routes
        app = FastAPI()
        app.include_router(routes.router, prefix="/v1")
        app.dependency_overrides[get_current_user] = lambda: 1
        with TestClient(app) as client, patch.object(routes, "get_or_create_profile", return_value=self.profile):
            assignment = {"source_artifact_id": self.source_id, "starts_on": "2026-10-26", "timezone": "UTC",
                          "meals": [{"source_day": 1, "date": "2026-10-26"}, {"source_day": 2, "date": "2026-10-28"}]}
            preview = client.post("/v1/meal-weeks/preview", json=assignment)
            self.assertEqual(preview.status_code, 200, preview.text)
            request = {**assignment, "request_id": str(uuid4()), "preview_hash": preview.json()["preview_hash"]}
            saved = client.post("/v1/meal-weeks", json=request)
            self.assertEqual(saved.status_code, 200, saved.text)
            first = saved.json()
            artifact_id = first["artifact"]["id"]
            edit = {"operation": "move", "date": "2026-10-26", "target_date": "2026-10-27"}
            preview = client.post(f"/v1/meal-weeks/{artifact_id}/preview", json=edit)
            self.assertEqual(preview.status_code, 200, preview.text)
            changed = client.post(f"/v1/meal-weeks/{artifact_id}/revisions", json={
                **edit, "request_id": str(uuid4()), "preview_hash": preview.json()["preview_hash"]})
            self.assertEqual(changed.status_code, 200, changed.text)
            self.assertEqual(changed.json()["revision"], 2)
            self.assertEqual(changed.json()["meal_dates"][0]["date"], "2026-10-27")
            moved_id = changed.json()["artifact"]["id"]
            recipe = PlanRecipe(recipe_id="beans", title="Beans dinner", servings=2,
                                ingredients=[Ingredient(name="beans", quantity=1.5, unit="can", source_text="1.5 cans beans")],
                                instructions=["Heat beans through according to packet instructions."])
            with patch.object(routes, "_recipes", return_value={"beans": recipe}):
                edit = {"operation": "replace", "date": "2026-10-27", "recipe_id": "beans", "servings": 2}
                preview = client.post(f"/v1/meal-weeks/{moved_id}/preview", json=edit)
                self.assertEqual(preview.status_code, 200, preview.text)
                replacement = client.post(f"/v1/meal-weeks/{moved_id}/revisions", json={
                    **edit, "request_id": str(uuid4()), "preview_hash": preview.json()["preview_hash"]})
                self.assertEqual(replacement.status_code, 200, replacement.text)
                self.assertEqual(replacement.json()["artifact"]["payload"]["meal_plan"]["meals"][0]["recipe_id"], "beans")
            changed_id = replacement.json()["artifact"]["id"]
            restore = {"operation": "restore", "restore_artifact_id": artifact_id}
            preview = client.post(f"/v1/meal-weeks/{changed_id}/preview", json=restore)
            self.assertEqual(preview.status_code, 200, preview.text)
            restored = client.post(f"/v1/meal-weeks/{changed_id}/revisions", json={
                **restore, "request_id": str(uuid4()), "preview_hash": preview.json()["preview_hash"]})
            self.assertEqual(restored.status_code, 200, restored.text)
            self.assertEqual(restored.json()["revision"], 4)
            self.assertEqual(restored.json()["meal_dates"], first["meal_dates"])
            self.assertEqual(restored.json()["artifact"]["payload"]["meal_plan"], first["artifact"]["payload"]["meal_plan"])
            self.assertEqual(client.post("/v1/meal-weeks", json=request).json(), first)
            self.assertEqual(client.get("/v1/meal-weeks/2026-10-26").json()["week"]["revision"], 4)
            self.assertEqual(client.post(f"/v1/meal-weeks/{artifact_id}/preview", json=edit).status_code, 409)

    def test_current_period_covers_local_today_and_ignores_future_or_expired_plans(self):
        original = self.first_week()
        def assign(start, first, second):
            request = WeekAssignment(source_artifact_id=self.source_id, starts_on=start, timezone="UTC",
                                     meals=[{"source_day": 1, "date": first}, {"source_day": 2, "date": second}])
            def content(cur, ids, current):
                source = meal_weeks.read_artifact(cur, self.source_id, ids)
                return assign_plan(source["payload"], request, self.profile)
            data = {"operation": "assign", **request.model_dump(mode="json")}
            preview = meal_weeks.revise_week(1, request.starts_on, "UTC", None, data, content)
            return meal_weeks.revise_week(1, request.starts_on, "UTC", None, data, content, uuid4(), preview["preview_hash"])
        rolling = assign("2026-10-29", "2026-10-29", "2026-10-31")
        future = assign("2026-11-02", "2026-11-02", "2026-11-04")
        self.assertEqual(meal_weeks.get_active_week(1, date(2026, 10, 28))["artifact"]["id"], original["artifact"]["id"])
        self.assertEqual(meal_weeks.get_active_week(1, date(2026, 10, 29))["artifact"]["id"], rolling["artifact"]["id"])
        self.assertEqual(meal_weeks.get_active_week(1, date(2026, 11, 2))["artifact"]["id"], future["artifact"]["id"])
        self.assertIsNone(meal_weeks.get_active_week(1, date(2026, 11, 9)))
