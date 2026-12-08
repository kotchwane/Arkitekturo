package io.github.kotchwane.arkitekturo

import androidx.compose.foundation.ExperimentalFoundationApi
import androidx.compose.foundation.background
import androidx.compose.runtime.produceState
import androidx.compose.ui.BiasAlignment
import androidx.compose.ui.draw.clipToBounds
import androidx.compose.foundation.layout.wrapContentHeight
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Clear
import androidx.compose.material.icons.filled.Search
import androidx.compose.material.icons.outlined.Info
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.OutlinedTextFieldDefaults
import androidx.compose.material3.PrimaryTabRow
import androidx.compose.material3.Tab
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.SpanStyle
import androidx.compose.ui.text.buildAnnotatedString
import androidx.compose.ui.text.font.FontStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.withStyle
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.em
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.delay
import kotlinx.coroutines.withContext

/**
 * The home screen: one of his drawings, then the search field and three tabs ("Où regarder", articles, places). The
 * drawing scrolls away; the search field and the tabs stay on top. Each tab searches its own kind only.
 */
@OptIn(ExperimentalFoundationApi::class)
@Composable
fun IndexScreen(
    dictionary: Dictionary,
    entries: List<Entry>,
    places: List<PlaceEntry>,
    partsMap: PartsMap?,
    parts: List<PartEntry>,
    labelled: List<LabelledFigure>,
    onOpen: (Int) -> Unit,
    onPartsMap: () -> Unit,
    onPart: (PartEntry) -> Unit,
    churchView: () -> android.webkit.WebView,
    onLabelled: (LabelledFigure) -> Unit,
    onPlace: (place: Int, building: Int?) -> Unit,
    onFigure: (article: Int, figure: Int) -> Unit,
    onAbout: () -> Unit,
) {
    var query by rememberSaveable { mutableStateOf("") }
    // 0 Articles, 1 Lieux, 2 Où regarder, 3 En 3D (the generic church): the home screen opens on "Où regarder", shown first.
    var tab by rememberSaveable { mutableIntStateOf(2) }
    var hits by remember { mutableStateOf<List<Hit>?>(null) }
    var placeHits by remember { mutableStateOf<List<PlaceHit>?>(null) }
    LaunchedEffect(query) {
        if (query.isBlank()) { hits = null; placeHits = null; return@LaunchedEffect }
        delay(150)
        val (p, a) = withContext(Dispatchers.IO) { dictionary.searchPlaces(query) to dictionary.search(query) }
        placeHits = p; hits = a
    }
    val listState = rememberLazyListState()
    val byLetter = remember(entries) { entries.groupBy { Dictionary.fold(it.title).first().uppercaseChar() } }
    val (nearby, onNearby) = rememberNearby(dictionary)
    val hero by produceState<Block.Figure?>(null, dictionary) { value = withContext(Dispatchers.IO) { dictionary.figureNamed(HOME_FIGURE) } }
    val cathedral = remember(entries) { entries.firstOrNull { it.title == "Cathédrale" } }
    val searching = query.isNotBlank()
    // Changing tab once the drawing has scrolled away: the list starts right under the search field. Not on
    // coming back to this screen, which keeps its place.
    var shownTab by rememberSaveable { mutableIntStateOf(tab) }
    LaunchedEffect(tab) {
        if (tab != shownTab && listState.firstVisibleItemIndex >= 1) listState.scrollToItem(1)
        shownTab = tab
    }

    // The search field and the tabs: on top of the list, or of the generic church.
    val bar: @Composable () -> Unit = {
        Column(Modifier.fillMaxWidth().background(MaterialTheme.colorScheme.background)) {
            OutlinedTextField(
                value = query, onValueChange = { query = it }, singleLine = true,
                modifier = Modifier.fillMaxWidth().padding(start = 20.dp, end = 20.dp, top = 8.dp),
                placeholder = { Text(if (tab == 1) "Chercher une ville, une église…" else "Chercher un mot…", maxLines = 1) },
                leadingIcon = { Icon(Icons.Filled.Search, contentDescription = null) },
                trailingIcon = {
                    if (query.isNotEmpty()) IconButton(onClick = { query = "" }) { Icon(Icons.Filled.Clear, contentDescription = "Effacer") }
                },
                shape = RoundedCornerShape(28.dp),
                colors = OutlinedTextFieldDefaults.colors(
                    focusedContainerColor = MaterialTheme.colorScheme.surfaceVariant,
                    unfocusedContainerColor = MaterialTheme.colorScheme.surfaceVariant,
                ),
            )
            PrimaryTabRow(selectedTabIndex = listOf(2, 0, 1, 3).indexOf(tab), containerColor = MaterialTheme.colorScheme.background) {
                HomeTab("Où regarder", tab == 2) { tab = 2 }
                HomeTab("Articles", tab == 0) { tab = 0 }
                HomeTab("Lieux", tab == 1) { tab = 1 }
                HomeTab("En 3D", tab == 3) { query = ""; tab = 3 }   // a search going on: the church all the same
            }
        }
    }
    // The generic church takes the whole screen under the bar; typing a search goes to the articles.
    LaunchedEffect(searching) { if (searching && tab == 3) tab = 0 }
    if (tab == 3 && !searching) {
        Column(Modifier.fillMaxSize().background(MaterialTheme.colorScheme.background).statusBarsPadding()) {
            bar()
            ChurchView(churchView(), Modifier.fillMaxWidth().weight(1f))
        }
        return
    }

    LazyColumn(Modifier.fillMaxSize().background(MaterialTheme.colorScheme.background).statusBarsPadding(), state = listState, contentPadding = endPadding()) {
        // While searching, the results come right under the search field.
        if (!searching) item(key = "hero") {
            // "Où regarder" starts with this same drawing, its parts to touch: no band of it above.
            Hero(hero, band = tab != 2, onAbout = onAbout) { f -> cathedral?.let { onFigure(it.id, f.id) } }
        }
        stickyHeader(key = "bar") { bar() }
        when {
            tab == 2 && !searching -> {
                labelledFigures(labelled, partsMap, parts, dictionary::intro, onLabelled, onPartsMap, onPart)
            }
            tab == 0 && !searching -> byLetter.forEach { (letter, list) ->
                item(key = "h$letter") { LetterHeader(letter) }
                items(list, key = { it.id }) { e -> EntryRow(e) { onOpen(e.id) } }
            }
            tab != 1 -> {
                val h = hits
                val ph = placeHits.orEmpty()
                // The places are in the other tab; a single line says so when some match.
                if (ph.isNotEmpty()) item(key = "toPlaces") {
                    val n = ph.count { it.building == null }.takeIf { it > 0 } ?: ph.size
                    Text(
                        (if (n == 1) "1 lieu" else "$n lieux") + " pour « ${query.trim()} » →",
                        style = MaterialTheme.typography.labelLarge, color = MaterialTheme.colorScheme.primary,
                        modifier = Modifier.fillMaxWidth().clickable { tab = 1 }.padding(horizontal = 20.dp, vertical = 12.dp),
                    )
                }
                if (h != null && h.isEmpty()) item(key = "none") { Empty("Aucun article") }
                if (h != null) items(h, key = { it.id }) { hit -> HitRow(hit) { onOpen(hit.id) } }
            }
            !searching -> placesList(places, nearby, onNearby) { onPlace(it, null) }
            else -> {
                val ph = placeHits
                if (ph != null && ph.isEmpty()) item(key = "none") { Empty("Aucun lieu") }
                if (ph != null) items(ph, key = { "p${it.place.id}-${it.building?.id}" }) { hit ->
                    val b = hit.building
                    PlaceRow(
                        if (b == null) hit.place else hit.place.copy(mentions = b.mentions, figures = b.figures),
                        buildingName = b?.name,
                    ) { onPlace(hit.place.id, b?.id) }
                }
            }
        }
    }
}

/** A tab of the home screen; four fit across a phone, so without the usual padding on the sides. */
@Composable
private fun HomeTab(label: String, selected: Boolean, onClick: () -> Unit) {
    Tab(selected = selected, onClick = onClick) {
        Text(label, fontFamily = Garamond, fontSize = 17.sp, maxLines = 1, softWrap = false, modifier = Modifier.padding(vertical = 12.dp))
    }
}

/** The drawing at the top of the home screen. */
const val HOME_FIGURE = "Cathedrale.XIIIe.siecle.png"

@Composable
private fun Hero(figure: Block.Figure?, band: Boolean, onAbout: () -> Unit, onFigure: (Block.Figure) -> Unit) {
    val paper = LocalPaper.current
    Column(Modifier.fillMaxWidth()) {
        Column(Modifier.padding(start = 20.dp, end = 20.dp, top = 16.dp, bottom = 12.dp)) {
            // the title, and the credits (À propos) at its right
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text("Arkitekturo", fontFamily = Garamond, fontWeight = FontWeight.SemiBold, fontSize = 34.sp, modifier = Modifier.weight(1f))
                IconButton(onClick = onAbout) {
                    Icon(Icons.Outlined.Info, contentDescription = "À propos", tint = MaterialTheme.colorScheme.onSurfaceVariant)
                }
            }
            Text(
                buildAnnotatedString {
                    val sup = SpanStyle(baselineShift = androidx.compose.ui.text.style.BaselineShift.Superscript, fontSize = 0.7.em)
                    append("Viollet-le-Duc · Dictionnaire raisonné de l’architecture française du XI")
                    withStyle(sup) { append("e") }
                    append(" au XVI")
                    withStyle(sup) { append("e") }
                    append(" siècle")
                },
                fontFamily = Garamond, fontSize = 17.sp, lineHeight = 22.sp, color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
        }
        // A band of the drawing, its spires and portals; tapping it opens it whole.
        if (band) Box(
            Modifier.fillMaxWidth().height(300.dp).clipToBounds().background(paper.paper)
                .then(if (figure != null) Modifier.clickable { onFigure(figure) } else Modifier),
        ) {
            if (figure != null) Drawing(
                figure.id, figure.width, figure.height, maxWidth = 1080,
                modifier = Modifier.fillMaxWidth().wrapContentHeight(BiasAlignment.Vertical(-0.2f), unbounded = true),
            )
            Text(
                "Cathédrale, fig. 18", fontFamily = Garamond, fontStyle = FontStyle.Italic, fontSize = 14.sp,
                color = paper.ink.copy(alpha = 0.75f),
                modifier = Modifier.align(Alignment.BottomEnd).background(paper.paper.copy(alpha = 0.85f)).padding(horizontal = 10.dp, vertical = 4.dp),
            )
        }
    }
}

@Composable
private fun Empty(text: String) {
    Text(text, Modifier.padding(20.dp), color = MaterialTheme.colorScheme.onSurfaceVariant)
}

@Composable
private fun EntryRow(e: Entry, onClick: () -> Unit) {
    Row(
        Modifier.fillMaxWidth().clickable(onClick = onClick).heightIn(min = 48.dp).padding(horizontal = 20.dp, vertical = 8.dp),
        verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        Text(e.title, fontFamily = Garamond, fontSize = 20.sp, modifier = Modifier.weight(1f))
        if (e.nfig > 0) Text(
            if (e.nfig == 1) "1 dessin" else "${e.nfig} dessins",
            style = MaterialTheme.typography.labelMedium, color = MaterialTheme.colorScheme.onSurfaceVariant,
        )
    }
}

@Composable
private fun HitRow(hit: Hit, onClick: () -> Unit) {
    Column(Modifier.fillMaxWidth().clickable(onClick = onClick).padding(horizontal = 20.dp, vertical = 10.dp)) {
        Text(hit.title, fontFamily = Garamond, fontSize = 20.sp, fontWeight = FontWeight.Medium)
        hit.snippet?.let { s ->
            val accent = MaterialTheme.colorScheme.primary
            Text(
                buildAnnotatedString {
                    // The snippet marks matches with « »: drawn in the accent colour instead.
                    var i = 0
                    while (i < s.length) {
                        val a = s.indexOf('«', i)
                        if (a < 0) { append(s.substring(i)); break }
                        append(s.substring(i, a))
                        val b = s.indexOf('»', a).let { if (it < 0) s.length else it }
                        withStyle(SpanStyle(color = accent, fontStyle = FontStyle.Normal, fontWeight = FontWeight.SemiBold)) { append(s.substring(a + 1, b)) }
                        i = b + 1
                    }
                },
                fontFamily = Garamond, fontSize = 16.sp, color = MaterialTheme.colorScheme.onSurfaceVariant, maxLines = 3,
            )
        }
    }
    HorizontalDivider(Modifier.padding(start = 20.dp), color = MaterialTheme.colorScheme.outlineVariant)
}
