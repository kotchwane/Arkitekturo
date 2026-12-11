package io.github.kotchwane.arkitekturo

import androidx.compose.foundation.ExperimentalFoundationApi
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import kotlinx.coroutines.launch
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.ui.layout.onSizeChanged
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Box
import androidx.compose.ui.draw.alpha
import androidx.compose.ui.semantics.clearAndSetSemantics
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
import androidx.compose.ui.text.input.TextFieldValue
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
 * The home screen: the title, then the search field and four tabs ("Où regarder", articles, places, 3D). The
 * title scrolls away; the search field and the tabs stay on top. Each tab searches its own kind only.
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
    churchReady: Boolean,
    onLabelled: (LabelledFigure) -> Unit,
    onPlace: (place: Int, building: Int?) -> Unit,
    onAbout: () -> Unit,
) {
    // the text with its cursor: once the list has scrolled, the field is in the pinned header, made again when the
    // results replace the list; with the text alone, it came back with the cursor at the start ("m", "a" gave "am")
    var field by rememberSaveable(stateSaver = TextFieldValue.Saver) { mutableStateOf(TextFieldValue()) }
    val query = field.text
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
    // New results start at the top. (They have keys of their own: with the articles' keys, the list kept the article
    // the reader had jumped to in place, and jumped about among the results at each letter typed.)
    LaunchedEffect(hits, placeHits) { if (query.isNotBlank()) listState.scrollToItem(0) }
    val byLetter = remember(entries) { entries.groupBy { Dictionary.fold(it.title).first().uppercaseChar() } }
    val placesByLetter = remember(places) { places.groupBy { Dictionary.fold(it.name).first().uppercaseChar() } }
    val scope = rememberCoroutineScope()
    // the bar's height: a jump to a letter puts its first line just under it, not behind it
    var barHeight by remember { mutableIntStateOf(0) }
    val (nearby, onNearby) = rememberNearby(dictionary)
    val searching = query.isNotBlank()
    // Changing tab once the title has scrolled away: the list starts right under the search field. Not on
    // coming back to this screen, which keeps its place.
    var shownTab by rememberSaveable { mutableIntStateOf(tab) }
    LaunchedEffect(tab) {
        if (tab != shownTab && listState.firstVisibleItemIndex >= 1) listState.scrollToItem(1)
        shownTab = tab
    }

    // The search field and the tabs: on top of the list, or of the generic church.
    // The letters above Articles and Lieux, to jump in their long lists: each with the index of its heading in the
    // list (after the title and the bar; in Lieux, after the card of the places nearby too).
    val letters: List<Pair<Char, Int>> = remember(tab, byLetter, placesByLetter) {
        val groups = when (tab) { 0 -> byLetter; 1 -> placesByLetter; else -> emptyMap() }
        var i = 2 + (if (tab == 1) 1 else 0)
        groups.map { (l, list) -> (l to i).also { i += 1 + list.size } }
    }
    val showChurch = tab == 3 && !searching
    // church: the bar above the 3D view (no letters there: the view keeps one size, see below)
    val bar: @Composable (church: Boolean) -> Unit = { church ->
        // the copy above the hidden 3D view never takes the focus: the keyboard's letters went into it (see below)
        val ghost = church && !showChurch
        Column(Modifier.fillMaxWidth().background(MaterialTheme.colorScheme.background).onSizeChanged { if (!church) barHeight = it.height }) {
            // the search field, and À propos at its right: on every tab, even once the title has scrolled away
            Row(Modifier.padding(start = 20.dp, end = 8.dp, top = 8.dp), verticalAlignment = Alignment.CenterVertically) {
            OutlinedTextField(
                value = field, singleLine = true, enabled = !ghost,
                // a search starting far down a list: to the top in the same frame as the list changes, or the
                // bar, pinned there, was made again and lost the focus (the keyboard closed after one letter)
                onValueChange = { if (field.text.isBlank() && it.text.isNotBlank()) listState.requestScrollToItem(0); field = it },
                modifier = Modifier.weight(1f),
                placeholder = { Text(if (tab == 1) "Chercher une ville, une église…" else "Chercher un mot…", maxLines = 1) },
                leadingIcon = { Icon(Icons.Filled.Search, contentDescription = null) },
                trailingIcon = {
                    if (query.isNotEmpty()) IconButton(onClick = { field = TextFieldValue() }) { Icon(Icons.Filled.Clear, contentDescription = "Effacer") }
                },
                shape = RoundedCornerShape(28.dp),
                colors = OutlinedTextFieldDefaults.colors(
                    focusedContainerColor = MaterialTheme.colorScheme.surfaceVariant,
                    unfocusedContainerColor = MaterialTheme.colorScheme.surfaceVariant,
                ),
            )
                IconButton(onClick = onAbout) {
                    Icon(Icons.Outlined.Info, contentDescription = "À propos", tint = MaterialTheme.colorScheme.onSurfaceVariant)
                }
            }
            PrimaryTabRow(selectedTabIndex = listOf(2, 0, 1, 3).indexOf(tab), containerColor = MaterialTheme.colorScheme.background) {
                HomeTab("Où regarder", tab == 2) { tab = 2 }
                HomeTab("Articles", tab == 0) { tab = 0 }
                HomeTab("Lieux", tab == 1) { tab = 1 }
                HomeTab("En 3D", tab == 3) { field = TextFieldValue(); tab = 3 }   // a search going on: the church all the same
            }
            if (!church && (tab == 0 || tab == 1) && !searching && letters.size > 5) Row(
                Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()).padding(horizontal = 10.dp),
            ) {
                for ((l, i) in letters) Text(
                    l.toString(), fontFamily = Garamond, fontSize = 19.sp, fontWeight = FontWeight.SemiBold,
                    color = MaterialTheme.colorScheme.primary,
                    // jumps, not animations: an animation would build every row on the way
                    modifier = Modifier.clickable(onClickLabel = "Aller à la lettre $l") { scope.launch { listState.scrollToItem(i, -barHeight) } }
                        .padding(horizontal = 9.dp, vertical = 8.dp),
                )
            }
        }
    }
    // The generic church takes the whole screen under the bar; typing a search goes to the articles.
    LaunchedEffect(searching) { if (searching && tab == 3) tab = 0 }
    Box(Modifier.fillMaxSize()) {
    // Once made, the 3D view stays attached even behind the other tabs (covered by the list), so that the WebView's
    // first drawing and the upload of the model to the graphics chip are done before its tab is opened: they were
    // what made it slow to open. Same place in the tree in both cases, so it is never detached in between.
    if (showChurch || churchReady) Column(Modifier.fillMaxSize().background(MaterialTheme.colorScheme.background).statusBarsPadding()) {
        // the bar there too while hidden (invisible, out of TalkBack's way), so that the 3D view keeps its size when
        // its tab is opened: resized, the page had to draw the whole model again at that moment
        Box(if (showChurch) Modifier else Modifier.alpha(0f).clearAndSetSemantics {}) { bar(true) }
        ChurchView(churchView(), Modifier.fillMaxWidth().weight(1f), hidden = !showChurch)
    }
    if (!showChurch) LazyColumn(Modifier.fillMaxSize().background(MaterialTheme.colorScheme.background).statusBarsPadding(), state = listState, contentPadding = endPadding()) {
        // While searching, the results come right under the search field.
        if (!searching) item(key = "hero") {
            // Only the title: "Où regarder" opens on the drawing of his cathedral, and a band of it above the other
            // tabs made them jump when chosen.
            Hero()
        }
        stickyHeader(key = "bar") { bar(false) }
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
                if (h != null) items(h, key = { "s${it.id}" }) { hit -> HitRow(hit) { onOpen(hit.id) } }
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
}

/** A tab of the home screen; four fit across a phone, so without the usual padding on the sides. */
@Composable
private fun HomeTab(label: String, selected: Boolean, onClick: () -> Unit) {
    Tab(selected = selected, onClick = onClick) {
        Text(label, fontFamily = Garamond, fontSize = 17.sp, maxLines = 1, softWrap = false, modifier = Modifier.padding(vertical = 12.dp))
    }
}

@Composable
private fun Hero() {
    Column(Modifier.fillMaxWidth()) {
        Column(Modifier.padding(start = 20.dp, end = 20.dp, top = 16.dp, bottom = 12.dp)) {
            Text("Arkitekturo", fontFamily = Garamond, fontWeight = FontWeight.SemiBold, fontSize = 34.sp)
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
