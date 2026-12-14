from __future__ import annotations

from app.models import ServiceName

# These are deliberately short, high-intent queries. Broad synonym expansion
# is applied in classification; the first release keeps API requests bounded.
SOURCE_QUERIES: dict[ServiceName, tuple[str, ...]] = {
    "graphic": (
        "need graphic designer",
        "looking for logo designer",
    ),
    "web": (
        "need web developer",
        "looking for website built",
    ),
    "ai": (
        "need AI developer",
        "looking for AI agent",
    ),
}


def queries_for(service: ServiceName) -> tuple[str, ...]:
    return SOURCE_QUERIES[service]


def github_issue_query(service: ServiceName, since_date: str) -> str:
    phrases = {
        "graphic": '(designer OR logo OR branding)',
        "web": '(developer OR website OR wordpress)',
        "ai": '(AI OR chatbot OR automation OR agent)',
    }
    # Four OR operators maximum, within GitHub's documented search limit.
    return (
        f'("looking for" OR "need a" OR seeking) {phrases[service]} '
        f'is:issue is:open created:>={since_date}'
    )
