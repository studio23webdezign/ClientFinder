from datetime import datetime, timedelta, timezone

from app.models import RawCandidate
from app.scoring import classify, normalise_url
from app.query_builder import github_issue_query


def candidate(title: str, text: str, published_at=None, url="https://example.com/post") -> RawCandidate:
    return RawCandidate(
        source_id="test",
        source_name="Test source",
        service_hint="web",
        title=title,
        text=text,
        url=url,
        published_at=published_at or datetime.now(timezone.utc) - timedelta(hours=2),
        author=None,
    )


def test_direct_wordpress_request_is_hot_and_extracts_budget():
    lead = classify(
        candidate(
            "Need a WordPress developer",
            "We need a WordPress developer to repair our WooCommerce store. Budget R5000. We are in Durban.",
        ),
        freshness_days=7,
        region="south-africa-remote",
    )

    assert lead is not None
    assert lead.intent == "HOT"
    assert lead.service == "web"
    assert lead.budget == "R5000"
    assert lead.location == "Durban"
    assert "wordpress" in lead.requirements
    assert "woocommerce" in lead.requirements


def test_specific_website_problem_is_potential():
    lead = classify(
        candidate(
            "Our business website is outdated",
            "Our WordPress website is outdated and we are losing customers.",
        ),
        freshness_days=7,
        region="global",
    )

    assert lead is not None
    assert lead.intent == "POTENTIAL"


def test_general_learning_question_is_not_a_lead():
    lead = classify(
        candidate(
            "How do I learn WordPress development?",
            "Looking for free tutorials and beginner learning resources.",
        ),
        freshness_days=7,
        region="global",
    )

    assert lead is None


def test_expired_request_is_ignored():
    old_date = datetime.now(timezone.utc) - timedelta(days=20)
    lead = classify(
        candidate("Looking for a web developer", "Looking for a web developer for a website.", old_date),
        freshness_days=7,
        region="global",
    )

    assert lead is None


def test_tracking_parameters_are_removed_from_urls():
    url = "https://EXAMPLE.com/post/?utm_source=social&fbclid=tracking#comments"
    assert normalise_url(url) == "https://example.com/post"


def test_github_queries_stay_within_documented_operator_limit():
    query = github_issue_query("ai", "2026-12-01")
    assert query.count(" OR ") <= 5
    assert len(query) < 256
    assert "is:open" in query
