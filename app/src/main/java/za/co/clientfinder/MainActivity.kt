package za.co.clientfinder

import android.app.Activity
import android.content.Intent
import android.net.Uri
import android.os.Bundle
import android.view.View
import android.webkit.WebChromeClient
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.Button
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.TextView
import android.graphics.Color
import org.json.JSONArray
import org.json.JSONObject
import java.net.URLEncoder

class MainActivity : Activity() {
    private lateinit var browser: WebView
    private lateinit var query: EditText
    private lateinit var status: TextView
    private lateinit var continueButton: Button
    private lateinit var exportButton: Button
    private val pageQueue = ArrayDeque<String>()
    private val results = mutableListOf<String>()
    private val visited = mutableSetOf<String>()
    private var phase = "idle"
    private var currentUrl = ""
    private var navigationCount = 0
    private var lastNavigationAt = 0L
    private val minNavigationGapMs = 1800L
    private val freeDomains = setOf("gmail.com","googlemail.com","yahoo.com","yahoo.co.za","ymail.com","rocketmail.com","outlook.com","hotmail.com","live.com","msn.com","icloud.com","me.com","aol.com","mail.com","proton.me","protonmail.com","gmx.com","yandex.com","zoho.com")

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        buildScreen()
        browser.settings.javaScriptEnabled = true
        browser.settings.domStorageEnabled = true
        browser.settings.javaScriptCanOpenWindowsAutomatically = false
        browser.webChromeClient = WebChromeClient()
        browser.webViewClient = object : WebViewClient() {
            override fun onPageFinished(view: WebView, url: String) {
                currentUrl = url
                status.text = "Loaded page. Checking whether it needs your attention…"
                inspectCurrentPage()
            }
        }
        browser.loadUrl("https://www.google.com/")
    }

    private fun buildScreen() {
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(14, 12, 14, 8)
            setBackgroundColor(Color.rgb(247, 248, 250))
        }
        val heading = TextView(this).apply {
            text = "CLIENTFINDER · ANDROID BROWSER"
            textSize = 18f
            setTextColor(Color.rgb(20, 27, 38))
        }
        query = EditText(this).apply {
            hint = "Business type e.g. Beauty Salon"
            setSingleLine(true)
            setText("Beauty Salon")
        }
        val search = Button(this).apply {
            text = "Start discovery"
            setOnClickListener { beginSearch() }
        }
        continueButton = Button(this).apply {
            text = "I completed the check — continue"
            isEnabled = false
            visibility = View.GONE
            setOnClickListener { resumeAfterChallenge() }
        }
        status = TextView(this).apply {
            text = "Ready. Searches run in this visible browser."
            textSize = 14f
            setTextColor(Color.DKGRAY)
            setPadding(2, 8, 2, 8)
        }
        browser = WebView(this)
        exportButton = Button(this).apply {
            text = "Export TXT"
            isEnabled = false
            setOnClickListener { exportResults() }
        }
        root.addView(heading)
        root.addView(query)
        root.addView(search)
        root.addView(continueButton)
        root.addView(status)
        root.addView(browser, LinearLayout.LayoutParams(-1, 0, 1f))
        root.addView(exportButton)
        setContentView(root)
    }

    private fun beginSearch() {
        val term = query.text.toString().trim()
        if (term.length < 2) {
            status.text = "Enter at least two characters."
            return
        }
        pageQueue.clear()
        results.clear()
        visited.clear()
        exportButton.isEnabled = false
        phase = "google"
        navigationCount = 0
        status.text = "Opening Google search. Complete any check in the browser if requested."
        val q = URLEncoder.encode("site:facebook.com \"$term\" South Africa", "UTF-8")
        navigate("https://www.google.com/search?q=$q&num=20")
    }

    private fun navigate(url: String) {
        val wait = (minNavigationGapMs - (System.currentTimeMillis() - lastNavigationAt)).coerceAtLeast(0)
        browser.postDelayed({
            lastNavigationAt = System.currentTimeMillis()
            navigationCount++
            status.text = "Loading page $navigationCount"
            browser.loadUrl(url)
        }, wait)
    }

    private fun inspectCurrentPage() {
        val script = "(function(){return JSON.stringify({title:document.title||'',text:document.body?document.body.innerText:'',links:Array.from(document.querySelectorAll('a[href]')).map(a=>a.href)});})()"
        browser.evaluateJavascript(script) { raw ->
            try {
                val jsonText = org.json.JSONTokener(raw ?: "\"{}\"").nextValue() as? String ?: "{}"
                val data = JSONObject(jsonText)
                val title = data.optString("title")
                val body = data.optString("text")
                val lower = (title + " " + body).lowercase()
                val challenge = listOf("unusual traffic", "recaptcha", "not a robot", "before you continue", "security check", "checkpoint").any { lower.contains(it) }
                if (challenge) {
                    continueButton.visibility = View.VISIBLE
                    continueButton.isEnabled = true
                    status.text = "Google/Facebook needs a check. Complete it in the browser above, then tap Continue. Discovery is paused."
                    return@evaluateJavascript
                }
                if (phase == "google") processGoogleLinks(data.optJSONArray("links") ?: JSONArray())
                else if (phase == "facebook") processFacebookPage(title, body, data.optJSONArray("links") ?: JSONArray())
            } catch (e: Exception) {
                status.text = "Could not read this page. Try again or start a new search."
            }
        }
    }

    private fun resumeAfterChallenge() {
        continueButton.isEnabled = false
        continueButton.visibility = View.GONE
        status.text = "Checking the page after your action…"
        inspectCurrentPage()
    }

    private fun processGoogleLinks(links: JSONArray) {
        if (pageQueue.isNotEmpty() || phase != "google") return
        for (i in 0 until links.length()) {
            var link = links.optString(i)
            if (link.startsWith("https://www.google.com/url")) {
                val parsed = Uri.parse(link)
                link = parsed.getQueryParameter("q") ?: parsed.getQueryParameter("url") ?: link
            }
            val uri = Uri.parse(link)
            val host = uri.host?.lowercase() ?: continue
            val path = uri.path ?: ""
            if (host !in setOf("facebook.com", "www.facebook.com", "m.facebook.com")) continue
            if (path.isBlank() || path.startsWith("/groups/") || path.startsWith("/events/") || path.startsWith("/watch/") || path.startsWith("/marketplace/")) continue
            if (path.trim('/').contains('/')) continue
            if (visited.add(link)) pageQueue.add(link)
        }
        if (pageQueue.isEmpty()) {
            status.text = "No Facebook Page links found on this Google page."
            phase = "done"
            return
        }
        phase = "facebook"
        openNextFacebookPage()
    }

    private fun processFacebookPage(title: String, body: String, links: JSONArray) {
        val name = title.replace(Regex("\\s*[|–-]\\s*Facebook.*$", RegexOption.IGNORE_CASE), "").trim().ifBlank { "Facebook business page" }
        val emails = Regex("(?i)\\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\\.[A-Z]{2,}\\b").findAll(body).map { it.value.lowercase() }.distinct().filterNot { email ->
            val domain = email.substringAfter("@")
            freeDomains.contains(domain) || listOf("gmail.", "googlemail.", "yahoo.", "outlook.", "hotmail.", "live.", "msn.").any { domain.startsWith(it) }
        }.toList()
        val websites = mutableListOf<String>()
        for (i in 0 until links.length()) {
            val u = links.optString(i)
            val uri = Uri.parse(u)
            val host = uri.host?.lowercase()?.removePrefix("www.") ?: continue
            if ((uri.scheme == "http" || uri.scheme == "https") && !listOf("facebook.com","instagram.com","google.com","youtube.com","whatsapp.com").any { host == it || host.endsWith(".$it") }) {
                if (!websites.contains(u)) websites.add(u)
            }
        }
        if (websites.isNotEmpty() || emails.isNotEmpty()) {
            val fb = currentUrl.substringBefore("?")
            val websiteText = websites.firstOrNull() ?: "Not listed"
            val emailText = emails.joinToString(", ").ifBlank { "Not listed" }
            results.add("BUSINESS NAME: $name\nFACEBOOK: $fb\nWEBSITE: $websiteText\nEMAILS: $emailText")
            status.text = "Found \${results.size} businesses · \${pageQueue.size} pages remaining"
        }
        openNextFacebookPage()
    }

    private fun openNextFacebookPage() {
        val next = pageQueue.removeFirstOrNull()
        if (next == null) {
            phase = "done"
            status.text = "Finished · \${results.size} businesses found. $navigationCount navigations."
            exportButton.isEnabled = results.isNotEmpty()
            return
        }
        navigate(next)
    }

    private fun exportResults() {
        if (results.isEmpty()) return
        val intent = Intent(Intent.ACTION_CREATE_DOCUMENT).apply {
            addCategory(Intent.CATEGORY_OPENABLE)
            type = "text/plain"
            putExtra(Intent.EXTRA_TITLE, "clientfinder-results.txt")
        }
        startActivityForResult(intent, 41)
    }

    @Deprecated("Deprecated in Android API")
    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) {
        super.onActivityResult(requestCode, resultCode, data)
        if (requestCode == 41 && resultCode == Activity.RESULT_OK) {
            val uri: Uri = data?.data ?: return
            contentResolver.openOutputStream(uri)?.bufferedWriter()?.use {
                it.write(results.joinToString("\n\n--------------------\n\n"))
            }
            status.text = "TXT export saved."
        }
    }

    @Deprecated("Deprecated in Android API")
    override fun onBackPressed() {
        if (browser.canGoBack()) browser.goBack() else super.onBackPressed()
    }

    override fun onDestroy() {
        browser.destroy()
        super.onDestroy()
    }
}
