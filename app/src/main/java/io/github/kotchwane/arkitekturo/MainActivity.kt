package io.github.kotchwane.arkitekturo

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.BackHandler
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.produceState
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberUpdatedState
import androidx.compose.runtime.saveable.rememberSaveableStateHolder
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext

sealed interface Screen {
    data object Index : Screen
    data class Read(val article: Int, val focus: Focus? = null) : Screen
    data class Gallery(val article: Int) : Screen
    data class Figure(val article: Int, val figure: Int) : Screen
    data class Place(val place: Int, val building: Int? = null) : Screen
    data class PlaceFigure(val place: Int, val building: Int?, val figure: Int) : Screen
    data class Part(val part: Int) : Screen
    data class Labels(val figure: Int) : Screen
    data object PartsMap : Screen
    data object About : Screen
}

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        Appearance.load(this)
        setContent { ArkitekturoTheme { App() } }
    }
}

@Composable
private fun App() {
    val context = LocalContext.current
    val dictionary by produceState<Dictionary?>(null) { value = withContext(Dispatchers.IO) { Dictionary.open(context.applicationContext) } }
    val d = dictionary
    if (d == null) {
        Box(Modifier.fillMaxSize().background(MaterialTheme.colorScheme.background), contentAlignment = Alignment.Center) { CircularProgressIndicator() }
        return
    }
    val entries by produceState(emptyList<Entry>(), d) { value = withContext(Dispatchers.IO) { d.entries() } }
    val places by produceState(emptyList<PlaceEntry>(), d) { value = withContext(Dispatchers.IO) { d.places() } }
    val parts by produceState(emptyList<PartEntry>(), d) { value = withContext(Dispatchers.IO) { d.parts() } }
    val labelled by produceState(emptyList<LabelledFigure>(), d) { value = withContext(Dispatchers.IO) { d.labelledFigures() } }
    val partsMap by produceState<PartsMap?>(null, d, parts) { value = if (parts.isEmpty()) null else withContext(Dispatchers.IO) { d.partsMap(parts) } }
    val partOf by produceState(emptyMap<Int, Pair<Int, Int>>(), d) { value = withContext(Dispatchers.IO) { d.articleParts() } }
    val partCache = remember { HashMap<Int, List<PartArticle>>() }
    val stack = remember { mutableStateListOf<Screen>(Screen.Index) }
    val articles = remember { HashMap<Int, Pair<Article, List<TextMention>>>() }
    val placeCache = remember { HashMap<Int, Place>() }
    val top = stack.last()
    // Each screen of the stack keeps its own state (scroll position…) until it is left by going back.
    val saved = rememberSaveableStateHolder()
    fun keyOf(i: Int) = "$i:${stack[i]}"
    fun pop() { saved.removeState(keyOf(stack.lastIndex)); stack.removeAt(stack.lastIndex) }
    val back: () -> Unit = { pop() }
    BackHandler(enabled = stack.size > 1, onBack = back)
    val open: (Int) -> Unit = { stack.add(Screen.Read(it)) }
    val openPlace: (Int) -> Unit = { stack.add(Screen.Place(it)) }

    val byTitle = rememberUpdatedState(remember(entries) { entries.associate { it.title to it.id } })
    // The generic church's page, made once and kept, so the 3D model is not rebuilt on coming back to it.
    var church by remember { mutableStateOf<android.webkit.WebView?>(null) }
    val churchView: () -> android.webkit.WebView = {
        church ?: churchWebView(context, onArticle = { t -> byTitle.value[t]?.let { open(it) } }, onGone = { church = null }).also { church = it }
    }
    // Made in the background once the home screen is up, so that the 3D tab opens at once: starting a web view,
    // reading three.js and building the model take several seconds on a phone. It is given the screen's size so
    // the page builds for a real viewport; its own tab resizes it when shown.
    LaunchedEffect(Unit) {
        kotlinx.coroutines.delay(1500)
        if (church == null) churchView().apply {
            val m = context.resources.displayMetrics
            val exactly = android.view.View.MeasureSpec.EXACTLY
            measure(android.view.View.MeasureSpec.makeMeasureSpec(m.widthPixels, exactly), android.view.View.MeasureSpec.makeMeasureSpec(m.heightPixels, exactly))
            layout(0, 0, m.widthPixels, m.heightPixels)
        }
    }
    val goHome: () -> Unit = { while (stack.size > 1) pop() }
    // From a drawing to the place in the text it comes from: back to the article if it is just below
    // (through its gallery), now opened at the drawing; otherwise the article opens on top.
    val inTextAt: (article: Int, focus: Focus) -> Unit = { a, focus ->
        val below = stack.getOrNull(stack.lastIndex - 1).let { if (it is Screen.Gallery && it.article == a) stack.getOrNull(stack.lastIndex - 2) else it }
        if (below is Screen.Read && below.article == a) {
            while ((stack.last() as? Screen.Read)?.article != a) pop()
            pop()
        }
        stack.add(Screen.Read(a, focus))
    }
    val inText: (article: Int, figure: Int) -> Unit = { a, f -> inTextAt(a, Focus(2, f, 0, 0)) }
    CompositionLocalProvider(LocalGoHome provides goHome) {
    saved.SaveableStateProvider(keyOf(stack.lastIndex)) {
    when (top) {
        Screen.Index -> IndexScreen(d, entries, places, partsMap, parts, labelled, open, onPartsMap = { stack.add(Screen.PartsMap) },
            onPart = { p -> stack.add(Screen.Part(p.id)) }, churchView = churchView, churchReady = church != null,
            onLabelled = { stack.add(Screen.Labels(it.figure.id)) }, onPlace = { p, b -> stack.add(Screen.Place(p, b)) },
            onAbout = { stack.add(Screen.About) })
        Screen.About -> AboutScreen(onBack = back)
        is Screen.Read -> WithArticle(d, articles, top.article) { a, mentions ->
            ArticleScreen(a, mentions, top.focus, onBack = back, onOpen = open,
                onFigure = { stack.add(Screen.Figure(a.id, it)) }, onGallery = { stack.add(Screen.Gallery(a.id)) }, onPlace = openPlace)
        }
        is Screen.Gallery -> WithArticle(d, articles, top.article) { a, _ ->
            GalleryScreen(a, onBack = back, onFigure = { stack.add(Screen.Figure(a.id, it)) })
        }
        is Screen.Figure -> WithArticle(d, articles, top.article) { a, _ ->
            val mentions = remember(a) { letterMentions(a.blocks) }
            FigureScreen(a.title, a.figures, top.figure, onBack = back, onText = { inText(a.id, it) }, letters = a.letters,
                // on top of the drawing, so that back returns to it
                onLetter = { f, l -> mentions[f to l]?.let { m -> stack.add(Screen.Read(a.id, Focus(0, m.block, m.start, m.end, letter = true))) } },
                tappable = { f, l -> (f to l) in mentions })
        }
        is Screen.Place -> WithPlace(d, placeCache, top.place) { p ->
            PlaceScreen(p, top.building, parts, partOf, onBack = back,
                onMention = { m -> stack.add(Screen.Read(m.article, Focus(m.part, m.index, m.start, m.end))) },
                onFigure = { b, f -> stack.add(Screen.PlaceFigure(p.entry.id, b, f)) }, onText = inText, onArticle = open, onPlace = openPlace)
        }
        is Screen.Part -> parts.firstOrNull { it.id == top.part }?.let { part ->
            var list by remember(part.id) { mutableStateOf(partCache[part.id]) }
            LaunchedEffect(part.id) {
                if (list == null) list = withContext(Dispatchers.IO) { d.partArticles(part.id) }.also { partCache[part.id] = it }
            }
            PartScreen(part, list, onBack = back, onArticle = open, onFigure = { a, f -> stack.add(Screen.Figure(a, f)) }, onText = inText)
        }
        Screen.PartsMap -> partsMap?.let { PartsMapScreen(it, parts, d::intro, onBack = back, onPart = { p -> stack.add(Screen.Part(p.id)) }) }
        is Screen.Labels -> labelled.firstOrNull { it.figure.id == top.figure }?.let { LabelScreen(it, d::intro, onBack = back, onArticle = open) }
        is Screen.PlaceFigure -> WithPlace(d, placeCache, top.place) { p ->
            // In the order of the visit page.
            val figs = remember(p, top.building, parts, partOf) { visitParts(p, top.building, parts, partOf).flatMap { it.figures } }
            val letters by produceState(emptyMap<Int, List<FigLetter>>(), figs) { value = withContext(Dispatchers.IO) { d.letters(figs.map { it.figure.id }) } }
            FigureScreen(p.entry.name, figs.map { it.figure }, top.figure, onBack = back,
                onText = { f -> figs.firstOrNull { it.figure.id == f }?.let { inText(it.article, f) } }, letters = letters) { i -> figs.getOrNull(i)?.articleTitle }
        }
    }
    }
    }
}

/** Loads an article (and the places it names) off the main thread, keeping the ones already read. */
@Composable
private fun WithArticle(
    d: Dictionary, cache: HashMap<Int, Pair<Article, List<TextMention>>>, id: Int,
    content: @Composable (Article, List<TextMention>) -> Unit,
) {
    var loaded by remember(id) { mutableStateOf(cache[id]) }
    LaunchedEffect(id) {
        if (loaded == null) loaded = withContext(Dispatchers.IO) { d.article(id) to d.textMentions(id) }.also { cache[id] = it }
    }
    val l = loaded
    if (l == null) Box(Modifier.fillMaxSize().background(MaterialTheme.colorScheme.background).statusBarsPadding())
    else content(l.first, l.second)
}

@Composable
private fun WithPlace(d: Dictionary, cache: HashMap<Int, Place>, id: Int, content: @Composable (Place) -> Unit) {
    var place by remember(id) { mutableStateOf(cache[id]) }
    LaunchedEffect(id) {
        if (place == null) place = withContext(Dispatchers.IO) { d.place(id) }.also { cache[id] = it }
    }
    val p = place
    if (p == null) Box(Modifier.fillMaxSize().background(MaterialTheme.colorScheme.background).statusBarsPadding())
    else content(p)
}
