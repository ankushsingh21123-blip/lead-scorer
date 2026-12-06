"""Transparent rule-based lead scoring.

Every point is explained in the returned reasons list, so a sales rep can
see exactly why a lead landed in its tier. No black-box model: the rules
below are the whole model, and the unit tests pin each one.
"""

URGENCY_KEYWORDS = ["urgent", "asap", "immediately", "this week", "deadline"]
BUYING_KEYWORDS = ["pricing", "quote", "demo", "trial", "purchase", "buy"]
INDUSTRY_WEIGHTS = {
    "finance": 15,
    "healthcare": 12,
    "ecommerce": 10,
    "education": 8,
    "other": 5,
}

TIER_HOT = 70
TIER_WARM = 40


def score_lead(*, company_size, monthly_budget, industry, message):
    """Return (score, tier, reasons) for one lead."""
    score = 0
    reasons = []

    if monthly_budget >= 100000:
        score += 40
        reasons.append("budget >= 100000 INR/month: +40")
    elif monthly_budget >= 50000:
        score += 30
        reasons.append("budget 50000-99999 INR/month: +30")
    elif monthly_budget >= 10000:
        score += 15
        reasons.append("budget 10000-49999 INR/month: +15")
    else:
        reasons.append("budget below 10000 INR/month: +0")

    if company_size >= 200:
        score += 25
        reasons.append("company size >= 200: +25")
    elif company_size >= 50:
        score += 15
        reasons.append("company size 50-199: +15")
    elif company_size >= 10:
        score += 8
        reasons.append("company size 10-49: +8")
    else:
        reasons.append("company size below 10: +0")

    industry_key = (industry or "").strip().lower()
    weight = INDUSTRY_WEIGHTS.get(industry_key, INDUSTRY_WEIGHTS["other"])
    score += weight
    reasons.append(f"industry '{industry_key or 'other'}': +{weight}")

    text = (message or "").lower()
    urgency_hits = [w for w in URGENCY_KEYWORDS if w in text]
    if urgency_hits:
        score += 12
        reasons.append(f"urgency keywords {urgency_hits}: +12")
    buying_hits = [w for w in BUYING_KEYWORDS if w in text]
    if buying_hits:
        score += 10
        reasons.append(f"buying-intent keywords {buying_hits}: +10")

    score = min(score, 100)
    if score >= TIER_HOT:
        tier = "hot"
    elif score >= TIER_WARM:
        tier = "warm"
    else:
        tier = "cold"
    reasons.append(f"total {score} -> tier '{tier}'")
    return score, tier, reasons
