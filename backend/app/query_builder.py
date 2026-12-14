from __future__ import annotations

from app.models import ServiceName

# South African discovery phrases run first; broader phrases retain remote leads.
SOURCE_QUERIES: dict[ServiceName, tuple[str, ...]] = {
    "graphic": (
        '"looking for a graphic designer" South Africa',
        '"need a logo" OR "logo designer" Durban',
        '"looking for branding" South Africa',
    ),
    "web": (
        '"looking for a web designer" South Africa',
        '"need a website" OR "website developer" Durban',
        '"WordPress developer" "South Africa"',
    ),
    "ai": (
        '"looking for an AI developer" South Africa',
        '"need an AI chatbot" OR "trading bot developer"',
        '"AI automation" "South Africa"',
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
