package io.github.kotchwane.arkitekturo

import android.annotation.SuppressLint
import android.content.Context
import android.graphics.BitmapFactory
import android.os.Handler
import android.os.Looper
import android.view.ViewGroup
import android.webkit.JavascriptInterface
import android.webkit.WebView
import androidx.compose.ui.graphics.luminance
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.Text
import androidx.compose.material3.TopAppBar
import androidx.compose.material3.TopAppBarDefaults
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.produceState
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.viewinterop.AndroidView
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext

/** The generic church made for the app (church/index.html, built into assets/church by `make data`): his parts of
 *  the church on a drawing and a 3D model of our own, not his. The page opens his articles through [onArticle], and
 *  shows the first sentence of one ([introOf], from its French title) under a name touched on the model; translated
 *  languages show their article titles ([titleOf]). */
@SuppressLint("SetJavaScriptEnabled")
fun churchWebView(context: Context, onArticle: (String) -> Unit, introOf: (String) -> String?, titleOf: (String) -> String?, onGone: () -> Unit): WebView = WebView(context).apply {
    settings.javaScriptEnabled = true
    // If the page's process dies (out of memory, graphics driver), only the page goes: without this, Android
    // closes the whole app with it. The caller makes a new one the next time the tab is shown.
    webViewClient = object : android.webkit.WebViewClient() {
        override fun onRenderProcessGone(view: WebView, detail: android.webkit.RenderProcessGoneDetail): Boolean {
            (view.parent as? ViewGroup)?.removeView(view)
            view.destroy()
            onGone()
            return true
        }
    }
    settings.allowFileAccess = false
    // the page's own background, until it is drawn: dark at night, so that it does not flash white
    val night = Appearance.isDark(context)
    setBackgroundColor(android.graphics.Color.parseColor(if (night) "#1A1613" else "#F6F0E3"))
    val main = Handler(Looper.getMainLooper())
    // whether a part is chosen (its panel open): then the back button closes the panel (see ChurchView)
    val chosen = androidx.compose.runtime.mutableStateOf(false)
    tag = chosen
    addJavascriptInterface(object {
        @JavascriptInterface fun article(title: String) { main.post { onArticle(title) } }
        @JavascriptInterface fun selected(on: Boolean) { main.post { chosen.value = on } }
        // called on the page's thread: a read of the dictionary, answered at once
        @JavascriptInterface fun intro(title: String): String = introOf(title) ?: ""
        // the article's title in the language chosen ("" in French): the page names the articles by their French titles
        @JavascriptInterface fun title(title: String): String = titleOf(title) ?: ""
        // the page's own words in the chosen language, "" when it has none
        @JavascriptInterface fun tr(fr: String): String = Lang.translation(fr) ?: ""
    }, "Arkitekturo")
    // diag: frame rate, quality level and graphics chip under the model, while we tune it for phones
    loadUrl(churchUrl(night))
}

/** The page's address: the theme and the language it opens with. */
private fun churchUrl(night: Boolean) =
    "file:///android_asset/church/index.html?app&theme=" + (if (night) "dark" else "light") + if (Lang.code != "fr") "&lang=${Lang.code}" else ""

/** The page under the home screen's bar ("En 3D"). The same WebView each time (kept by the caller), so the
 *  model is not rebuilt on coming back; [hidden] while another tab is shown, still attached (see IndexScreen). */
@Composable
fun ChurchView(webView: WebView, modifier: Modifier, hidden: Boolean = false) {
    // A part chosen: back closes its panel, the whole church on screen again, instead of leaving the app.
    @Suppress("UNCHECKED_CAST")
    val chosen = webView.tag as? androidx.compose.runtime.MutableState<Boolean>
    androidx.activity.compose.BackHandler(enabled = !hidden && chosen?.value == true) {
        chosen?.value = false
        webView.evaluateJavascript("select(null)", null)
    }
    // The theme chosen in À propos, changed while the page is there (at its first load, it is in its address).
    val dark = androidx.compose.material3.MaterialTheme.colorScheme.background.luminance() < .5f
    androidx.compose.runtime.LaunchedEffect(webView, dark) {
        webView.setBackgroundColor(android.graphics.Color.parseColor(if (dark) "#1A1613" else "#F6F0E3"))
        webView.evaluateJavascript("window.setTheme && setTheme('${if (dark) "dark" else "light"}')", null)
    }
    // A language change reloads the page, whose own words are written once at its start.
    val language = Lang.code
    androidx.compose.runtime.LaunchedEffect(webView, language) {
        val url = webView.url ?: return@LaunchedEffect   // still loading: it has the language in its address
        val pageLanguage = android.net.Uri.parse(url).getQueryParameter("lang") ?: "fr"
        if (pageLanguage != language) webView.loadUrl(churchUrl(Appearance.isDark(webView.context)))
    }
    // Its drawing and timers stop while another tab is shown.
    androidx.compose.runtime.DisposableEffect(webView) {
        webView.onResume()
        onDispose { webView.onPause() }
    }
    // A new page after a crash: a new view.
    androidx.compose.runtime.key(webView) {
        AndroidView(
            factory = {
                (webView.parent as? ViewGroup)?.removeView(webView)
                // The page's own height, not its content's: its bottom panel is fixed to the screen's bottom.
                webView.layoutParams = ViewGroup.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT)
                webView
            },
            // hidden: at its full size under the home screen's list (shrunk, the WebView would lay its page out for
            // that size and stay zoomed in), attached and drawn but out of sight and of TalkBack's way
            modifier = modifier.navigationBarsPadding(),
            update = { it.importantForAccessibility = if (hidden) android.view.View.IMPORTANT_FOR_ACCESSIBILITY_NO_HIDE_DESCENDANTS else android.view.View.IMPORTANT_FOR_ACCESSIBILITY_AUTO },
        )
    }
}
