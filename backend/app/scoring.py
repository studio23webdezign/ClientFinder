from __future__ import annotations

import hashlib
import re
from datetime import datetime, timezone
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from app.models import Lead, RawCandidate

SERVICE_TERMS: dict[str, tuple[str, ...]] = {
    "graphic": (
        "graphic designer", "logo", "branding", "brand identity", "corporate identity",
        "flyer", "poster", "brochure", "packaging", "signage", "vehicle wrap",
        "social media graphics", "print design", "ui ux", "ui/ux", "graphic design",
    ),
    "web": (
        "web designer", "web developer", "website", "wordpress", "woocommerce",
        "shopify", "elementor", "ecommerce", "e-commerce", "landing page",
        "website redesign", "website repair", "web application", "web app",
        "website migration", "website maintenance",
    ),
    "ai": (
        "ai developer", "artificial intelligence", "ai agent", "agentic",
        "chatbot", "trading bot", "automation", "workflow automation",
        "rag", "retrieval augmented", "llm", "language model", "ai application",
        "ai app", "api integration", "document processing",
    ),
}

REQUIREMENT_TERMS = {
    "graphic": ("logo", "branding", "flyer", "poster", "brochure", "packaging", "signage", "ui/ux"),
    "web": ("wordpress", "woocommerce", "shopify", "elementor", "ecommerce", "redesign", "landing page", "website repair"),
    "ai": ("chatbot", "agent", "trading bot", "rag", "api integration", "document processing", "workflow automation"),
}

HOT_PATTERNS = (
    r"\blooking for\b",
    r"\bneed (?:someone|somebody|a|an|help)\b",
    r"\bneed\b",
    r"\bwho can (?:build|make|design|develop|create|fix)\b",
    r"\bcan anyone recommend\b",
    r"\bseeking (?:a |an )?(?:freelance |professional )?",
    r"\bhiring\b",
    r"\brequest(?:ing)? (?:a )?(?:quote|quotation|proposal)\b",
    r"\bpaid project\b",
    r"\bcommission(?:ing)?\b",
    r"\bfreelancer wanted\b",
)
WARM_PATTERNS = (
    r"\bplanning to\b",
    r"\blooking into\b",
    r"\bconsidering\b",
    r"\bany recommendations\b",
    r"\bcomparing (?:developers|designers|providers|quotes)\b",
    r"\bwant to launch\b",
    r"\bwould like to (?:build|create|redesign|automate)\b",
)
POTENTIAL_PATTERNS = (
    r"\boutdated\b",
    r"\bbroken\b",
    r"\bslow (?:website|site|store)\b",
    r"\bmanual process(?:es)?\b",
    r"\brepetitive tasks?\b",
    r"\blosing customers\b",
    r"\bsite is down\b",
    r"\bnot working\b",
    r"\bstruggling with\b",
)
NOISE_PATTERNS = (
    r"\bhow do i learn\b",
    r"\bfor my portfolio\b",
    r"\bfree tutorial\b",
    r"\blooking for feedback\b",
)

BUDGET_RE = re.compile(
    r"(?i)(?:R\s?\d[\d ,.]*|(?:USD|US\$|\$|GBP|£|EUR|€)\s?\d[\d ,.]*|"
    r"\d[\d ,.]*\s?(?:ZAR|rand|USD|dollars|GBP|EUR))"
)
SA_LOCATIONS = (
    ("Durban", "Durban"), ("KwaZulu-Natal", "KwaZulu-Natal"),
    ("KZN", "KwaZulu-Natal"), ("Johannesburg", "Johannesburg"),
    ("Cape Town", "Cape Town"), ("Pretoria", "Pretoria"),
    ("South Africa", "South Africa"), ("Port Elizabeth", "Gqeberha"),
    ("Gqeberha", "Gqeberha"), ("East London", "East London"),
)
REMOTE_TERMS = ("remote", "anywhere", "work from anywhere", "online", "worldwide")


def normalise_url(url: str) -> str:
    parts = urlsplit(url.strip())
    kept = [
        (key, value) for key, value in parse_qsl(parts.query, keep_blank_values=True)
        if not key.lower().startswith("utm_")
        and key.lower() not in {"fbclid", "gclid", "ref", "source"}
    ]
    path = parts.path.rstrip("/") or "/"
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), path, urlencode(kept), ""))


def candidate_fingerprint(candidate: RawCandidate) -> str:
    canonical = normalise_url(candidate.url)
    text = re.sub(r"\s+", " ", f"{candidate.title} {candidate.text}".lower()).strip()
    return hashlib.sha256((canonical + "|" + text[:700]).encode("utf-8")).hexdigest()


def _age_hours(published_at: datetime | None, now: datetime) -> float | None:
    if published_at is None:
        return None
    if published_at.tzinfo is None:
        published_at = published_at.replace(tzinfo=timezone.utc)
    return max(0.0, (now - published_at.astimezone(timezone.utc)).total_seconds() / 3600)


def _service_hits(text: str) -> dict[str, list[str]]:
    lower = text.lower()
    return {
        service: [term for term in terms if term in lower]
        for service, terms in SERVICE_TERMS.items()
    }


def _intent(text: str) -> tuple[str, list[str]]:
    lower = text.lower()
    hot = [pattern for pattern in HOT_PATTERNS if re.search(pattern, lower)]
    warm = [pattern for pattern in WARM_PATTERNS if re.search(pattern, lower)]
    potential = [pattern for pattern in POTENTIAL_PATTERNS if re.search(pattern, lower)]
    noise = any(re.search(pattern, lower) for pattern in NOISE_PATTERNS)

    if hot and not noise:
        return "HOT", ["Explicit hiring, provider-seeking or quote-request language detected."]
    if warm and not noise:
        return "WARM", ["Purchase planning or provider comparison language detected."]
    if potential:
        return "POTENTIAL", ["A specific business or technical problem is described."]
    return "LOW", ["No sufficiently clear buying-intent signal detected."]


def _location(text: str) -> str | None:
    for term, display in SA_LOCATIONS:
        if re.search(rf"\b{re.escape(term)}\b", text, flags=re.IGNORECASE):
            return display
    if any(term in text.lower() for term in REMOTE_TERMS):
        return "Remote"
    return None


def classify(candidate: RawCandidate, freshness_days: int, region: str) -> Lead | None:
    now = datetime.now(timezone.utc)
    content = f"{candidate.title}\n{candidate.text}".strip()
    if not content or not candidate.url.startswith(("http://", "https://")):
        return None

    hits = _service_hits(content)
    ranked_services = sorted(hits.items(), key=lambda item: len(item[1]), reverse=True)
    service, service_terms = ranked_services[0]
    if not service_terms:
        service = candidate.service_hint or ""
        if service not in SERVICE_TERMS:
            return None
        service_terms = []

    intent, reasons = _intent(content)
    if intent == "LOW":
        return None

    age = _age_hours(candidate.published_at, now)
    if age is not None and age > freshness_days * 24:
        return None

    required = [term for term in REQUIREMENT_TERMS[service] if term in content.lower()]
    relevance = 38 + min(24, len(service_terms) * 8) + min(20, len(required) * 5)
    relevance += {"HOT": 22, "WARM": 13, "POTENTIAL": 5}.get(intent, 0)
    if service == "ai" and any(term in content.lower() for term in ("trading bot", "chatbot", "ai agent")):
        relevance += 5
    relevance = max(0, min(100, relevance))

    freshness = 25 if age is None else max(0, min(100, round(100 * (0.5 ** (age / 72)))))
    confidence = 45 + min(25, len(service_terms) * 8) + (15 if intent == "HOT" else 8)
    if age is None:
        confidence -= 10
    confidence = max(0, min(98, confidence))

    location = _location(content)
    if region == "south-africa-remote" and location not in (None, "Remote"):
        relevance = min(100, relevance + 5)
        reasons.append(f"Public text mentions {location}.")
    elif location == "Remote":
        reasons.append("Public text explicitly mentions remote work.")

    budget_match = BUDGET_RE.search(content)
    excerpt = re.sub(r"\s+", " ", candidate.text or candidate.title).strip()
    if len(excerpt) > 420:
        excerpt = excerpt[:417].rsplit(" ", 1)[0] + "..."

    reasons.append(f"Matched service signals: {', '.join(service_terms[:4]) or service}.")
    if required:
        reasons.append(f"Specific requirement signals: {', '.join(required[:4])}.")

    lead_id = hashlib.sha1(normalise_url(candidate.url).encode("utf-8")).hexdigest()[:16]
    return Lead(
        id=lead_id,
        title=candidate.title.strip()[:180] or "Public service request",
        excerpt=excerpt,
        source_id=candidate.source_id,
        source_name=candidate.source_name,
        original_url=normalise_url(candidate.url),
        published_at=candidate.published_at,
        discovered_at=now,
        author=candidate.author,
        profile_url=candidate.profile_url,
        service=service,
        requirements=required,
        location=location,
        budget=budget_match.group(0).strip().rstrip(" .,") if budget_match else None,
        intent=intent,  # type: ignore[arg-type]
        relevance_score=relevance,
        freshness_score=freshness,
        confidence=confidence,
        reasons=reasons,
    )
