import json

from django.test import Client, TestCase

from scoring.models import Lead
from scoring.scorer import score_lead


class ScorerTests(TestCase):
    def test_big_budget_big_company_finance_is_hot(self):
        score, tier, reasons = score_lead(
            company_size=500, monthly_budget=150000, industry="finance", message=""
        )
        self.assertEqual(score, 80)  # 40 + 25 + 15
        self.assertEqual(tier, "hot")
        self.assertTrue(any("budget" in r for r in reasons))

    def test_small_low_budget_is_cold(self):
        score, tier, _ = score_lead(
            company_size=3, monthly_budget=5000, industry="other", message=""
        )
        self.assertEqual(score, 5)
        self.assertEqual(tier, "cold")

    def test_keywords_push_warm_to_hot(self):
        base, _, _ = score_lead(
            company_size=60, monthly_budget=60000, industry="ecommerce", message=""
        )
        boosted, tier, reasons = score_lead(
            company_size=60,
            monthly_budget=60000,
            industry="ecommerce",
            message="Need a demo this week, send pricing",
        )
        self.assertEqual(boosted, base + 22)
        self.assertEqual(tier, "hot")
        self.assertTrue(any("urgency" in r for r in reasons))

    def test_score_capped_at_100(self):
        score, _, _ = score_lead(
            company_size=1000,
            monthly_budget=500000,
            industry="finance",
            message="urgent demo pricing buy",
        )
        self.assertEqual(score, 100)

    def test_unknown_industry_uses_other_weight(self):
        _, _, reasons = score_lead(
            company_size=10, monthly_budget=10000, industry="mining", message=""
        )
        self.assertTrue(any("'mining'" in r and "+5" in r for r in reasons))


class ApiTests(TestCase):

    def test_numeric_fields_are_whole_numbers(self):
        for value in [True, 1.9, 2**65]:
            self.assertEqual(self._create(company_size=value).status_code, 400)
        self.assertEqual(self._create(name=None).status_code, 400)

    def test_negative_limit_returns_bad_request(self):
        self.assertEqual(self.client.get("/api/leads?limit=-1").status_code, 400)

    def setUp(self):
        self.client = Client()

    def _create(self, **overrides):
        payload = {
            "name": "Asha Rao",
            "email": "asha@example.com",
            "company_size": 120,
            "monthly_budget": 150000,
            "industry": "ecommerce",
            "message": "want a demo",
        }
        payload.update(overrides)
        return self.client.post(
            "/api/leads", data=json.dumps(payload), content_type="application/json"
        )

    def test_create_lead_returns_score_and_reasons(self):
        resp = self._create()
        self.assertEqual(resp.status_code, 201)
        body = resp.json()
        self.assertEqual(body["tier"], "hot")  # 40 + 15 + 10 + 10(buying) = 75
        self.assertEqual(body["score"], 75)
        self.assertIn("reasons", body)
        self.assertEqual(Lead.objects.count(), 1)

    def test_create_missing_field_is_400(self):
        resp = self.client.post(
            "/api/leads",
            data=json.dumps({"name": "x"}),
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 400)
        self.assertIn("missing fields", resp.json()["detail"])

    def test_create_invalid_json_is_400(self):
        resp = self.client.post(
            "/api/leads", data="{not json", content_type="application/json"
        )
        self.assertEqual(resp.status_code, 400)

    def test_non_integer_numbers_are_400(self):
        resp = self._create(company_size="big")
        self.assertEqual(resp.status_code, 400)

    def test_list_filter_by_tier(self):
        self._create()
        self._create(monthly_budget=1000, company_size=2, industry="other", message="")
        hot = self.client.get("/api/leads?tier=hot").json()
        cold = self.client.get("/api/leads?tier=cold").json()
        self.assertEqual(hot["count"], 1)
        self.assertEqual(cold["count"], 1)

    def test_list_rejects_bad_tier(self):
        resp = self.client.get("/api/leads?tier=lukewarm")
        self.assertEqual(resp.status_code, 400)

    def test_detail_includes_reasons_and_404s(self):
        lead_id = self._create().json()["id"]
        detail = self.client.get(f"/api/leads/{lead_id}")
        self.assertEqual(detail.status_code, 200)
        self.assertIn("reasons", detail.json())
        self.assertEqual(self.client.get("/api/leads/9999").status_code, 404)

    def test_stats_counts_and_average(self):
        self._create()
        self._create(monthly_budget=2000, company_size=4, industry="other", message="")
        stats = self.client.get("/api/stats").json()
        self.assertEqual(stats["total"], 2)
        self.assertEqual(stats["by_tier"]["hot"], 1)
        self.assertEqual(stats["by_tier"]["cold"], 1)
        self.assertGreater(stats["average_score"], 0)

    def test_health(self):
        self.assertEqual(self.client.get("/api/health").json()["status"], "ok")
