# Lead Scorer API

Django REST-style API that scores inbound sales leads with transparent,
rule-based scoring. Every point a lead gets is returned in a `reasons`
list, so the score is auditable instead of a black box.

Built as a Python/Django project sample. The demo database is SQLite in
`/tmp` on the deployed instance, so data resets between cold starts.

## Endpoints

- `POST /api/leads` — create and score a lead. Body: `name`, `email`,
  `company_size`, `monthly_budget` (INR), `industry`, optional `message`.
  Returns the lead with its score, tier and scoring reasons.
- `GET /api/leads?tier=hot&limit=50` — list leads, filter by tier
  (`hot`/`warm`/`cold`).
- `GET /api/leads/<id>` — one lead with its scoring reasons.
- `GET /api/stats` — totals, per-tier counts, average score.
- `GET /api/health` — liveness.
- `GET /` — small dashboard that exercises the API.

## Scoring rules (`scoring/scorer.py`)

- Budget: >= 100k INR/month +40, 50-100k +30, 10-50k +15
- Company size: >= 200 +25, 50-199 +15, 10-49 +8
- Industry: finance +15, healthcare +12, ecommerce +10, education +8, other +5
- Message keywords: urgency +12, buying intent +10
- Capped at 100. Tiers: hot >= 70, warm >= 40, else cold.

## Tests

16 tests covering every scoring rule, tier boundary, validation error and
endpoint:

```
python manage.py test
```

## Deploy

Vercel's Python/Django runtime serves `config/wsgi.py:application`
directly; it migrates the SQLite demo database into `/tmp` at cold start,
and `vercel.json` is intentionally empty (auto-detection).

## Input and retry behaviour

Company size and monthly budget must be whole numbers. Negative list limits return a validation error.
