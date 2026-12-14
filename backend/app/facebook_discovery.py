from __future__ import annotations

import asyncio
import html
import re
from dataclasses import dataclass, field
from typing import Awaitable, Callable, Iterable
from urllib.parse import parse_qs, quote_plus, urlparse

from playwright.async_api import Browser, Page, async_playwright


EMAIL_RE = re.compile(r"(?i)\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b")
FREE_EMAIL_DOMAINS = {
    "gmail.com", "googlemail.com", "yahoo.com", "yahoo.co.za", "ymail.com", "rocketmail.com",
    "outlook.com", "hotmail.com", "live.com", "msn.com",
    "icloud.com", "me.com", "aol.com", "mail.com", "proton.me",
    "protonmail.com", "gmx.com", "yandex.com", "zoho.com",
}
SOCIAL_HOSTS = {
    "facebook.com", "www.facebook.com", "m.facebook.com", "l.facebook.com",
    "instagram.com", "www.instagram.com", "google.com", "www.google.com",
    "youtube.com", "www.youtube.com", "wa.me", "whatsapp.com",
}
NON_PAGE_PATHS = (
    "/groups/", "/events/", "/marketplace/", "/watch/", "/reel/",
    "/reels/", "/stories/", "/share/", "/dialog/", "/login",
)


@dataclass(frozen=True)
class DiscoveryConfig:
    pages_per_minute: int = 3
    google_pages: int = 3
    results_per_google_page: int = 10
    max_facebook_pages: int = 30
    navigation_timeout_ms: int = 25000

    def __post_init__(self) -> None:
        if not 1 <= self.pages_per_minute <= 6:
            raise ValueError("pages_per_minute must be between 1 and 6")
        if not 1 <= self.google_pages <= 10:
            raise ValueError("google_pages must be between 1 and 10")
        if not 1 <= self.max_facebook_pages <= 100:
            raise ValueError("max_facebook_pages must be between 1 and 100")


@dataclass
class BusinessContact:
    business_name: str
    facebook_url: str
    website: str = ""
    emails: list[str] = field(default_factory=list)


class NavigationLimiter:
    """Enforce one shared minimum interval between every browser navigation."""

    def __init__(self, pages_per_minute: int) -> None:
        self.interval = 60.0 / pages_per_minute
        self._last_navigation = 0.0
        self._lock = asyncio.Lock()

    async def wait(self) -> None:
        async with self._lock:
            loop = asyncio.get_running_loop()
            now = loop.time()
            delay = self.interval - (now - self._last_navigation)
            if delay > 0:
                await asyncio.sleep(delay)
            self._last_navigation = loop.time()


def is_free_email(email: str) -> bool:
    domain = email.rsplit("@", 1)[-1].lower().strip(".")
    return domain in FREE_EMAIL_DOMAINS or domain.startswith(("gmail.", "googlemail.", "yahoo.", "outlook.", "hotmail.", "live.", "msn."))


def extract_business_emails(text: str) -> list[str]:
    found: list[str] = []
    seen: set[str] = set()
    for match in EMAIL_RE.findall(html.unescape(text or "")):
        email = match.strip(".,;:()[]{}<>").lower()
        if email in seen or is_free_email(email):
            continue
        seen.add(email)
        found.append(email)
    return found


def _unwrap_facebook_redirect(url: str) -> str:
    parsed = urlparse(url)
    if parsed.hostname and parsed.hostname.endswith("facebook.com") and parsed.path.startswith("/l.php"):
        target = parse_qs(parsed.query).get("u", [""])[0]
        return html.unescape(target)
    return html.unescape(url)


def is_business_website(url: str) -> bool:
    candidate = _unwrap_facebook_redirect(url.strip())
    parsed = urlparse(candidate)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        return False
    host = parsed.hostname.lower().removeprefix("www.")
    blocked = ("facebook.com", "instagram.com", "google.com", "youtube.com", "whatsapp.com")
    return not any(host == domain or host.endswith("." + domain) for domain in blocked)


def extract_website_links(hrefs: Iterable[str]) -> list[str]:
    websites: list[str] = []
    seen: set[str] = set()
    for href in hrefs:
        candidate = _unwrap_facebook_redirect(href)
        if is_business_website(candidate) and candidate not in seen:
            seen.add(candidate)
            websites.append(candidate)
    return websites


def is_facebook_page_url(url: str) -> bool:
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    if host not in {"facebook.com", "www.facebook.com", "m.facebook.com"}:
        return False
    path = parsed.path.lower()
    if not path or any(path.startswith(prefix) for prefix in NON_PAGE_PATHS):
        return False
    return path.startswith("/profile.php") or len(path.strip("/").split("/")) == 1


def google_search_url(search_term: str, start: int = 0, results: int = 10) -> str:
    query = f'site:facebook.com "{search_term}" South Africa'
    return f"https://www.google.com/search?q={quote_plus(query)}&num={results}&start={start}"


def _is_block_page(text: str) -> bool:
    lowered = (text or "").lower()
    markers = (
        "unusual traffic from your computer network",
        "our systems have detected unusual traffic",
        "recaptcha",
        "confirm you're not a robot",
        "checkpoint",
        "you must log in to continue",
    )
    return any(marker in lowered for marker in markers)


def _business_name(title: str, page_text: str) -> str:
    cleaned = re.sub(r"\s*[|–-]\s*Facebook.*$", "", title or "", flags=re.I).strip()
    if cleaned and cleaned.lower() not in {"facebook", "log in or sign up"}:
        return cleaned[:180]
    first_line = next((line.strip() for line in page_text.splitlines() if line.strip()), "")
    return first_line[:180]


async def _google_page_links(page: Page, search_term: str, start: int, config: DiscoveryConfig) -> list[str]:
    await page.goto(
        google_search_url(search_term, start, config.results_per_google_page),
        wait_until="domcontentloaded",
        timeout=config.navigation_timeout_ms,
    )
    body = await page.locator("body").inner_text()
    if _is_block_page(body):
        raise RuntimeError("Google access challenge detected; discovery stopped without attempting to bypass it.")
    hrefs = await page.locator("a").evaluate_all("(nodes) => nodes.map((node) => node.href)")
    links: list[str] = []
    seen: set[str] = set()
    for href in hrefs:
        candidate = html.unescape(href)
        parsed = urlparse(candidate)
        if parsed.hostname and parsed.hostname.endswith("google.com") and parsed.path == "/url":
            candidate = parse_qs(parsed.query).get("q", [""])[0]
        if is_facebook_page_url(candidate) and candidate not in seen:
            seen.add(candidate)
            links.append(candidate)
    return links


async def _inspect_facebook_page(page: Page, url: str, config: DiscoveryConfig) -> BusinessContact | None:
    await page.goto(url, wait_until="domcontentloaded", timeout=config.navigation_timeout_ms)
    body = await page.locator("body").inner_text()
    if _is_block_page(body):
        raise RuntimeError("Facebook access challenge detected; discovery stopped without attempting to bypass it.")
    lowered = body.lower()
    if "log in to facebook" in lowered or "you must log in" in lowered:
        return None

    title = await page.title()
    hrefs = await page.locator("a").evaluate_all("(nodes) => nodes.map((node) => node.href)")
    websites = extract_website_links(hrefs)
    emails = extract_business_emails(body + " " + " ".join(href for href in hrefs if href.lower().startswith("mailto:")))
    name = _business_name(title, body)
    if not name or (not websites and not emails):
        return None
    return BusinessContact(
        business_name=name,
        facebook_url=url,
        website=websites[0] if websites else "",
        emails=emails,
    )


async def discover_facebook_businesses(
    search_term: str,
    config: DiscoveryConfig | None = None,
    on_progress: Callable[[str, int, int], Awaitable[None]] | None = None,
) -> list[BusinessContact]:
    """Search Google and inspect public Facebook Page URLs sequentially.

    No search or social-network API is used. The browser does not sign in,
    solve challenges, use proxies, or crawl business websites. If a platform
    presents an access challenge, the run stops rather than trying to bypass it.
    """
    term = search_term.strip()
    if not term:
        raise ValueError("search_term cannot be empty")
    settings = config or DiscoveryConfig()
    limiter = NavigationLimiter(settings.pages_per_minute)
    contacts: list[BusinessContact] = []
    seen_pages: set[str] = set()
    seen_businesses: set[str] = set()

    async with async_playwright() as playwright:
        browser: Browser = await playwright.chromium.launch(headless=True, args=["--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu"])
        try:
            page = await browser.new_page()
            for page_index in range(settings.google_pages):
                await limiter.wait()
                page_links = await _google_page_links(
                    page, term, page_index * settings.results_per_google_page, settings
                )
                if on_progress:
                    await on_progress("google", page_index + 1, settings.google_pages)
                for facebook_url in page_links:
                    if facebook_url in seen_pages:
                        continue
                    seen_pages.add(facebook_url)
                    if len(seen_pages) > settings.max_facebook_pages:
                        break
                    await limiter.wait()
                    try:
                        contact = await _inspect_facebook_page(page, facebook_url, settings)
                    except Exception as exc:
                        if "Timeout" in type(exc).__name__:
                            continue
                        raise
                    if on_progress:
                        await on_progress("facebook", len(seen_pages), settings.max_facebook_pages)
                    if contact is None:
                        continue
                    key = contact.facebook_url.rstrip("/").lower()
                    if key not in seen_businesses:
                        seen_businesses.add(key)
                        contacts.append(contact)
                if len(seen_pages) >= settings.max_facebook_pages:
                    break
        finally:
            await browser.close()
    return contacts


def render_txt(contacts: Iterable[BusinessContact]) -> str:
    blocks: list[str] = []
    for item in contacts:
        blocks.append(
            "\n".join(
                (
                    f"BUSINESS NAME: {item.business_name}",
                    f"FACEBOOK: {item.facebook_url}",
                    f"WEBSITE: {item.website or 'Not listed'}",
                    f"EMAILS: {', '.join(item.emails) or 'Not listed'}",
                )
            )
        )
    return "\n\n--------------------------------\n\n".join(blocks) + ("\n" if blocks else "")
