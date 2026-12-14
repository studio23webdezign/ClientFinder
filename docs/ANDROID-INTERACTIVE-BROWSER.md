# ClientFinder Android interactive browser

This native Android companion runs the discovery browser visibly on the phone. Google and Facebook pages open inside the app's WebView, so a user can interact with an access check in the same browser session.

## Challenge handling

1. Start a search.
2. If Google or Facebook displays a challenge, discovery pauses and leaves that page visible.
3. Complete the check yourself in the visible page.
4. Tap I completed the check — continue.
5. The app reads the now-accessible page and resumes the queued discovery.

The app does not solve CAPTCHAs, hide automation, use proxies, or circumvent login/access restrictions. If a site continues to block access, stop the run.

## Discovery behavior

- Search is initiated only when the user taps Start discovery.
- Google searches are scoped to Facebook pages and South Africa.
- Facebook pages are opened sequentially in the same visible WebView.
- A 1.8-second minimum gap is currently used between navigations; this is a conservative starting value, not a throughput guarantee.
- Website URLs and business-domain email addresses are read from the visible Facebook page only.
- Business websites are not opened.
- Results remain in app memory and can be exported as TXT.
- No database, account, paid API, or external search API is used.

## Build

GitHub Actions builds a debug APK on pushes to this branch. Open the repository's Actions tab, select Android APK, open the successful run, and download the clientfinder-android-debug artifact. Extract the APK on Android and install it. Android may ask you to allow installation from the browser or file manager used to open it.

This is an initial Android implementation. Test on-device before relying on extraction: Google/Facebook markup changes, WebView behavior, and platform restrictions can affect which details are visible and extractable.
