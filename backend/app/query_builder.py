from __future__ import annotations

from app.models import ServiceName

# South African discovery phrases run first; broader phrases retain remote leads.
SOURCE_QUERIES: dict[ServiceName, tuple[str, ...]] = {
    "graphic": ("logo designer South Africa", "looking for graphic designer", "branding designer Durban"),
    "web": ("website developer South Africa", "need web developer", "WordPress developer Durban"),
    "ai": ("AI automation South Africa", "looking for AI developer", "AI chatbot developer Johannesburg"),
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
