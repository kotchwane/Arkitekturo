package io.github.kotchwane.arkitekturo

import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.ui.input.pointer.pointerInput
import androidx.activity.compose.BackHandler
import androidx.compose.material.icons.filled.Search
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.gestures.animateScrollBy
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.withFrameNanos
import androidx.compose.ui.text.TextLayoutResult
import kotlinx.coroutines.delay
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.verticalScroll
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.automirrored.filled.KeyboardArrowLeft
import androidx.compose.material.icons.automirrored.filled.KeyboardArrowRight
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.ModalBottomSheet
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TopAppBar
import androidx.compose.material3.TopAppBarDefaults
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import kotlinx.coroutines.launch
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.drawWithContent
import androidx.compose.ui.layout.onPlaced
import androidx.compose.ui.layout.positionInParent
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.text.AnnotatedString
import androidx.compose.ui.text.LinkAnnotation
import androidx.compose.ui.text.SpanStyle
import androidx.compose.ui.text.TextLinkStyles
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.buildAnnotatedString
import androidx.compose.ui.text.font.FontStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.BaselineShift
import androidx.compose.ui.text.style.Hyphens
import androidx.compose.ui.text.style.LineBreak
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextDecoration
import androidx.compose.ui.text.withLink
import androidx.compose.ui.text.withStyle
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.em
import androidx.compose.ui.unit.sp

/** The articles' text, in the font chosen in Réglages (read in composition, so a change redraws it). */
private val Reading: TextStyle get() = TextStyle(
    fontFamily = Appearance.readingFont, fontSize = 19.sp, lineHeight = 28.sp,
    hyphens = Hyphens.Auto, lineBreak = LineBreak.Paragraph, textAlign = TextAlign.Start,
)

/** A passage to show when the article opens: a place named in block [index] (part 0) or note [index] (part 1);
 *  or the drawing whose id is [index] (part 2). */
/** [letter]: reached from a letter on a drawing, marked like one (see goTo), not highlighted for good. */
data class Focus(val part: Int, val index: Int, val start: Int, val end: Int, val letter: Boolean = false)

/** One article: the text with its drawings, the notes, the cited articles, and the neighbours in the alphabet.
 *  Place names are tappable; [focus], if any, is scrolled to and highlighted. */
@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun ArticleScreen(
    article: Article,
    places: List<TextMention>,
    focus: Focus?,
    onBack: () -> Unit,
    onOpen: (Int) -> Unit,
    onFigure: (Int) -> Unit,
    onGallery: () -> Unit,
    onPlace: (Int) -> Unit,
) {
    var note by remember(article.id) { mutableStateOf(if (focus?.part == 1) focus.index + 1 else null) }
    // In Esperanto, for reviewing the translation: a long press on a sentence shows his French
    var french by remember(article) { mutableStateOf<String?>(null) }
    // His Latin and Old French quotes, translated (ours, not his): a "trad." mark after each, a tap shows it
    val eo = article.original != null
    val context = androidx.compose.ui.platform.LocalContext.current
    val uri = androidx.compose.ui.platform.LocalUriHandler.current
    val quotes = remember(article.id) { Quotes.of(context, article.id) }
    val blockMarks = remember(article, quotes) {
        article.blocks.withIndex().mapNotNull { (i, b) -> (b as? Block.Paragraph)?.let { p -> QuoteMarks.of(p.spans, quotes.filter { !it.note && it.index == i }, eo)?.let { i to it } } }.toMap()
    }
    val noteMarks = remember(article, quotes) {
        article.notes.withIndex().mapNotNull { (i, n) -> QuoteMarks.of(n, quotes.filter { it.note && it.index == i }, eo)?.let { i to it } }.toMap()
    }
    fun shownB(i: Int, o: Int) = blockMarks[i]?.shown(o) ?: o
    var quote by remember(article.id) { mutableStateOf<Added?>(null) }
    fun longPress(layout: () -> TextLayoutResult?, find: (Int) -> String?): Modifier = if (article.original == null) Modifier
        else Modifier.pointerInput(layout) {
            detectTapGestures(onLongPress = { p -> layout()?.let { find(it.getOffsetForPosition(p)) }?.let { french = it } })
        }
    // A letter touched in the text ("en L"): its drawing and the letter; "" for a call to a drawing ("fig. 3")
    // (kept when "Dessin entier" opens the viewer, so that back comes back to it)
    var letterFig by rememberSaveable(article.id) { mutableStateOf<Int?>(null) }
    var letterText by rememberSaveable(article.id) { mutableStateOf("") }
    val onLetter: (Int, String) -> Unit = { f, l -> letterFig = f; letterText = l }
    // where the text first names each letter of each drawing: touching it on a drawing goes there
    val mentions = remember(article) { letterMentions(article.blocks) }
    val layouts = remember(article.id) { HashMap<Int, TextLayoutResult>() }
    // the notes, all in one item: each one's layout and its top in that item, to go to a line in them
    val noteLayouts = remember(article.id) { HashMap<Int, TextLayoutResult>() }
    val noteTops = remember(article.id) { HashMap<Int, Float>() }
    var flash by remember(article.id) { mutableStateOf<LetterAt?>(null) }
    // how strongly it is marked: full, then fading out (the letter filled with the accent, its line tinted);
    // and a ring closing in on it once, as the rings on the drawings, so that the eye finds it
    val flashA = remember(article.id) { androidx.compose.animation.core.Animatable(0f) }
    val ringA = remember(article.id) { androidx.compose.animation.core.Animatable(1f) }
    val figBlock = remember(article, focus) { if (focus?.part == 2) article.blocks.indexOfFirst { it is Block.Figure && it.id == focus.index } else -1 }
    // a note to show: its call in the text, under the sheet that opens on it
    val noteCall = remember(article, focus) {
        if (focus?.part != 1) -1 else article.blocks.indexOfFirst { b -> b is Block.Paragraph && b.spans.any { it.note == focus.index + 1 } }
    }
    val listState = rememberLazyListState(initialFirstVisibleItemIndex = when {
        focus?.part == 0 -> focus.index + 1
        figBlock >= 0 -> figBlock + 1
        noteCall >= 0 -> noteCall + 1
        else -> 0
    })
    val placesByBlock = remember(places) { places.filter { it.part == 0 }.groupBy { it.index } }
    val placesByNote = remember(places) { places.filter { it.part == 1 }.groupBy { it.index } }
    fun hl(part: Int, i: Int) = focus?.takeIf { !it.letter && it.part == part && it.index == i }?.let { it.start until it.end }
    val colors = MaterialTheme.colorScheme
    val paper = LocalPaper.current
    val figures = article.figures
    val scope = rememberCoroutineScope()
    val density = LocalDensity.current
    // The line of a passage, a third down the screen, briefly marked.
    fun goTo(m: LetterAt, mark: Boolean = true) = scope.launch {
        if (listState.layoutInfo.visibleItemsInfo.none { it.index == m.block + 1 }) listState.scrollToItem(m.block + 1)
        withFrameNanos { }
        val item = listState.layoutInfo.visibleItemsInfo.firstOrNull { it.index == m.block + 1 }
        val lay = layouts[m.block]
        if (item != null && lay != null) {
            val line = lay.getLineTop(lay.getLineForOffset(shownB(m.block, m.start).coerceIn(0, lay.layoutInput.text.length)))
            listState.animateScrollBy(item.offset + line + with(density) { 7.dp.toPx() } - listState.layoutInfo.viewportSize.height / 3f)
        }
        if (mark) {
            flash = m; flashA.snapTo(1f)
            ringA.snapTo(0f); ringA.animateTo(1f, androidx.compose.animation.core.tween(650, easing = androidx.compose.animation.core.FastOutSlowInEasing))
            delay(1800)
            if (flash == m) { flashA.animateTo(0f, androidx.compose.animation.core.tween(800)); if (flash == m) flash = null }
        }
    }
    val toText: (Int, String) -> Unit = { f, l -> mentions[f to l]?.let { goTo(it) } }
    // where the text calls each note (its first call): its number at the foot of the page goes back there
    val noteCalls = remember(article) {
        buildMap {
            article.blocks.forEachIndexed { i, b ->
                if (b !is Block.Paragraph) return@forEachIndexed
                var at = 0
                for (sp in b.spans) { if (sp.note != null && sp.note !in this) put(sp.note, LetterAt(i, at, at + sp.text.length)); at += sp.text.length }
            }
        }
    }
    // From a letter on a drawing to the text, back returns to the drawing: where the list was, and the sheet if the
    // letter was touched in it ("index,offset,figure,letter"; figure -1: the drawing in the article)
    var comeBack by rememberSaveable(article.id) { mutableStateOf<String?>(null) }
    fun fromDrawing(sheetFig: Int?, sheetLetter: String, f: Int, l: String) {
        if (mentions[f to l] == null) return
        comeBack = "${listState.firstVisibleItemIndex},${listState.firstVisibleItemScrollOffset},${sheetFig ?: -1},$sheetLetter"
        toText(f, l)
    }
    val back: () -> Unit = {
        val c = comeBack?.split(",", limit = 4)
        if (c == null) onBack() else {
            comeBack = null
            scope.launch { listState.scrollToItem(c[0].toInt(), c[1].toInt()) }
            c[2].toInt().takeIf { it >= 0 }?.let { letterFig = it; letterText = c[3] }
        }
    }
    BackHandler(enabled = comeBack != null) { back() }
    // from a note's number to its call, back returns to the notes
    fun toCall(n: Int) {
        val m = noteCalls[n] ?: return
        comeBack = "${listState.firstVisibleItemIndex},${listState.firstVisibleItemScrollOffset},-1,"
        goTo(m)
    }
    // Searching in the article: the word, its matches, the one shown; the list of all of them.
    var searching by rememberSaveable(article.id) { mutableStateOf(false) }
    var query by rememberSaveable(article.id) { mutableStateOf("") }
    var cur by rememberSaveable(article.id) { mutableStateOf(0) }
    var foundList by remember(article.id) { mutableStateOf(false) }
    val index = remember(article) { lazy { ArticleIndex(article) } }
    val found = remember(article, query, searching) { if (searching) index.value.find(query) else emptyList() }
    val foundIn = remember(found) { found.groupBy { it.part to it.index } }
    fun show(i: Int) {
        val f = found.getOrNull(i) ?: return
        if (f.part == 0) goTo(LetterAt(f.index, f.start, f.end), mark = false)
        else scope.launch {
            // down to the note's line, a third down the screen (to the top of the notes, the match could be a screen
            // or two further down)
            val at = article.blocks.size + 1
            if (listState.layoutInfo.visibleItemsInfo.none { it.index == at }) listState.scrollToItem(at)
            withFrameNanos { }
            val item = listState.layoutInfo.visibleItemsInfo.firstOrNull { it.index == at }
            val lay = noteLayouts[f.index]; val top = noteTops[f.index]
            if (item != null && lay != null && top != null) {
                val o = ("${f.index + 1}. ".length + (noteMarks[f.index]?.shown(f.start) ?: f.start)).coerceIn(0, lay.layoutInput.text.length)
                listState.animateScrollBy(item.offset + top + lay.getLineTop(lay.getLineForOffset(o)) - listState.layoutInfo.viewportSize.height / 3f)
            }
        }
    }
    // a new word: the first match from where the reader is
    LaunchedEffect(found) {
        if (found.isEmpty()) return@LaunchedEffect
        val from = listState.firstVisibleItemIndex - 1
        cur = found.indexOfFirst { it.part == 1 || it.index >= from }.coerceAtLeast(0)
        show(cur)
    }
    BackHandler(enabled = searching) { searching = false; foundList = false }
    // A passage to show when the article opens: down to its line, once.
    var focused by rememberSaveable(article.id) { mutableStateOf(false) }
    LaunchedEffect(article.id) {
        if (!focused && focus?.part == 0 && (focus.start > 0 || focus.letter)) goTo(LetterAt(focus.index, focus.start, focus.end), mark = focus.letter)
        focused = true
    }
    Column(Modifier.fillMaxSize().background(colors.background)) {
        if (searching) SearchBar(
            query, { query = it }, found.size, cur.coerceAtMost((found.size - 1).coerceAtLeast(0)),
            onClose = { searching = false; foundList = false },
            onPrevious = { if (found.isNotEmpty()) { cur = (cur - 1 + found.size) % found.size; show(cur) } },
            onNext = { if (found.isNotEmpty()) { cur = (cur + 1) % found.size; show(cur) } },
            onList = { foundList = true },
        ) else TopAppBar(
            title = {
                // The title appears in the bar once the big one has scrolled away; tapping it goes back to the top.
                if (listState.firstVisibleItemIndex > 0) Text(
                    article.title, fontFamily = Garamond, fontSize = 22.sp, maxLines = 1, overflow = androidx.compose.ui.text.style.TextOverflow.Ellipsis,
                    modifier = Modifier.clickable { scope.launch { listState.animateScrollToItem(0) } },
                )
            },
            navigationIcon = { IconButton(onClick = back) { Icon(Icons.AutoMirrored.Filled.ArrowBack, contentDescription = tr("Retour")) } },
            actions = {
                IconButton(onClick = { searching = true }) { Icon(Icons.Filled.Search, contentDescription = tr("Chercher dans l’article")) }
                // The drawings, from anywhere in a long article.
                if (figures.isNotEmpty() && listState.firstVisibleItemIndex > 0) TextButton(onClick = onGallery) {
                    Text(count(figures.size, "1 dessin", "%d dessins"))
                }
                SettingsButton()
                HomeButton()
            },
            colors = TopAppBarDefaults.topAppBarColors(containerColor = colors.background),
        )
        val current = found.getOrNull(cur)
        Box(Modifier.fillMaxSize()) {
        LazyColumn(Modifier.fillMaxSize(), state = listState, contentPadding = PaddingValues(bottom = 32.dp)) {
            item(key = "title") {
                Column(Modifier.padding(horizontal = 20.dp).padding(bottom = 12.dp)) {
                    Text(article.title.uppercase(), fontFamily = Garamond, fontWeight = FontWeight.Bold, fontSize = 30.sp, letterSpacing = 0.06.em, lineHeight = 34.sp)
                    Spacer(Modifier.height(4.dp))
                    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                        Text(tr("Tome %s", roman(article.volume)), style = MaterialTheme.typography.labelLarge, color = colors.onSurfaceVariant)
                        if (figures.isNotEmpty()) TextButton(onClick = onGallery) {
                            Text(count(figures.size, "1 dessin", "%d dessins"))
                        }
                    }
                    if (article.sourceUrl != null) {
                        Text(tr("En bref"), style = MaterialTheme.typography.titleSmall, color = colors.onSurfaceVariant, modifier = Modifier.padding(top = 10.dp))
                        Text(
                            tr("Article original en français") + " ›", fontFamily = Garamond, fontSize = 17.sp, color = colors.primary,
                            modifier = Modifier.padding(top = 6.dp).clip(RoundedCornerShape(4.dp))
                                .clickable { runCatching { uri.openUri(article.sourceUrl) } }.padding(vertical = 4.dp),
                        )
                        article.translationUrl?.let { url ->
                            Text(
                                tr("Traduction anglaise sur Wikisource") + " ›", fontFamily = Garamond, fontSize = 17.sp, color = colors.primary,
                                modifier = Modifier.padding(top = 6.dp).clip(RoundedCornerShape(4.dp))
                                    .clickable { runCatching { uri.openUri(url) } }.padding(vertical = 4.dp),
                            )
                        }
                    }
                }
            }
            itemsIndexed(article.blocks, key = { i, _ -> i }) { i, block ->
                when (block) {
                    is Block.Paragraph -> Text(
                        withFound(spansToText(block.spans, colors.primary, onOpen, placesByBlock[i].orEmpty(), onPlace, hl(0, i), onLetter, paper.letterText,
                            flash = flash?.takeIf { it.block == i }?.let { it.start until it.end }, flashAlpha = flashA.value, onFlash = colors.onPrimary) { note = it },
                            foundIn[0 to i].orEmpty(), current, colors.primary, colors.onPrimary).let { t -> blockMarks[i]?.insert(t, colors.primary) { quote = it } ?: t },
                        onTextLayout = { layouts[i] = it },
                        style = Reading.copy(
                            textAlign = when (block.align) { 'c' -> TextAlign.Center; 'r' -> TextAlign.End; else -> TextAlign.Start },
                            fontStyle = if (block.verse) FontStyle.Italic else FontStyle.Normal,
                        ),
                        modifier = Modifier.padding(horizontal = 20.dp, vertical = 7.dp).then(
                            flash?.takeIf { it.block == i }?.let { m -> Modifier.drawWithContent { letterMark(layouts[i], LetterAt(m.block, shownB(i, m.start), shownB(i, m.end - 1) + 1), flashA.value, ringA.value, colors.primary); drawContent() } } ?: Modifier)
                            .then(longPress({ layouts[i] }) { article.original?.at(blockMarks[i]?.original(it) ?: it, block = i) }),
                    )
                    is Block.Heading -> Text(
                        withFound(spansToText(block.spans, colors.primary, onOpen, placesByBlock[i].orEmpty(), onPlace, hl(0, i), onLetter, paper.letterText) { note = it },
                            foundIn[0 to i].orEmpty(), current, colors.primary, colors.onPrimary),
                        style = Reading.copy(fontSize = 23.sp, lineHeight = 30.sp, fontWeight = FontWeight.SemiBold, textAlign = TextAlign.Start),
                        modifier = Modifier.padding(start = 20.dp, end = 20.dp, top = 18.dp, bottom = 4.dp),
                    )
                    is Block.Figure -> FigureCard(block, article.letters[block.id].orEmpty(), paper, marked = i == figBlock,
                        onLetter = { fromDrawing(null, "", block.id, it) }, tappable = { (block.id to it) in mentions }) { onFigure(block.id) }
                    Block.Rule -> HorizontalDivider(Modifier.padding(horizontal = 80.dp, vertical = 16.dp), color = colors.outlineVariant)
                }
            }
            if (article.notes.isNotEmpty()) item(key = "notes") {
                Column(Modifier.padding(horizontal = 20.dp, vertical = 16.dp)) {
                    HorizontalDivider(Modifier.padding(bottom = 12.dp).widthIn(max = 120.dp), color = colors.outline)
                    article.notes.forEachIndexed { i, n ->
                        Text(
                            buildAnnotatedString {
                                // the number, a link back to where the text calls the note (when it does)
                                if (noteCalls.containsKey(i + 1)) withLink(LinkAnnotation.Clickable("c${i + 1}", TextLinkStyles(SpanStyle(color = colors.primary, fontWeight = FontWeight.SemiBold))) { toCall(i + 1) }) { append("${i + 1}.") }
                                else withStyle(SpanStyle(fontWeight = FontWeight.SemiBold)) { append("${i + 1}.") }
                                append(" ")
                                append(withFound(spansToText(n, colors.primary, onOpen, placesByNote[i].orEmpty(), onPlace, hl(1, i)) {}, foundIn[1 to i].orEmpty(), current, colors.primary, colors.onPrimary)
                                    .let { t -> noteMarks[i]?.insert(t, colors.primary) { quote = it } ?: t }) },
                            style = Reading.copy(fontSize = 16.sp, lineHeight = 22.sp, textAlign = TextAlign.Start),
                            onTextLayout = { noteLayouts[i] = it },
                            modifier = Modifier.padding(vertical = 3.dp).onPlaced { noteTops[i] = it.positionInParent().y + with(density) { 16.dp.toPx() } }
                                // (the note's text comes after its number, "12. ")
                                .then(longPress({ noteLayouts[i] }) { (it - "${i + 1}. ".length).let { o -> article.original?.at(noteMarks[i]?.original(o) ?: o, note = i + 1) } }),
                        )
                    }
                }
            }
            if (article.links.isNotEmpty()) item(key = "links") {
                Column(Modifier.padding(horizontal = 20.dp, vertical = 12.dp)) {
                    Text(tr("Articles cités"), style = MaterialTheme.typography.titleSmall, color = colors.onSurfaceVariant)
                    Spacer(Modifier.height(8.dp))
                    FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                        article.links.forEach { e ->
                            Text(
                                e.title, fontFamily = Garamond, fontSize = 17.sp,
                                modifier = Modifier.clip(RoundedCornerShape(18.dp)).border(BorderStroke(1.dp, colors.outline), RoundedCornerShape(18.dp))
                                    .clickable { onOpen(e.id) }.heightIn(min = 36.dp).padding(horizontal = 14.dp, vertical = 6.dp),
                            )
                        }
                    }
                }
            }
            item(key = "neighbours") {
                Row(Modifier.fillMaxWidth().padding(horizontal = 8.dp, vertical = 16.dp).navigationBarsPadding(), horizontalArrangement = Arrangement.SpaceBetween) {
                    article.previous?.let { p ->
                        TextButton(onClick = { onOpen(p.id) }) { Icon(Icons.AutoMirrored.Filled.KeyboardArrowLeft, null); Text(p.title, fontFamily = Garamond, fontSize = 18.sp, maxLines = 1) }
                    } ?: Spacer(Modifier)
                    article.next?.let { n ->
                        TextButton(onClick = { onOpen(n.id) }) { Text(n.title, fontFamily = Garamond, fontSize = 18.sp, maxLines = 1); Icon(Icons.AutoMirrored.Filled.KeyboardArrowRight, null) }
                    }
                }
            }
        }
        if (searching && found.isNotEmpty()) FoundStrip(found, cur, index.value.position, Modifier.align(Alignment.CenterEnd).padding(end = 2.dp))
        }
    }

    if (foundList) FoundSheet(article, index.value, found, cur, onPick = { cur = it; foundList = false; show(it) }, onDismiss = { foundList = false })

    letterFig?.let { fid ->
        figures.firstOrNull { it.id == fid }?.let { f ->
            LetterSheet(f, article.letters[fid].orEmpty(), letterText, onDismiss = { letterFig = null }, onWhole = { onFigure(fid) },
                onLetter = { l -> val from = letterText; letterFig = null; fromDrawing(fid, from, fid, l) }, tappable = { (fid to it) in mentions })
        }
    }
    french?.let { fr ->
        ModalBottomSheet(onDismissRequest = { french = null }) {
            Column(Modifier.padding(start = 20.dp, end = 20.dp, bottom = 40.dp)) {
                Text(tr("Texte original"), style = MaterialTheme.typography.labelLarge, color = colors.onSurfaceVariant)
                Text(fr, style = Reading.copy(textAlign = TextAlign.Start), modifier = Modifier.padding(top = 6.dp))
            }
        }
    }
    quote?.let { q ->
        ModalBottomSheet(onDismissRequest = { quote = null }) {
            // some are long (a whole poem): the sheet scrolls
            Column(Modifier.verticalScroll(rememberScrollState()).padding(start = 20.dp, end = 20.dp, bottom = 40.dp)) {
                val label = MaterialTheme.typography.labelLarge
                when (q) {
                    is Quote -> {
                        Text(tr(if (q.latin) "Traduction du latin — ajoutée, absente de l’original" else "Traduction de l’ancien français — ajoutée, absente de l’original"),
                            style = label, color = colors.onSurfaceVariant)
                        Text(q.translation(eo).orEmpty(), style = Reading.copy(textAlign = TextAlign.Start), modifier = Modifier.padding(top = 6.dp))
                        q.translatorNote(eo)?.let { n ->
                            Text(tr("Note du traducteur"), style = label, color = colors.onSurfaceVariant, modifier = Modifier.padding(top = 18.dp))
                            Text(noteText(n), style = Reading.copy(fontSize = 16.sp, lineHeight = 22.sp, textAlign = TextAlign.Start), modifier = Modifier.padding(top = 4.dp))
                        }
                    }
                    is TranslatorNote -> {
                        Text(tr("Note du traducteur — ajoutée, absente de l’original"), style = label, color = colors.onSurfaceVariant)
                        Text(noteText(q.body), style = Reading.copy(textAlign = TextAlign.Start), modifier = Modifier.padding(top = 6.dp))
                    }
                }
            }
        }
    }
    note?.let { n ->
        ModalBottomSheet(onDismissRequest = { note = null }) {
            Text(
                buildAnnotatedString {
                    withStyle(SpanStyle(fontWeight = FontWeight.SemiBold)) { append(tr("Note %d. ", n)) }
                    append(spansToText(article.notes.getOrElse(n - 1) { emptyList() }, colors.primary, { note = null; onOpen(it) },
                        placesByNote[n - 1].orEmpty(), { note = null; onPlace(it) }, hl(1, n - 1)) {}
                        .let { t -> noteMarks[n - 1]?.insert(t, colors.primary) { quote = it } ?: t })
                },
                style = Reading.copy(textAlign = TextAlign.Start),
                modifier = Modifier.padding(start = 20.dp, end = 20.dp, bottom = 40.dp),
            )
        }
    }
}

@Composable
private fun FigureCard(
    f: Block.Figure, letters: List<FigLetter>, paper: Paper, marked: Boolean = false,
    onLetter: ((String) -> Unit)? = null, tappable: (String) -> Boolean = { true }, onClick: () -> Unit,
) {
    BoxWithConstraints(Modifier.fillMaxWidth().padding(horizontal = 12.dp, vertical = 10.dp)) {
        val px = with(LocalDensity.current) { maxWidth.roundToPx() }
        Column(
            Modifier.fillMaxWidth().clip(RoundedCornerShape(4.dp)).background(paper.paper)
                .border(if (marked) 3.dp else 1.dp, if (marked) paper.accent else paper.rule, RoundedCornerShape(4.dp))
                .clickable(onClick = onClick).padding(12.dp),
            horizontalAlignment = Alignment.CenterHorizontally,
        ) {
            // Narrow drawings (plans, profiles) are not blown up beyond twice their size.
            val maxW = with(LocalDensity.current) { (f.width * 2).toDp() }
            Box(Modifier.widthIn(max = maxW).heightIn(max = 560.dp)) { LetteredDrawing(f, letters, px, onLetter = onLetter, tappable = tappable) }
            val caption = listOfNotNull(f.number?.let { "Fig. $it" }, f.engraver?.let { tr("gravé par %s", it) }).joinToString(" · ")
            if (caption.isNotEmpty()) Text(caption, fontFamily = Garamond, fontSize = 15.sp, color = paper.ink.copy(alpha = 0.75f), modifier = Modifier.padding(top = 6.dp))
        }
    }
}

/** Where a letter on a drawing led: its line tinted the width of the column, and a ring around the letter that
 *  closes in from far ([ring] 0 → 1), drawn behind the text. [alpha] fades the whole out. */
private fun androidx.compose.ui.graphics.drawscope.DrawScope.letterMark(lay: TextLayoutResult?, m: LetterAt, alpha: Float, ring: Float, accent: Color) {
    if (lay == null || alpha <= 0f) return
    val n = lay.layoutInput.text.length
    if (n == 0) return
    val a = m.start.coerceIn(0, n - 1); val b = (m.end - 1).coerceIn(a, n - 1)
    val line = lay.getLineForOffset(a)
    val top = lay.getLineTop(line); val bottom = lay.getLineBottom(line)
    val pad = 8.dp.toPx()
    drawRoundRect(accent.copy(alpha = 0.22f * alpha), androidx.compose.ui.geometry.Offset(-pad, top), androidx.compose.ui.geometry.Size(size.width + 2 * pad, bottom - top),
        androidx.compose.ui.geometry.CornerRadius(4.dp.toPx()))
    val box = lay.getBoundingBox(a).let { r -> if (b > a) r.copy(right = lay.getBoundingBox(b).right) else r }
    val r0 = maxOf(box.width, box.height) / 2 + 7.dp.toPx()
    val r = r0 + (1f - ring) * 90.dp.toPx()
    drawCircle(accent.copy(alpha = alpha * (0.35f + 0.65f * ring)), r, box.center, style = androidx.compose.ui.graphics.drawscope.Stroke(3.dp.toPx()))
}

/** The spans of a paragraph as styled text: links to articles, footnote calls and place names are clickable;
 *  [highlight] (offsets in the paragraph's text) is marked. */
fun spansToText(
    spans: List<Span>, accent: Color, onOpen: (Int) -> Unit,
    places: List<TextMention> = emptyList(), onPlace: (Int) -> Unit = {}, highlight: IntRange? = null,
    onLetter: (figure: Int, letter: String) -> Unit = { _, _ -> },
    letterInk: Color = accent,
    flash: IntRange? = null, flashAlpha: Float = 0f, onFlash: Color = Color.White,
    onNote: (Int) -> Unit,
): AnnotatedString = buildAnnotatedString {
    val linked = mutableListOf<IntRange>()
    for (s in spans) {
        if (s.link != null || s.note != null || s.figure != null || s.figureCall != null) linked += length until length + s.text.length
        val style = SpanStyle(
            fontStyle = if (s.italic) FontStyle.Italic else null,
            fontWeight = if (s.bold) FontWeight.Bold else null,
            fontFeatureSettings = if (s.smallCaps) "smcp, c2sc" else null,
            baselineShift = if (s.sup || s.note != null) BaselineShift.Superscript else null,
            fontSize = if (s.sup || s.note != null) 0.68.em else androidx.compose.ui.unit.TextUnit.Unspecified,
        )
        when {
            s.link != null -> withLink(LinkAnnotation.Clickable("a${s.link}", TextLinkStyles(SpanStyle(color = accent))) { onOpen(s.link) }) {
                withStyle(style) { append(s.text) }
            }
            s.note != null -> withLink(LinkAnnotation.Clickable("n${s.note}", TextLinkStyles(SpanStyle(color = accent, fontWeight = FontWeight.Bold))) { onNote(s.note) }) {
                withStyle(style) { append(s.text) }
            }
            // an engraved letter: shows it on its drawing
            s.figure != null -> withLink(LinkAnnotation.Clickable("l${s.figure}-$length", TextLinkStyles(SpanStyle(color = letterInk, fontWeight = FontWeight.Bold))) { onLetter(s.figure, s.text) }) {
                withStyle(style) { append(s.text) }
            }
            // the number of a call to a drawing: shows that drawing
            s.figureCall != null -> withLink(LinkAnnotation.Clickable("f${s.figureCall}-$length", TextLinkStyles(SpanStyle(color = letterInk))) { onLetter(s.figureCall, "") }) {
                withStyle(style) { append(s.text) }
            }
            else -> withStyle(style) { append(s.text) }
        }
    }
    highlight?.let { r ->
        if (r.first >= 0 && r.last < length) addStyle(SpanStyle(background = accent.copy(alpha = 0.16f)), r.first, r.last + 1)
    }
    // the letter a tap on a drawing led to: filled with the accent, its text in the colour that reads on it
    flash?.let { r ->
        if (r.first >= 0 && r.last < length && flashAlpha > 0f) {
            // widened over the spaces around it: a single letter alone made too small a mark
            val t = toAnnotatedString().text
            val a = if (r.first > 0 && t[r.first - 1] == ' ') r.first - 1 else r.first
            val b = if (r.last + 1 < t.length && t[r.last + 1] == ' ') r.last + 2 else r.last + 1
            addStyle(SpanStyle(background = accent.copy(alpha = flashAlpha), color = if (flashAlpha > .5f) onFlash else Color.Unspecified), a, b)
        }
    }
    for (p in places) {
        if (p.start < 0 || p.end > length || linked.any { it.first < p.end && p.start <= it.last }) continue
        addLink(LinkAnnotation.Clickable("p${p.place}-${p.start}", TextLinkStyles(SpanStyle(textDecoration = TextDecoration.Underline))) { onPlace(p.place) }, p.start, p.end)
    }
}

fun roman(n: Int): String = listOf("", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X").getOrElse(n) { n.toString() }
