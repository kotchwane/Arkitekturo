package io.github.kotchwane.arkitekturo

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.IntrinsicSize
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.lazy.LazyListScope
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material3.AssistChip
import androidx.compose.material3.Button
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.material3.TopAppBar
import androidx.compose.material3.TopAppBarDefaults
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.produceState
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.layout.Layout
import androidx.compose.ui.text.buildAnnotatedString
import androidx.compose.ui.text.font.FontStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlin.math.roundToInt

const val GENERIC_GROUP = "Une église"

/** "Toucher le dessin": his ideal cathedral with the parts of the church, to touch right here, then his drawings
 *  that carry names (by group, with a heading when there are several). */
fun LazyListScope.labelledFigures(
    figures: List<LabelledFigure>, map: PartsMap?, parts: List<PartEntry>, introOf: (Int) -> String?,
    onFigure: (LabelledFigure) -> Unit, onMap: () -> Unit, onPart: (PartEntry) -> Unit,
) {
    if (figures.isEmpty() && map == null) return
    item(key = "labelsTitle") {
        Column(Modifier.padding(start = 20.dp, end = 20.dp, top = 12.dp)) {
            Text("Toucher le dessin", fontFamily = Garamond, fontWeight = FontWeight.SemiBold, fontSize = 24.sp)
            TitleRule()
        }
    }
    if (map != null) item(key = "partsMap") { MapCard(map, parts, introOf, onMap, onPart) }
    val groups = figures.groupBy { it.group }
    val order = listOf(GENERIC_GROUP) + groups.keys.filter { it != GENERIC_GROUP }
    for (g in order) {
        val list = groups[g].orEmpty()
        if (list.isEmpty()) continue
        if (groups.size > 1) item(key = "group$g") {
            Text(
                g, fontFamily = Garamond, fontSize = 20.sp, color = MaterialTheme.colorScheme.onSurfaceVariant,
                modifier = Modifier.padding(start = 20.dp, end = 20.dp, top = 10.dp, bottom = 2.dp),
            )
        }
        list.chunked(2).forEach { row ->
            item(key = "labels${row.first().figure.id}") {
                // Both cards of a row as tall as the taller one.
                Row(Modifier.fillMaxWidth().height(IntrinsicSize.Min).padding(horizontal = 14.dp, vertical = 6.dp), horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                    row.forEach { lf -> LabelledCard(lf, Modifier.weight(1f).fillMaxHeight()) { onFigure(lf) } }
                    if (row.size == 1) Spacer(Modifier.weight(1f))
                }
            }
        }
    }
}

/** His ideal cathedral, full width, with its dots to touch right here: the name, the opening of its article and
 *  the way to that part. Touching the drawing elsewhere opens it full screen. The parts not seen on it follow. */
@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun MapCard(map: PartsMap, parts: List<PartEntry>, introOf: (Int) -> String?, onOpen: () -> Unit, onPart: (PartEntry) -> Unit) {
    val paper = LocalPaper.current
    var selected by rememberSaveable { mutableStateOf<Int?>(null) }
    val elsewhere = remember(map, parts) { parts.filter { p -> map.points.none { it.part.id == p.id } } }
    Column(
        Modifier.fillMaxWidth().padding(horizontal = 14.dp, vertical = 6.dp).clip(RoundedCornerShape(6.dp)).background(paper.paper)
            .border(1.dp, paper.rule, RoundedCornerShape(6.dp)).padding(10.dp),
    ) { OnPaper {
        Text(
            "L’église, partie par partie", fontFamily = Garamond, fontWeight = FontWeight.SemiBold, fontSize = 20.sp,
            color = paper.ink, modifier = Modifier.fillMaxWidth().padding(bottom = 6.dp), textAlign = TextAlign.Center,
        )
        BoxWithConstraints(Modifier.fillMaxWidth()) {
            val h = maxWidth * map.figure.height / map.figure.width
            Box(Modifier.size(maxWidth, h).clickable(onClick = onOpen)) {
                Drawing(map.figure.id, map.figure.width, map.figure.height, maxWidth = 900, modifier = Modifier.fillMaxSize())
                Dots(map.points.map { it.x to it.y }, selected, paper, selected?.let { map.points[it].part.name }) { selected = it }
            }
        }
        val sel = selected?.let { map.points.getOrNull(it) }
        if (sel == null) Text(
            "Toucher un point du dessin pour voir cette partie de l’église.",
            fontFamily = Garamond, fontSize = 16.sp, color = paper.ink.copy(alpha = 0.7f), textAlign = TextAlign.Center,
            modifier = Modifier.fillMaxWidth().padding(top = 8.dp),
        ) else Column(Modifier.padding(top = 10.dp)) {
            PanelRow(sel.part.name, "Voir") { onPart(sel.part) }
            sel.article?.let { IntroText(it, introOf, paper.ink) }
        }
        if (elsewhere.isNotEmpty()) {
            Text("Et aussi", fontFamily = Garamond, fontSize = 18.sp, color = paper.ink.copy(alpha = 0.7f), modifier = Modifier.padding(top = 10.dp))
            FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                elsewhere.forEach { p -> AssistChip(onClick = { onPart(p) }, label = { Text(p.name) }) }
            }
        }
    } }
}

/** The opening of an article, in his words, between French quotation marks. */
@Composable
private fun IntroText(article: Int, introOf: (Int) -> String?, color: androidx.compose.ui.graphics.Color) {
    val text by produceState<String?>(null, article) { value = withContext(Dispatchers.IO) { introOf(article) } }
    text?.let {
        Text(
            "«\u00A0$it\u00A0»", fontFamily = Garamond, fontSize = 17.sp, lineHeight = 22.sp, color = color.copy(alpha = 0.85f),
            modifier = Modifier.padding(top = 8.dp),
        )
    }
}

@Composable
private fun LabelledCard(lf: LabelledFigure, modifier: Modifier, onClick: () -> Unit) {
    val paper = LocalPaper.current
    Column(
        modifier.clip(RoundedCornerShape(6.dp)).background(paper.paper).border(1.dp, paper.rule, RoundedCornerShape(6.dp))
            .clickable(onClick = onClick).padding(8.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
    ) {
        Box(Modifier.fillMaxWidth().height(170.dp), contentAlignment = Alignment.Center) {
            Drawing(lf.figure.id, lf.figure.width, lf.figure.height, maxWidth = 480)
        }
        Text(
            buildAnnotatedString { appendWithCenturies(lf.title) }, fontFamily = Garamond, fontWeight = FontWeight.SemiBold, fontSize = 17.sp, lineHeight = 20.sp,
            color = paper.ink, textAlign = TextAlign.Center, modifier = Modifier.padding(top = 6.dp),
        )
        Text("${lf.labels.size} noms", fontSize = 12.sp, color = paper.ink.copy(alpha = 0.65f), textAlign = TextAlign.Center)
    }
}

private fun figureSource(lf: LabelledFigure) = lf.articleTitle + (lf.figure.number?.let { ", fig. $it" } ?: "")

/** Dots on a drawing (points as fractions of it); the selected one shows [name] in a pill just above it. */
@Composable
private fun Dots(points: List<Pair<Float, Float>>, selected: Int?, paper: Paper, name: String? = null, onSelect: (Int?) -> Unit) {
    Layout(content = {
        points.forEachIndexed { i, _ ->
            if (i == selected && name != null) Text(
                name, fontSize = 14.sp, fontWeight = FontWeight.Medium, color = paper.paper,
                modifier = Modifier.clip(RoundedCornerShape(50)).background(paper.accent)
                    .clickable { onSelect(null) }.padding(horizontal = 10.dp, vertical = 4.dp),
            ) else Box(
                Modifier.size(40.dp).clip(CircleShape).clickable { onSelect(i) },
                contentAlignment = Alignment.Center,
            ) {
                Box(Modifier.size(18.dp).clip(CircleShape).background(paper.paper).border(2.dp, paper.accent, CircleShape)) {
                    Box(Modifier.size(8.dp).align(Alignment.Center).clip(CircleShape).background(paper.accent))
                }
            }
        }
    }, modifier = Modifier.fillMaxSize()) { measurables, constraints ->
        val placeables = measurables.map { it.measure(constraints.copy(minWidth = 0, minHeight = 0)) }
        layout(constraints.maxWidth, constraints.maxHeight) {
            placeables.forEachIndexed { i, p ->
                val (fx, fy) = points[i]
                val x = (fx * constraints.maxWidth - p.width / 2f).roundToInt().coerceIn(0, constraints.maxWidth - p.width)
                // The name of the touched point sits just above it, so as not to hide it.
                val above = if (i == selected) p.height * 0.9f else 0f
                val y = (fy * constraints.maxHeight - p.height / 2f - above).roundToInt().coerceIn(0, constraints.maxHeight - p.height)
                p.place(x, y, zIndex = if (i == selected) 1f else 0f)  // the name over the other dots
            }
        }
    }
}

/** A drawing with dots to touch, full width, under its title; [below] goes under the drawing, [panel] at the
 *  bottom once a dot is touched. */
@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun TouchScreen(
    barTitle: String, title: String, figure: Block.Figure, points: List<Pair<Float, Float>>, names: List<String>,
    selected: Int?, onSelect: (Int?) -> Unit, onBack: () -> Unit,
    hint: String = "Toucher un point du dessin pour en voir le nom, puis lire ce qu’en dit Viollet-le-Duc.",
    actions: @Composable () -> Unit = {}, below: @Composable () -> Unit = {}, subtitle: String? = null, panel: @Composable (Int) -> Unit,
) {
    val paper = LocalPaper.current
    Column(Modifier.fillMaxSize().background(paper.screen)) {
        TopAppBar(
            title = { Text(barTitle, fontFamily = Garamond, fontSize = 20.sp, maxLines = 1, overflow = TextOverflow.Ellipsis, color = paper.onScreen) },
            navigationIcon = { IconButton(onClick = onBack) { Icon(Icons.AutoMirrored.Filled.ArrowBack, contentDescription = "Retour", tint = paper.onScreen) } },
            actions = { actions(); HomeButton(tint = paper.onScreen) },
            colors = TopAppBarDefaults.topAppBarColors(containerColor = paper.screen),
        )
        Column(Modifier.weight(1f).fillMaxWidth().verticalScroll(rememberScrollState()).padding(bottom = 16.dp)) {
            Text(
                buildAnnotatedString { appendWithCenturies(title) }, fontFamily = Garamond, fontWeight = FontWeight.SemiBold, fontSize = 22.sp, lineHeight = 26.sp, color = paper.onScreen,
                modifier = Modifier.padding(start = 20.dp, end = 20.dp, bottom = if (subtitle == null) 6.dp else 0.dp),
            )
            // where it is: "Cathédrale Notre-Dame de Paris"
            subtitle?.let {
                Text(it, fontFamily = Garamond, fontStyle = FontStyle.Italic, fontSize = 18.sp, color = paper.onScreen.copy(alpha = 0.75f),
                    modifier = Modifier.padding(start = 20.dp, end = 20.dp, bottom = 6.dp))
            }
            // Framed in the dark theme: a margin, then the paper.
            val frame = if (paper.framed) Modifier.padding(horizontal = 12.dp, vertical = 4.dp).clip(RoundedCornerShape(4.dp)).background(paper.paper).padding(6.dp) else Modifier
            BoxWithConstraints(Modifier.fillMaxWidth().then(frame)) {
                val w = maxWidth
                val h = w * figure.height / figure.width
                Box(Modifier.size(w, h)) {
                    Drawing(figure.id, figure.width, figure.height, maxWidth = 1400, modifier = Modifier.fillMaxSize())
                    Dots(points, selected, paper, selected?.let { names[it] }, onSelect)
                }
            }
            below()
        }
        Column(Modifier.fillMaxWidth().background(MaterialTheme.colorScheme.surfaceVariant).navigationBarsPadding().padding(horizontal = 20.dp, vertical = 12.dp)) {
            if (selected == null) Text(
                hint,
                fontFamily = Garamond, fontSize = 17.sp, color = MaterialTheme.colorScheme.onSurfaceVariant,
            ) else panel(selected)
        }
    }
}

@Composable
private fun PanelRow(name: String, button: String, onClick: () -> Unit) {
    val paper = LocalPaper.current
    Row(verticalAlignment = Alignment.CenterVertically) {
        Box(Modifier.size(10.dp).clip(CircleShape).background(MaterialTheme.colorScheme.primary))
        Text(name, fontFamily = Garamond, fontWeight = FontWeight.SemiBold, fontSize = 22.sp, lineHeight = 25.sp,
            modifier = Modifier.padding(start = 10.dp, end = 8.dp).weight(1f))
        Button(onClick = onClick) { Text(button, maxLines = 1, overflow = TextOverflow.Ellipsis) }
    }
}

/** The drawing with its names; touching one shows it, with the way to its article. */
@Composable
fun LabelScreen(lf: LabelledFigure, introOf: (Int) -> String?, onBack: () -> Unit, onArticle: (Int) -> Unit) {
    val paper = LocalPaper.current
    var selected by rememberSaveable(lf.figure.id) { mutableStateOf<Int?>(null) }
    TouchScreen(
        figureSource(lf), lf.title, lf.figure, lf.labels.map { it.x to it.y }, lf.labels.map { it.name }, selected, { selected = it }, onBack,
        actions = { IconButton(onClick = { onArticle(lf.article) }) { Text("Lire", color = MaterialTheme.colorScheme.primary) } }, subtitle = lf.where,
    ) { i ->
        val l = lf.labels[i]
        PanelRow(l.name, "Lire « ${l.articleTitle} »") { onArticle(l.article) }
        IntroText(l.article, introOf, MaterialTheme.colorScheme.onSurfaceVariant)
    }
}

/** His ideal cathedral with the parts of the church; touching one opens that part. The parts not seen on it
 *  are listed under it. */
@OptIn(ExperimentalLayoutApi::class)
@Composable
fun PartsMapScreen(map: PartsMap, parts: List<PartEntry>, introOf: (Int) -> String?, onBack: () -> Unit, onPart: (PartEntry) -> Unit) {
    var selected by rememberSaveable { mutableStateOf<Int?>(null) }
    val elsewhere = remember(map, parts) { parts.filter { p -> map.points.none { it.part.id == p.id } } }
    TouchScreen(
        "Cathédrale, fig. ${map.figure.number}", "L’église, partie par partie", map.figure, map.points.map { it.x to it.y },
        map.points.map { it.part.name }, selected, { selected = it }, onBack,
        hint = "Toucher un point du dessin pour voir cette partie de l’église et ce qu’il en dit.",
        below = {
            if (elsewhere.isNotEmpty()) Column(Modifier.padding(horizontal = 20.dp, vertical = 12.dp)) {
                Text("Et aussi", fontFamily = Garamond, fontSize = 20.sp, color = MaterialTheme.colorScheme.onSurfaceVariant)
                FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    elsewhere.forEach { p -> AssistChip(onClick = { onPart(p) }, label = { Text(p.name) }) }
                }
            }
        },
    ) { i ->
        val pt = map.points[i]
        PanelRow(pt.part.name, "Voir") { onPart(pt.part) }
        pt.article?.let { IntroText(it, introOf, MaterialTheme.colorScheme.onSurfaceVariant) }
    }
}
