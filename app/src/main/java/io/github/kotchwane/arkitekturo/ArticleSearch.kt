package io.github.kotchwane.arkitekturo

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.filled.KeyboardArrowDown
import androidx.compose.material.icons.filled.KeyboardArrowUp
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.ModalBottomSheet
import androidx.compose.material3.Text
import androidx.compose.material3.rememberModalBottomSheetState
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.focus.FocusRequester
import androidx.compose.ui.focus.focusRequester
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.ui.text.AnnotatedString
import androidx.compose.ui.text.SpanStyle
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.buildAnnotatedString
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.withStyle
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import java.text.Normalizer

/** A place in the article where the word searched for is: in a block of the text (part 0) or a note (part 1),
 *  [start]..[end] in that block's text as shown. */
data class Found(val part: Int, val index: Int, val start: Int, val end: Int)

/** The article's text folded for searching (lower case, no accents: « Chapelle » finds « chapelles », « eglise »
 *  finds « église »), with each folded character's place in the text as shown, to put the matches back on it. */
class ArticleIndex(article: Article) {
    private class Part(val part: Int, val index: Int, val folded: String, val at: IntArray, val text: String, val note: BooleanArray)
    private val parts: List<Part>
    /** where each block starts, as a share of the article (figures count as a short paragraph): for the strip */
    val position: Map<Pair<Int, Int>, Float>

    init {
        val ps = mutableListOf<Part>()
        val weights = ArrayList<Pair<Pair<Int, Int>, Int>>()
        article.blocks.forEachIndexed { i, b ->
            val spans = when (b) { is Block.Paragraph -> b.spans; is Block.Heading -> b.spans; else -> null }
            if (spans != null) { ps += part(0, i, spans); weights += (0 to i) to ps.last().text.length }
            else weights += (0 to i) to 500
        }
        article.notes.forEachIndexed { i, n -> ps += part(1, i, n); weights += (1 to i) to ps.last().text.length }
        parts = ps
        val total = weights.sumOf { it.second }.coerceAtLeast(1).toFloat()
        var acc = 0
        position = weights.associate { (k, w) -> (k to acc / total).also { acc += w } }
    }

    private fun part(p: Int, i: Int, spans: List<Span>): Part {
        val text = spans.joinToString("") { it.text }
        // footnote calls ("nef¹³"): neither searched nor shown in the list
        val note = BooleanArray(text.length); var k0 = 0
        for (sp in spans) { if (sp.note != null) for (k in k0 until k0 + sp.text.length) note[k] = true; k0 += sp.text.length }
        val f = StringBuilder(); val at = ArrayList<Int>(text.length)
        text.forEachIndexed { k, c -> if (!note[k]) fold(c).forEach { f.append(it); at += k } }
        return Part(p, i, f.toString(), at.toIntArray(), text, note)
    }

    fun find(query: String): List<Found> {
        val q = query.trim().map { fold(it) }.joinToString("")
        if (q.length < 2) return emptyList()
        val out = ArrayList<Found>()
        for (p in parts) {
            var k = p.folded.indexOf(q)
            while (k >= 0) {
                out += Found(p.part, p.index, p.at[k], p.at[k + q.length - 1] + 1)
                k = p.folded.indexOf(q, k + q.length)
            }
        }
        return out
    }

    /** The words around a match, for the list. */
    fun around(f: Found): AnnotatedString {
        val pt = parts.first { it.part == f.part && it.index == f.index }
        val t = pt.text
        fun clean(a: Int, b: Int) = buildString { for (k in a until b) if (!pt.note[k]) append(t[k]) }
        var a = (f.start - 70).coerceAtLeast(0); var b = (f.end + 70).coerceAtMost(t.length)
        if (a > 0) a = t.indexOf(' ', a).let { if (it in 0 until f.start) it + 1 else a }
        if (b < t.length) b = t.lastIndexOf(' ', b).let { if (it >= f.end) it else b }
        return buildAnnotatedString {
            if (a > 0) append("…")
            append(clean(a, f.start))
            withStyle(SpanStyle(background = Color(0xFFF2DDA4))) { append(clean(f.start, f.end)) }
            append(clean(f.end, b))
            if (b < t.length) append("…")
        }
    }

    companion object {
        private val cache = HashMap<Char, String>()
        fun fold(c: Char): String = cache.getOrPut(c) {
            Normalizer.normalize(c.lowercase(), Normalizer.Form.NFD).replace(Regex("\\p{Mn}+"), "")
                .replace("œ", "oe").replace("æ", "ae").replace("’", "'").ifEmpty { c.toString() }
        }
    }
}

/** The matches in one block's text: all lightly, the current one strongly. */
fun withFound(text: AnnotatedString, found: List<Found>, current: Found?, strong: Color, onStrong: Color): AnnotatedString {
    if (found.isEmpty()) return text
    return buildAnnotatedString {
        append(text)
        for (f in found) {
            if (f.start < 0 || f.end > length) continue
            addStyle(if (f == current) SpanStyle(background = strong, color = onStrong) else SpanStyle(background = Color(0xFFF2DDA4)), f.start, f.end)
        }
    }
}

/** The bar that takes the place of the title while searching: the word, "3 / 153" (touched: the list of all),
 *  previous and next. */
@Composable
fun SearchBar(
    query: String, onQuery: (String) -> Unit, count: Int, current: Int,
    onClose: () -> Unit, onPrevious: () -> Unit, onNext: () -> Unit, onList: () -> Unit,
) {
    val colors = MaterialTheme.colorScheme
    val focus = remember { FocusRequester() }
    LaunchedEffect(Unit) { focus.requestFocus() }
    Row(
        Modifier.fillMaxWidth().background(colors.surfaceVariant).statusBarsPadding().heightIn(min = 64.dp).padding(start = 4.dp, end = 6.dp),
        verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(2.dp),
    ) {
        IconButton(onClick = onClose) { Icon(Icons.AutoMirrored.Filled.ArrowBack, contentDescription = "Fermer la recherche") }
        Box(
            Modifier.weight(1f).height(42.dp).clip(RoundedCornerShape(21.dp)).background(colors.background)
                .padding(horizontal = 14.dp),
            contentAlignment = Alignment.CenterStart,
        ) {
            if (query.isEmpty()) Text("Chercher dans l’article", style = MaterialTheme.typography.bodyLarge, color = colors.onSurfaceVariant)
            BasicTextField(
                query, onQuery, singleLine = true, modifier = Modifier.fillMaxWidth().focusRequester(focus),
                textStyle = MaterialTheme.typography.bodyLarge.copy(color = colors.onBackground),
                cursorBrush = SolidColor(colors.primary),
                keyboardOptions = KeyboardOptions(imeAction = ImeAction.Search),
                keyboardActions = KeyboardActions(onSearch = { onNext() }),
            )
        }
        if (query.trim().length >= 2) {
            Text(
                if (count == 0) "0" else "${current + 1} / $count",
                style = MaterialTheme.typography.labelLarge, color = if (count == 0) colors.onSurfaceVariant else colors.onSecondaryContainer,
                modifier = Modifier.clip(RoundedCornerShape(16.dp)).then(if (count > 0) Modifier.background(colors.secondaryContainer).clickable(onClick = onList) else Modifier)
                    .padding(horizontal = 10.dp, vertical = 7.dp),
            )
            IconButton(onClick = onPrevious, enabled = count > 0) { Icon(Icons.Filled.KeyboardArrowUp, contentDescription = "Précédent") }
            IconButton(onClick = onNext, enabled = count > 0) { Icon(Icons.Filled.KeyboardArrowDown, contentDescription = "Suivant") }
        }
    }
}

/** Along the right edge: where the matches are in the article, the current one darker. */
@Composable
fun FoundStrip(found: List<Found>, current: Int, position: Map<Pair<Int, Int>, Float>, modifier: Modifier = Modifier) {
    val colors = MaterialTheme.colorScheme
    Canvas(modifier.width(6.dp).fillMaxHeight().padding(vertical = 6.dp)) {
        drawRoundRect(colors.outlineVariant.copy(alpha = 0.6f), cornerRadius = androidx.compose.ui.geometry.CornerRadius(3.dp.toPx()))
        val h = 2.5.dp.toPx()
        found.forEachIndexed { i, f ->
            if (i == current) return@forEachIndexed
            val y = (position[f.part to f.index] ?: 0f) * (size.height - h)
            drawRect(Color(0xFFC9A24A), Offset(0f, y), Size(size.width, h))
        }
        found.getOrNull(current)?.let { f -> drawRect(colors.primary, Offset(0f, (position[f.part to f.index] ?: 0f) * (size.height - h) - 1.dp.toPx()), Size(size.width, h + 2.dp.toPx())) }
    }
}

/** All the passages, each with the drawing just before it (or its note's number); touched, the text opens there. */
@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun FoundSheet(article: Article, index: ArticleIndex, found: List<Found>, current: Int, onPick: (Int) -> Unit, onDismiss: () -> Unit) {
    val colors = MaterialTheme.colorScheme
    val near = remember(article) {
        var last: String? = null
        article.blocks.map { b -> if (b is Block.Figure) b.number?.let { last = it }; last }
    }
    ModalBottomSheet(onDismissRequest = onDismiss, sheetState = rememberModalBottomSheetState(skipPartiallyExpanded = true), containerColor = colors.background) {
        Text(
            if (found.size == 1) "1 passage" else "${found.size} passages", style = MaterialTheme.typography.labelLarge, color = colors.onSurfaceVariant,
            modifier = Modifier.padding(horizontal = 24.dp, vertical = 4.dp),
        )
        LazyColumn(Modifier.fillMaxWidth().navigationBarsPadding(), state = androidx.compose.foundation.lazy.rememberLazyListState((current - 1).coerceAtLeast(0))) {
            itemsIndexed(found) { i, f ->
                Column(Modifier.fillMaxWidth().clickable { onPick(i) }.background(if (i == current) colors.secondaryContainer.copy(alpha = 0.5f) else Color.Transparent).padding(horizontal = 24.dp, vertical = 10.dp)) {
                    Text(
                        if (f.part == 1) "Note ${f.index + 1}" else near.getOrNull(f.index)?.let { "Près de la fig. $it" } ?: "Début de l’article",
                        style = MaterialTheme.typography.labelMedium, color = colors.primary,
                    )
                    Text(index.around(f), style = TextStyle(fontFamily = Garamond, fontSize = 18.sp, lineHeight = 25.sp, color = colors.onBackground))
                }
                HorizontalDivider(Modifier.padding(horizontal = 24.dp), color = colors.outlineVariant)
            }
        }
    }
}
