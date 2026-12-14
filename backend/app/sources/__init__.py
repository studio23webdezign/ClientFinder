from app.sources.bluesky import BlueskySource
from app.sources.github_issues import GitHubIssuesSource
from app.sources.hackernews import HackerNewsSource

SOURCES = [
    HackerNewsSource(),
    BlueskySource(),
    GitHubIssuesSource(),
]
