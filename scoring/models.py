import json

from django.db import models


class Lead(models.Model):
    TIER_CHOICES = [("hot", "hot"), ("warm", "warm"), ("cold", "cold")]

    name = models.CharField(max_length=120)
    email = models.EmailField()
    company_size = models.PositiveIntegerField()
    monthly_budget = models.PositiveIntegerField(help_text="INR per month")
    industry = models.CharField(max_length=60)
    message = models.TextField(blank=True, default="")
    score = models.PositiveIntegerField(default=0)
    tier = models.CharField(max_length=8, choices=TIER_CHOICES, default="cold")
    reasons = models.TextField(default="[]", help_text="JSON list of scoring reasons")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-score", "-created_at"]

    def reason_list(self):
        return json.loads(self.reasons)

    def as_dict(self, with_reasons=False):
        data = {
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "company_size": self.company_size,
            "monthly_budget": self.monthly_budget,
            "industry": self.industry,
            "score": self.score,
            "tier": self.tier,
            "created_at": self.created_at.isoformat(),
        }
        if with_reasons:
            data["reasons"] = self.reason_list()
        return data
