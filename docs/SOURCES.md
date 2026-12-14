# Discovery Sources

ClientFinder currently uses browser navigation rather than third-party search or social-network APIs.

## Google

- Search is initiated only when the user presses Start discovery.
- Queries target indexed Facebook pages for the supplied business term and South Africa.
- Search result pages are processed in bounded batches.
- A shared rate limiter applies to all Google and Facebook page navigations.
- If an access challenge appears, the run stops without trying to bypass it.

## Facebook

- Only publicly viewable business pages are inspected.
- No Facebook login is performed.
- Login-only pages are skipped.
- Visible page text, external website links and mailto links are inspected.
- The engine does not open the extracted business website.
- If an access challenge appears, the run stops.

## Email filtering

Keep custom-domain addresses such as info@business.co.za.

Exclude common consumer mailbox providers such as Gmail, Googlemail, Yahoo, Outlook, Hotmail, Live, MSN, iCloud, AOL, Proton, GMX and configured additional providers.

A custom domain is not a guarantee that a mailbox exists. ClientFinder does not send verification messages.

## Output

Only business name, Facebook Page URL, Facebook-listed website and qualifying emails are returned. Results are deduplicated in memory and exported as a plain-text TXT file.
