package io.github.kotchwane.arkitekturo

import androidx.compose.ui.relocation.BringIntoViewModifierNode
import androidx.compose.ui.node.ModifierNodeElement
import androidx.compose.ui.layout.LayoutCoordinates
import androidx.compose.ui.geometry.Rect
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
import androidx.compose.material.icons.outlined.Settings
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
import androidx.compose.runtime.produceState
import androidx.compose.ui.platform.LocalContext
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.SpanStyle
import androidx.activity.compose.BackHandler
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
    homes: Int = 0,
) {
    // the text with its cursor: once the list has scrolled, the field is in the pinned header, made again when the
    // results replace the list; with the text alone, it came back with the cursor at the start ("m", "a" gave "am")
    var field by rememberSaveable(stateSaver = TextFieldValue.Saver) { mutableStateOf(TextFieldValue()) }
    val query = field.text
    // 0 Articles, 1 Lieux, 2 Où regarder, 3 En 3D (the generic church): the home screen opens on "Où regarder", shown first.
    var tab by rememberSaveable { mutableIntStateOf(2) }
    var hits by remember { mutableStateOf<List<Hit>?>(null) }
    var placeHits by remember { mutableStateOf<List<PlaceHit>?>(null) }
    // Search follows the language of the titles and article text or short presentations.
    val language = Lang.code
    val eo = Lang.eo
    LaunchedEffect(query, language) {
        if (query.isBlank()) { hits = null; placeHits = null; return@LaunchedEffect }
        delay(150)
        val (p, a) = withContext(Dispatchers.IO) { dictionary.searchPlaces(query) to dictionary.search(query, eo = eo) }
        placeHits = p; hits = a
    }
    val listState = rememberLazyListState()
    // New results start at the top, right under the bar. (They have keys of their own: with the articles' keys, the
    // list kept the article the reader had jumped to in place, and jumped about among the results at each letter.)
    // Searching, the title is not in the list (see "hero" below): the bar is its item 0.
    LaunchedEffect(hits, placeHits) { if (query.isNotBlank()) listState.scrollToItem(0) }
    // in Esperanto, the letters of the Esperanto alphabet (Ĉ after C), given with each entry
    val byLetter = remember(entries) { entries.groupBy { it.group ?: Dictionary.fold(it.title).first().uppercaseChar() } }
    val placesByLetter = remember(places) { places.groupBy { Dictionary.fold(it.name).first().uppercaseChar() } }
    val scope = rememberCoroutineScope()
    // the bar's height: a jump to a letter puts its first line just under it, not behind it
    var barHeight by remember { mutableIntStateOf(0) }
    val (nearby, onNearby) = rememberNearby(dictionary)
    // Each list has its own search (Articles: the articles; Lieux: the places), under the tabs; none on the other two.
    val searching = query.isNotBlank() && (tab == 0 || tab == 1)
    // a search's words carried to the other list ("3 lieux pour « reims » →"); otherwise a new tab starts afresh
    var carry by remember { mutableStateOf(false) }
    // Changing tab once the title has scrolled away: the list starts right under the tabs. Not on coming back to
    // this screen, which keeps its place (and its search).
    var shownTab by rememberSaveable { mutableIntStateOf(tab) }
    LaunchedEffect(tab) {
        if (tab != shownTab) {
            if (!carry) field = TextFieldValue()
            carry = false
            if (searching) listState.scrollToItem(0) else if (listState.firstVisibleItemIndex >= 1) listState.scrollToItem(1)
        }
        shownTab = tab
    }
    // The home button pressed (on any screen above this one): "Où regarder", from the top, no search.
    var homesSeen by rememberSaveable { mutableIntStateOf(homes) }
    LaunchedEffect(homes) {
        if (homes != homesSeen) {
            homesSeen = homes
            field = TextFieldValue(); tab = 2; shownTab = 2
            listState.scrollToItem(0)
        }
    }
    // back clears the search first
    BackHandler(enabled = searching) { field = TextFieldValue() }

    // The tabs, and under them in Articles and Lieux the search field: on top of the list, or of the generic church.
    // The letters above Articles and Lieux, to jump in their long lists: each with the index of its heading in the
    // list (after the title and the bar; in Lieux, after the card of the places nearby too).
    val letters: List<Pair<Char, Int>> = remember(tab, byLetter, placesByLetter) {
        val groups = when (tab) { 0 -> byLetter; 1 -> placesByLetter; else -> emptyMap() }
        var i = 2 + (if (tab == 1) 1 else 0)
        groups.map { (l, list) -> (l to i).also { i += 1 + list.size } }
    }
    val showChurch = tab == 3
    // church: the bar above the 3D view (the tabs only: the view keeps one size, see below)
    val bar: @Composable (church: Boolean) -> Unit = { church ->
        // (no scrolling for the field: see NoBringIntoView)
        Column(Modifier.fillMaxWidth().background(MaterialTheme.colorScheme.background).then(NoBringIntoView).onSizeChanged { if (!church) barHeight = it.height }) {
            PrimaryTabRow(selectedTabIndex = listOf(2, 0, 1, 3).indexOf(tab), containerColor = MaterialTheme.colorScheme.background) {
                HomeTab(tr("Où regarder"), tab == 2) { tab = 2 }
                HomeTab(tr("Articles"), tab == 0) { tab = 0 }
                HomeTab(tr("Lieux"), tab == 1) { tab = 1 }
                HomeTab(tr("En 3D"), tab == 3) { tab = 3 }
            }
            // the search of the list below, saying what it searches
            if (!church && (tab == 0 || tab == 1)) OutlinedTextField(
                value = field, singleLine = true,
                // a search starting far down a list: to the top in the same frame as the list changes, or the
                // bar, pinned there, was made again and lost the focus (the keyboard closed after one letter)
                onValueChange = { if (field.text.isBlank() && it.text.isNotBlank()) listState.requestScrollToItem(0); field = it },
                modifier = Modifier.fillMaxWidth().padding(start = 20.dp, end = 20.dp, top = 10.dp),
                placeholder = { Text(if (tab == 1) tr("Chercher une ville, une église…") else tr("Chercher dans les articles…"), maxLines = 1) },
                leadingIcon = { Icon(Icons.Filled.Search, contentDescription = null) },
                trailingIcon = {
                    if (query.isNotEmpty()) IconButton(onClick = { field = TextFieldValue() }) { Icon(Icons.Filled.Clear, contentDescription = tr("Effacer")) }
                },
                shape = RoundedCornerShape(28.dp),
                colors = OutlinedTextFieldDefaults.colors(
                    focusedContainerColor = MaterialTheme.colorScheme.surfaceVariant,
                    unfocusedContainerColor = MaterialTheme.colorScheme.surfaceVariant,
                ),
            )
            if (!church && (tab == 0 || tab == 1) && !searching && letters.size > 5) Row(
                Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()).padding(horizontal = 10.dp),
            ) {
                for ((l, i) in letters) Text(
                    l.toString(), fontFamily = Garamond, fontSize = 19.sp, fontWeight = FontWeight.SemiBold,
                    color = MaterialTheme.colorScheme.primary,
                    // jumps, not animations: an animation would build every row on the way
                    modifier = Modifier.clickable(onClickLabel = tr("Aller à la lettre %s", l)) { scope.launch { listState.scrollToItem(i, -barHeight) } }
                        .padding(horizontal = 9.dp, vertical = 8.dp),
                )
            }
        }
    }
    // The generic church takes the whole screen under the title and the tabs.
    Box(Modifier.fillMaxSize()) {
    // Once made, the 3D view stays attached even behind the other tabs (covered by the list), so that the WebView's
    // first drawing and the upload of the model to the graphics chip are done before its tab is opened: they were
    // what made it slow to open. Same place in the tree in both cases, so it is never detached in between.
    if (showChurch || churchReady) Column(Modifier.fillMaxSize().background(MaterialTheme.colorScheme.background).statusBarsPadding()) {
        // the bar there too while hidden (invisible, out of TalkBack's way), so that the 3D view keeps its size when
        // its tab is opened: resized, the page had to draw the whole model again at that moment
        Column(if (showChurch) Modifier else Modifier.alpha(0f).clearAndSetSemantics {}) { Hero(onAbout); bar(true) }
        ChurchView(churchView(), Modifier.fillMaxWidth().weight(1f), hidden = !showChurch)
    }
    if (!showChurch) LazyColumn(Modifier.fillMaxSize().background(MaterialTheme.colorScheme.background).statusBarsPadding(), state = listState, contentPadding = endPadding()) {
        // (searching, the list scrolls so that the results come right under the field)
        // Only the title: "Où regarder" opens on the drawing of his cathedral, and a band of it above the other tabs
        // made them jump when chosen. Not while searching: with the title above the bar, the list kept finding ways
        // back to its top as the reader typed (three times fixed, three times back: see SearchStaysTest). With nothing
        // above the bar, there is no top to fall back to.
        if (!searching) item(key = "hero") { Hero(onAbout) }
        stickyHeader(key = "bar") { bar(false) }
        when {
            tab == 2 && !searching -> {
                labelledFigures(labelled, partsMap, parts, dictionary::intro, onLabelled, onPartsMap, onPart)
            }
            tab == 0 && !searching -> byLetter.forEach { (letter, list) ->
                item(key = "h$letter") { LetterHeader(letter) }
                items(list, key = { it.id }) { e -> EntryRow(e) { onOpen(e.id) } }
            }
            tab == 0 -> {
                val h = hits
                val ph = placeHits.orEmpty()
                // The places are in the other tab; a single line says so when some match, and takes the search there.
                if (ph.isNotEmpty()) item(key = "toPlaces") {
                    val n = ph.count { it.building == null }.takeIf { it > 0 } ?: ph.size
                    Text(
                        count(n, "1 lieu", "%d lieux") + tr(" pour « %s » →", query.trim()),
                        style = MaterialTheme.typography.labelLarge, color = MaterialTheme.colorScheme.primary,
                        modifier = Modifier.fillMaxWidth().clickable { carry = true; tab = 1 }.padding(horizontal = 20.dp, vertical = 12.dp),
                    )
                }
                if (h != null && h.isEmpty()) item(key = "none") { Empty(tr("Aucun article")) }
                if (h != null) items(h, key = { "s${it.id}" }) { hit -> val context = LocalContext.current; HitRow(hit, { dictionary.snippet(context, it) }) { onOpen(hit.id) } }
            }
            tab == 1 && !searching -> placesList(places, nearby, onNearby) { onPlace(it, null) }
            tab == 1 -> {
                val ph = placeHits
                if (ph != null && ph.isEmpty()) item(key = "none") { Empty(tr("Aucun lieu")) }
                if (ph != null) items(ph, key = { "p${it.place.id}-${it.building?.id}" }) { hit ->
                    val b = hit.building
                    PlaceRow(
                        if (b == null) hit.place else hit.place.copy(mentions = b.mentions, figures = b.figures),
                        buildingName = b?.name,
                    ) { onPlace(hit.place.id, b?.id) }
                }
            }
        }
        // Searching, room under the results: the list can always keep the field at the top. Without it, while the
        // first results were on their way (none to show) or when there were few, the list fell back to its top, the
        // title showing, then down again to the results: at each letter, it seemed to scroll up again and again.
        if (searching) item(key = "room") { Spacer(Modifier.fillParentMaxHeight()) }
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

/** The name, and whose work it is, on one line with the settings' gear: the height of a top bar. (The dictionary's full
 *  title, over two lines here, took twice that on every tab; it is at the top of À propos.) */
@Composable
private fun Hero(onAbout: () -> Unit) {
    Row(Modifier.fillMaxWidth().heightIn(min = 56.dp).padding(start = 20.dp, end = 8.dp), verticalAlignment = Alignment.CenterVertically) {
        Row(Modifier.weight(1f)) {
            Text("Arkitekturo", fontFamily = Garamond, fontWeight = FontWeight.SemiBold, fontSize = 26.sp, maxLines = 1,
                modifier = Modifier.alignByBaseline())
            Text(tr("d’après Viollet-le-Duc"), fontFamily = Garamond, fontStyle = FontStyle.Italic, fontSize = 17.sp, maxLines = 1,
                overflow = androidx.compose.ui.text.style.TextOverflow.Ellipsis, color = MaterialTheme.colorScheme.onSurfaceVariant,
                modifier = Modifier.alignByBaseline().padding(start = 10.dp))
        }
        IconButton(onClick = onAbout) {
            Icon(Icons.Outlined.Settings, contentDescription = tr("Réglages"), tint = MaterialTheme.colorScheme.onSurfaceVariant)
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
            count(e.nfig, "1 dessin", "%d dessins"),
            style = MaterialTheme.typography.labelMedium, color = MaterialTheme.colorScheme.onSurfaceVariant,
        )
    }
}

/**
 * The bar is pinned on the screen, so it never needs scrolling into view. But with the keyboard opening, the search
 * field asked the list to show it, and the list scrolled to where the bar really is: its top, under the title. After a
 * jump to a letter, tapping the field slid the list all the way back up (the bug that came back three times).
 */
private class NoBringIntoViewNode : Modifier.Node(), BringIntoViewModifierNode {
    override suspend fun bringIntoView(childCoordinates: LayoutCoordinates, boundsProvider: () -> Rect?) {}
}

private object NoBringIntoView : ModifierNodeElement<NoBringIntoViewNode>() {
    override fun create() = NoBringIntoViewNode()
    override fun update(node: NoBringIntoViewNode) {}
    override fun equals(other: Any?) = other === this
    override fun hashCode() = 0x5ca1e
}

/** The snippets, one at a time: the rows on the screen all asked at once, each with a whole article in memory. */
@OptIn(kotlinx.coroutines.ExperimentalCoroutinesApi::class)
private val SNIPPETS = Dispatchers.IO.limitedParallelism(1)

@Composable
private fun HitRow(hit: Hit, snippetOf: (Hit) -> String?, onClick: () -> Unit) {
    // a match in the text: its snippet, cut from the article once the row is shown (the index has no copy of the text)
    val snippet by produceState(hit.snippet, hit) { if (hit.terms != null) value = withContext(SNIPPETS) { snippetOf(hit) } }
    Column(Modifier.fillMaxWidth().clickable(onClick = onClick).padding(horizontal = 20.dp, vertical = 10.dp)) {
        Text(hit.title, fontFamily = Garamond, fontSize = 20.sp, fontWeight = FontWeight.Medium)
        snippet?.let { s ->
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
