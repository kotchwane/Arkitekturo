package io.github.kotchwane.arkitekturo

import androidx.compose.foundation.ExperimentalFoundationApi
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material3.AssistChip
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.FilterChip
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TopAppBar
import androidx.compose.material3.TopAppBarDefaults
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.text.AnnotatedString
import androidx.compose.ui.text.SpanStyle
import androidx.compose.ui.text.buildAnnotatedString
import androidx.compose.ui.text.font.FontStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.BaselineShift
import androidx.compose.ui.text.withStyle
import androidx.compose.ui.unit.TextUnit
import androidx.compose.ui.unit.TextUnitType
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.launch

/** One part of the church on a visit page: his drawings of it there, then his passages. */
class VisitPart(val id: Int, val name: String, val figures: List<PlaceFigure>, val mentions: List<Mention>, val centuries: List<String>)

private const val OTHER_PART = -1

/** What he says of a place (or of one of its buildings), part by part of the church, in the order of a visit.
 *  Articles outside the parts come last, as "Autres articles". */
fun visitParts(place: Place, building: Int?, parts: List<PartEntry>, partOf: Map<Int, Pair<Int, Int>>): List<VisitPart> {
    val figs = if (building == null) place.figures else place.figures.filter { it.building == building }
    val ms = if (building == null) place.mentions else place.mentions.filter { it.building == building }
    fun partId(article: Int) = partOf[article]?.first ?: OTHER_PART
    fun rank(article: Int) = partOf[article]?.second ?: Int.MAX_VALUE
    val century = centuryOf(place, building)
    return (parts.map { it.id to it.name } + (OTHER_PART to "Autres articles")).mapNotNull { (id, name) ->
        // sortedWith is stable: within an article, drawings and passages keep his order.
        val f = figs.filter { partId(it.article) == id }.sortedWith(compareBy({ rank(it.article) }, { it.articleTitle }))
        val m = ms.filter { partId(it.article) == id }.sortedWith(compareBy({ rank(it.article) }, { it.articleTitle }))
        if (f.isEmpty() && m.isEmpty()) return@mapNotNull null
        val cs = (m.map { it.article to it.building } + f.map { it.article to it.building })
            .mapNotNull { (a, b) -> century(a, b) }.flatMap { it.split(", ") }.distinct().sortedBy { romanValue(it) }
        VisitPart(id, name, f, m, cs)
    }
}

/** The index's century for a passage: the building's own line when the index has lines for that building,
 *  otherwise the place's. */
private fun centuryOf(place: Place, building: Int?): (article: Int, building: Int?) -> String? {
    val withLines = place.centuries.keys.mapNotNull { it.first }.toSet()
    return { a, b ->
        val bb = b ?: building
        if (bb != null && bb in withLines) place.centuries[bb to a] else place.centuries[null to a]
    }
}

private fun romanValue(s: String): Int {
    val v = mapOf('I' to 1, 'V' to 5, 'X' to 10)
    val r = s.trimEnd('e').map { v[it] ?: 0 }
    return r.indices.sumOf { i -> if (i + 1 < r.size && r[i] < r[i + 1]) -r[i] else r[i] }
}

private const val PASSAGES_SHOWN = 3

/** A place, or one of its buildings, as a visitor reads it: his drawings first, part by part of the church,
 *  each with his sentence that calls it; then his passages; then the articles to read and the places nearby. */
@OptIn(ExperimentalMaterial3Api::class, ExperimentalFoundationApi::class)
@Composable
fun PlaceScreen(
    place: Place,
    initialBuilding: Int?,
    parts: List<PartEntry>,
    partOf: Map<Int, Pair<Int, Int>>,
    onBack: () -> Unit,
    onMention: (Mention) -> Unit,
    onFigure: (building: Int?, figure: Int) -> Unit,
    onText: (article: Int, figure: Int) -> Unit,
    onArticle: (Int) -> Unit,
    onPlace: (Int) -> Unit,
) {
    val colors = MaterialTheme.colorScheme
    val paper = LocalPaper.current
    var building by rememberSaveable(place.entry.id) { mutableStateOf(initialBuilding) }
    val sections = remember(place, building, parts, partOf) { visitParts(place, building, parts, partOf) }
    val century = remember(place, building) { centuryOf(place, building) }
    // The parts opened past their first passages (all his drawings are shown).
    var openText by rememberSaveable(place.entry.id, building) { mutableStateOf(setOf<Int>()) }
    val b = place.buildings.firstOrNull { it.id == building }
    val title = b?.name ?: place.entry.name
    val listState = rememberLazyListState()
    val scope = rememberCoroutineScope()

    Column(Modifier.fillMaxSize().background(colors.background)) {
        TopAppBar(
            title = { Text(title, fontFamily = Garamond, fontSize = 22.sp, maxLines = 1) },
            navigationIcon = { IconButton(onClick = onBack) { Icon(Icons.AutoMirrored.Filled.ArrowBack, contentDescription = "Retour") } },
            actions = { HomeButton() },
            colors = TopAppBarDefaults.topAppBarColors(containerColor = colors.background),
        )
        // Where each part begins in the list, for the chips.
        val starts = HashMap<Int, Int>()
        LazyColumn(Modifier.fillMaxSize(), state = listState, contentPadding = PaddingValues(bottom = 32.dp)) {
            var n = 0
            item(key = "head") {
                Column(Modifier.padding(horizontal = 20.dp).padding(bottom = 8.dp)) {
                    Text(title.uppercase(), fontFamily = Garamond, fontWeight = FontWeight.Bold, fontSize = 28.sp, lineHeight = 32.sp)
                    val nm = b?.mentions ?: place.entry.mentions
                    val nf = b?.figures ?: place.entry.figures
                    val sub = listOfNotNull(if (b != null) place.entry.name else null, place.entry.dept,
                        mentionsLabel(nm).takeIf { nm > 0 }, drawingsLabel(nf).takeIf { nf > 0 }).joinToString(" · ")
                    Text(sub, style = MaterialTheme.typography.labelLarge, color = colors.onSurfaceVariant)
                    if (b == null && place.otherNames.isNotEmpty()) Text(
                        "Aussi écrit : " + place.otherNames.joinToString(", "),
                        style = MaterialTheme.typography.bodySmall, color = colors.onSurfaceVariant, modifier = Modifier.padding(top = 2.dp),
                    )
                }
            }
            n++
            if (place.buildings.isNotEmpty()) {
                item(key = "buildings") {
                    // One row that scrolls sideways: Paris alone has some forty buildings.
                    LazyRow(contentPadding = PaddingValues(horizontal = 16.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        item { FilterChip(selected = building == null, onClick = { building = null }, label = { Text("Tout ${place.entry.name}") }) }
                        items(place.buildings, key = { "b${it.id}" }) { x ->
                            FilterChip(
                                selected = building == x.id, onClick = { building = if (building == x.id) null else x.id },
                                label = { Text("${x.name} · ${x.mentions + x.figures}") },
                            )
                        }
                    }
                }
                n++
            }
            if (sections.size > 1) {
                stickyHeader(key = "where") {
                    Column(Modifier.fillMaxWidth().background(colors.background)) {
                        LazyRow(
                            contentPadding = PaddingValues(horizontal = 16.dp, vertical = 6.dp), horizontalArrangement = Arrangement.spacedBy(8.dp),
                        ) {
                            items(sections, key = { "c${it.id}" }) { s ->
                                AssistChip(onClick = { starts[s.id]?.let { scope.launch { listState.animateScrollToItem(it) } } }, label = { Text(s.name) })
                            }
                        }
                        HorizontalDivider(color = colors.outlineVariant)
                    }
                }
                n++
            }
            for (s in sections) {
                starts[s.id] = n
                item(key = "p${s.id}") { PartHead(s) }
                n++
                val figs = s.figures
                items(figs, key = { "f${s.id}-${it.figure.id}" }) { f ->
                    VisitFigure(f, paper, onOpen = { onFigure(building, f.figure.id) }, onText = { onText(f.article, f.figure.id) })
                }
                n += figs.size
                val ms = if (s.id in openText) s.mentions else s.mentions.take(PASSAGES_SHOWN)
                items(ms.size, key = { "m${s.id}-$it" }) { i -> Passage(ms[i], century(ms[i].article, ms[i].building)) { onMention(ms[i]) } }
                n += ms.size
                if (s.mentions.size > ms.size) {
                    item(key = "mm${s.id}") {
                        TextButton(onClick = { openText = openText + s.id }, modifier = Modifier.padding(horizontal = 8.dp)) {
                            Text("Lire les ${s.mentions.size - ms.size} autres passages")
                        }
                    }
                    n++
                }
            }
            // The articles that say the most of it; each opens at its first passage on the place (its top said nothing
            // of it, the user, 2026-12-12).
            val byArticle = sections.flatMap { it.mentions }.groupBy { it.article }.entries.sortedByDescending { it.value.size }.take(6)
            if (byArticle.isNotEmpty()) {
                item(key = "understand") { BlockHead("Pour comprendre", "Les articles qui en parlent le plus") }
                items(byArticle, key = { "u${it.key}" }) { (a, list) ->
                    Row(
                        Modifier.fillMaxWidth().clickable { onMention(list.minWith(compareBy({ it.part }, { it.index }, { it.start }))) }.heightIn(min = 48.dp).padding(horizontal = 20.dp, vertical = 8.dp),
                        verticalAlignment = Alignment.CenterVertically,
                    ) {
                        Text(list.first().articleTitle + " ›", fontFamily = Garamond, fontSize = 20.sp, color = colors.primary, modifier = Modifier.weight(1f))
                        Text(if (list.size == 1) "1 passage" else "${list.size} passages", style = MaterialTheme.typography.labelMedium, color = colors.onSurfaceVariant)
                    }
                }
            }
            if (place.near.isNotEmpty()) {
                item(key = "near") { BlockHead("Aux alentours", "Les lieux qu’il nomme, par distance") }
                items(place.near, key = { "n${it.id}" }) { p -> PlaceRow(p) { onPlace(p.id) } }
            }
            item(key = "end") { Box(Modifier.navigationBarsPadding()) }
        }
    }
}

@Composable
private fun PartHead(s: VisitPart) {
    val colors = MaterialTheme.colorScheme
    Column(Modifier.fillMaxWidth().padding(start = 20.dp, end = 20.dp, top = 22.dp, bottom = 6.dp)) {
        Text(s.name, fontFamily = Garamond, fontWeight = FontWeight.Medium, fontSize = 27.sp, lineHeight = 31.sp)
        TitleRule()
        val meta = buildAnnotatedString {
            s.centuries.forEachIndexed { i, c -> if (i > 0) append(", "); appendWithCenturies(c) }
            val rest = listOfNotNull(
                if (s.mentions.size == 1) "1 passage" else "${s.mentions.size} passages".takeIf { s.mentions.isNotEmpty() },
                drawingsLabel(s.figures.size).takeIf { s.figures.isNotEmpty() },
            )
            if (s.centuries.isNotEmpty() && rest.isNotEmpty()) append(" · ")
            append(rest.joinToString(" · "))
        }
        Text(meta, style = MaterialTheme.typography.labelLarge, color = colors.onSurfaceVariant)
    }
}

@Composable
private fun BlockHead(title: String, lead: String) {
    Column(Modifier.fillMaxWidth().padding(start = 20.dp, end = 20.dp, top = 28.dp, bottom = 4.dp)) {
        Text(title, fontFamily = Garamond, fontWeight = FontWeight.Medium, fontSize = 26.sp)
        TitleRule()
        Text(lead, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
    }
}

/** One of his drawings, large, with his sentence that calls it; the source opens the article at the drawing. */
@Composable
fun VisitFigure(f: PlaceFigure, paper: Paper, onOpen: () -> Unit, onText: () -> Unit) {
    val colors = MaterialTheme.colorScheme
    Column(Modifier.fillMaxWidth().padding(start = 12.dp, end = 12.dp, top = 8.dp, bottom = 12.dp)) {
        BoxWithConstraints(
            Modifier.fillMaxWidth().clip(RoundedCornerShape(4.dp)).background(paper.paper).border(1.dp, paper.rule, RoundedCornerShape(4.dp))
                .clickable(onClick = onOpen).padding(10.dp),
            contentAlignment = Alignment.Center,
        ) {
            val px = with(LocalDensity.current) { maxWidth.roundToPx() }
            // Narrow drawings (plans, profiles) are not blown up beyond twice their size.
            val maxW = with(LocalDensity.current) { (f.figure.width * 2).toDp() }
            Box(Modifier.widthIn(max = maxW).heightIn(max = 520.dp)) { Drawing(f.figure.id, f.figure.width, f.figure.height, px) }
        }
        f.caption?.let {
            Text(
                buildAnnotatedString { appendWithCenturies(it) }, fontFamily = Garamond, fontStyle = FontStyle.Italic, fontSize = 18.sp, lineHeight = 24.sp,
                modifier = Modifier.padding(start = 8.dp, end = 8.dp, top = 8.dp),
            )
        }
        Row(Modifier.clip(RoundedCornerShape(4.dp)).clickable(onClick = onText).padding(horizontal = 8.dp, vertical = 6.dp)) {
            Text(listOfNotNull(f.articleTitle, f.figure.number?.let { "fig. $it" }).joinToString(", "),
                style = MaterialTheme.typography.labelLarge, color = colors.primary)
            Text("  ·  Dans le texte ›", style = MaterialTheme.typography.labelLarge, color = colors.onSurfaceVariant)
        }
    }
}

/** One of his passages, the name marked, with the article (and the index's century) under it. */
@Composable
private fun Passage(m: Mention, century: String?, onClick: () -> Unit) {
    val colors = MaterialTheme.colorScheme
    HorizontalDivider(Modifier.padding(horizontal = 20.dp), color = colors.outlineVariant)
    Column(Modifier.fillMaxWidth().clickable(onClick = onClick).padding(horizontal = 20.dp, vertical = 10.dp)) {
        Text(
            buildAnnotatedString {
                if (m.part == 1) withStyle(SpanStyle(color = colors.onSurfaceVariant, fontWeight = FontWeight.SemiBold)) { append("Note. ") }
                val s = m.snippet; val a = m.hs.coerceIn(0, s.length); val e = m.he.coerceIn(a, s.length)
                appendWithCenturies(s.substring(0, a))
                withStyle(SpanStyle(color = colors.primary, fontWeight = FontWeight.SemiBold)) { append(s.substring(a, e)) }
                appendWithCenturies(s.substring(e))
            },
            fontFamily = Garamond, fontSize = 18.sp, lineHeight = 24.sp,
        )
        Text(
            buildAnnotatedString {
                withStyle(SpanStyle(color = colors.primary, fontWeight = FontWeight.Medium)) { append(m.articleTitle) }
                century?.let { append(" · "); appendWithCenturies(it) }
            },
            style = MaterialTheme.typography.labelLarge, color = colors.onSurfaceVariant, modifier = Modifier.padding(top = 4.dp),
        )
    }
}

private val CENTURY = Regex("\\b([XVI]+)(e|er)\\b")

/** "XIIIe siècle" as in the articles: the numeral in small capitals, the "e" raised. */
fun AnnotatedString.Builder.appendWithCenturies(text: String) {
    var i = 0
    for (m in CENTURY.findAll(text)) {
        append(text.substring(i, m.range.first))
        withStyle(SpanStyle(fontFeatureSettings = "smcp, c2sc")) { append(m.groupValues[1].lowercase()) }
        withStyle(SpanStyle(baselineShift = BaselineShift.Superscript, fontSize = TextUnit(0.68f, TextUnitType.Em))) { append(m.groupValues[2]) }
        i = m.range.last + 1
    }
    append(text.substring(i))
}
