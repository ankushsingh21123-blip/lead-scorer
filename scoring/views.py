import json
from pathlib import Path

from django.http import HttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_http_methods

from scoring.middleware import bad_request
from scoring.models import Lead
from scoring.scorer import score_lead

INDEX_HTML = Path(__file__).resolve().parent.parent / "index.html"

REQUIRED_FIELDS = ["name", "email", "company_size", "monthly_budget", "industry"]


def health(request):
    return JsonResponse({"status": "ok"})


@require_GET
def dashboard(request):
    return HttpResponse(INDEX_HTML.read_text(), content_type="text/html")


@csrf_exempt
@require_http_methods(["GET", "POST"])
def leads_collection(request):
    if request.method == "POST":
        return _create_lead(request)
    return _list_leads(request)


def _create_lead(request):
    try:
        payload = json.loads(request.body or "{}")
    except json.JSONDecodeError:
        return bad_request("body must be valid JSON")

    if not isinstance(payload, dict):
        return bad_request("expected a JSON object")
    missing = [f for f in REQUIRED_FIELDS if f not in payload]
    if missing:
        return bad_request(f"missing fields: {', '.join(missing)}")

    try:
        for key in ("company_size", "monthly_budget"):
            value = payload[key]
            if isinstance(value, bool) or (isinstance(value, float) and not value.is_integer()):
                raise ValueError
        company_size = int(payload["company_size"])
        monthly_budget = int(payload["monthly_budget"])
    except (TypeError, ValueError, OverflowError):
        return bad_request("company_size and monthly_budget must be integers")
    if company_size <= 0 or monthly_budget < 0:
        return bad_request("company_size must be > 0 and monthly_budget >= 0")

    if max(company_size, monthly_budget) >= 2**63:
        return bad_request("company_size or monthly_budget exceeds storage limits")
    if not all(isinstance(payload[k], str) and payload[k].strip() for k in ("name", "email", "industry")):
        return bad_request("name, email and industry must be nonempty text")
    message = str(payload.get("message", ""))
    score, tier, reasons = score_lead(
        company_size=company_size,
        monthly_budget=monthly_budget,
        industry=str(payload["industry"]),
        message=message,
    )
    lead = Lead.objects.create(
        name=str(payload["name"])[:120],
        email=str(payload["email"]),
        company_size=company_size,
        monthly_budget=monthly_budget,
        industry=str(payload["industry"])[:60],
        message=message,
        score=score,
        tier=tier,
        reasons=json.dumps(reasons),
    )
    return JsonResponse(lead.as_dict(with_reasons=True), status=201)


def _list_leads(request):
    leads = Lead.objects.all()
    tier = request.GET.get("tier")
    if tier:
        if tier not in ("hot", "warm", "cold"):
            return bad_request("tier must be hot, warm or cold")
        leads = leads.filter(tier=tier)
    try:
        limit = min(int(request.GET.get("limit", "50")), 200)
    except ValueError:
        return bad_request("limit must be an integer")
    if limit < 0:
        return bad_request("limit cannot be negative")
    return JsonResponse({"count": leads.count(), "leads": [l.as_dict() for l in leads[:limit]]})


@require_GET
def lead_detail(request, lead_id):
    try:
        lead = Lead.objects.get(id=lead_id)
    except Lead.DoesNotExist:
        return JsonResponse({"error": "not_found"}, status=404)
    return JsonResponse(lead.as_dict(with_reasons=True))


@require_GET
def stats(request):
    leads = Lead.objects.all()
    by_tier = {"hot": 0, "warm": 0, "cold": 0}
    total_score = 0
    for lead in leads:
        by_tier[lead.tier] += 1
        total_score += lead.score
    count = leads.count()
    return JsonResponse(
        {
            "total": count,
            "by_tier": by_tier,
            "average_score": round(total_score / count, 2) if count else 0,
        }
    )
