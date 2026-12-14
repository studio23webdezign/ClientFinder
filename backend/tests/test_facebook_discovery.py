from app.facebook_discovery import (
    BusinessContact,
    DiscoveryConfig,
    extract_business_emails,
    extract_website_links,
    google_search_url,
    is_facebook_page_url,
    is_free_email,
    render_txt,
)


def test_rejects_free_email_providers():
    assert is_free_email("person@gmail.com")
    assert is_free_email("person@yahoo.co.za")
    assert is_free_email("person@outlook.com")
    assert not is_free_email("info@salon.co.za")


def test_extracts_only_custom_domain_emails():
    emails = extract_business_emails(
        "Contact info@salon.co.za or salon@gmail.com, yahoo@yahoo.com"
    )
    assert emails == ["info@salon.co.za"]


def test_extracts_external_website_and_ignores_social_links():
    links = extract_website_links([
        "https://www.facebook.com/beauty",
        "https://l.facebook.com/l.php?u=https%3A%2F%2Fbeauty.co.za",
        "https://instagram.com/beauty",
    ])
    assert links == ["https://beauty.co.za"]


def test_google_query_prioritises_south_africa_and_facebook():
    url = google_search_url("Beauty Salon", start=20)
    assert "site%3Afacebook.com" in url
    assert "South+Africa" in url
    assert "start=20" in url


def test_only_single_level_facebook_pages_are_candidates():
    assert is_facebook_page_url("https://www.facebook.com/beautysalon")
    assert is_facebook_page_url("https://www.facebook.com/profile.php?id=123")
    assert not is_facebook_page_url("https://www.facebook.com/groups/beauty")
    assert not is_facebook_page_url("https://www.facebook.com/events/123")


def test_txt_export_uses_four_requested_fields():
    text = render_txt([
        BusinessContact("Beauty Studio", "https://facebook.com/beauty",
                        "https://beauty.co.za", ["info@beauty.co.za", "bookings@beauty.co.za"])
    ])
    assert "BUSINESS NAME: Beauty Studio" in text
    assert "FACEBOOK: https://facebook.com/beauty" in text
    assert "WEBSITE: https://beauty.co.za" in text
    assert "EMAILS: info@beauty.co.za, bookings@beauty.co.za" in text


def test_rate_limit_configuration_is_bounded():
    assert DiscoveryConfig(pages_per_minute=3).pages_per_minute == 3
    try:
        DiscoveryConfig(pages_per_minute=20)
    except ValueError:
        pass
    else:
        raise AssertionError("Expected pages_per_minute validation")
