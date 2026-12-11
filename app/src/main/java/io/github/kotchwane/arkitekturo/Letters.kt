package io.github.kotchwane.arkitekturo

import android.graphics.Paint
import android.graphics.Rect
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.gestures.awaitEachGesture
import androidx.compose.foundation.gestures.awaitFirstDown
import androidx.compose.foundation.gestures.calculateCentroid
import androidx.compose.foundation.gestures.calculatePan
import androidx.compose.foundation.gestures.calculateZoom
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Close
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.ModalBottomSheet
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.rememberModalBottomSheetState
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.PathEffect
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.drawscope.drawIntoCanvas
import androidx.compose.ui.graphics.nativeCanvas
import androidx.compose.ui.graphics.toArgb
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.input.pointer.positionChanged
import androidx.compose.ui.layout.Layout
import androidx.compose.ui.platform.LocalConfiguration
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.Constraints
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.core.content.res.ResourcesCompat
import kotlin.math.abs
import kotlin.math.max
import kotlin.math.min
import kotlin.math.roundToInt

/** Where his text first names a letter of a drawing: the block, and the letter's range in its text. */
data class LetterAt(val block: Int, val start: Int, val end: Int)

/** For each (drawing id, letter), its first mention in the text ("FG" counts for F and for G). */
fun letterMentions(blocks: List<Block>): Map<Pair<Int, String>, LetterAt> {
    val out = HashMap<Pair<Int, String>, LetterAt>()
    blocks.forEachIndexed { i, b ->
        val spans = when (b) { is Block.Paragraph -> b.spans; is Block.Heading -> b.spans; else -> return@forEachIndexed }
        var at = 0
        for (s in spans) {
            s.figure?.let { f -> letterParts(s.text).forEach { out.putIfAbsent(f to it, LetterAt(i, at, at + s.text.length)) } }
            at += s.text.length
        }
    }
    return out
}

/** "FG" → F and G; "A′" stays whole. */
fun letterParts(s: String?): Set<String> = if (s.isNullOrEmpty()) emptySet() else Regex("[A-Za-z]′?").findAll(s).map { it.value }.toSet()

/** His engraved letters, drawn crisp over the drawing (each centred on the engraved one, which it covers);
 *  the [highlight]ed letter stands out; a letter the engraver left out ([FigLetter.guess]) has a dashed ring.
 *  (Design E of the mockups: blue ring, paper fill, upright Garamond, 22 dp.)
 *  Letters for which [onTap] is given are tappable. Fills its parent, which has the drawing's size. */
@Composable
fun LetterMarks(letters: List<FigLetter>, highlight: String? = null, size: Dp = 22.dp, onTap: ((String) -> Unit)? = null, tappable: (String) -> Boolean = { true }) {
    if (letters.isEmpty()) return
    BoxWithConstraints(Modifier.fillMaxSize()) {
        // On a crowded drawing (a plan with forty letters) the rings shrink so as not to hide it: the size follows
        // the distance between neighbouring letters at the size shown, so they grow back when zoomed in.
        val w = maxWidth.value; val h = maxHeight.value
        val fitted = remember(letters, w, h) {
            val nn = letters.map { a ->
                letters.filter { it !== a }.minOfOrNull { b -> kotlin.math.hypot((a.x - b.x) * w, (a.y - b.y) * h) } ?: Float.MAX_VALUE
            }.sorted()
            val crowd = nn[nn.size / 10]
            (crowd * 0.95f).coerceIn(12f, size.value).dp
        }
        LetterRings(letters, highlight, fitted, onTap, tappable)
    }
}

@Composable
private fun LetterRings(letters: List<FigLetter>, highlight: String?, size: Dp, onTap: ((String) -> Unit)?, tappable: (String) -> Boolean) {
    val paper = LocalPaper.current
    val lit = letterParts(highlight)
    val context = LocalContext.current
    val paint = remember {
        Paint(Paint.ANTI_ALIAS_FLAG).apply {
            typeface = ResourcesCompat.getFont(context, R.font.eb_garamond)
            fontVariationSettings = "'wght' 600"
        }
    }
    // lowercase letters are engraved in italics: so are they here
    val italic = remember {
        Paint(Paint.ANTI_ALIAS_FLAG).apply {
            typeface = ResourcesCompat.getFont(context, R.font.eb_garamond_italic)
            fontVariationSettings = "'wght' 600"
        }
    }
    val bounds = remember { Rect() }
    Layout(content = {
        letters.forEach { l ->
            val on = l.letter in lit
            val d = if (on) size * 1.3f else size
            val tap = onTap?.takeIf { tappable(l.letter) }
            Box(
                // the touch area is a little larger than the mark
                Modifier.size(d + 12.dp).then(if (tap != null) Modifier.clip(CircleShape).clickable { tap(l.letter) } else Modifier)
                    .drawBehind {
                        val r = d.toPx() / 2
                        val stroke = 1.5.dp.toPx()
                        val c = center
                        // a blue ring on paper (the paper hides the hatching under the letter); touched: a filled
                        // disc with a second ring around it, so it doesn't rest on colour alone; dashed: not engraved
                        if (on) {
                            drawCircle(paper.paper, r + 2.dp.toPx() + stroke, c)
                            drawCircle(paper.mark, r + 2.dp.toPx() + stroke / 2, c, style = Stroke(stroke))
                            drawCircle(paper.mark, r, c)
                        } else {
                            drawCircle(paper.paper.copy(alpha = if (l.guess) 0.8f else 0.94f), r, c)
                            drawCircle(
                                paper.mark, r - stroke / 2, c,
                                style = Stroke(stroke, pathEffect = if (l.guess) PathEffect.dashPathEffect(floatArrayOf(3.dp.toPx(), 2.dp.toPx())) else null),
                            )
                        }
                        // centred on the glyph's ink, not on the font's line box (Garamond's is tall, and italic leans)
                        val pt = if (l.letter.first().isLowerCase()) italic else paint
                        pt.textSize = d.toPx() * (if (l.letter.length > 2) 0.5f else 0.68f)
                        pt.color = (if (on) paper.paper else paper.mark.copy(alpha = if (l.guess) 0.8f else 1f)).toArgb()
                        pt.getTextBounds(l.letter, 0, l.letter.length, bounds)
                        drawIntoCanvas { it.nativeCanvas.drawText(l.letter, c.x - bounds.exactCenterX(), c.y - bounds.exactCenterY(), pt) }
                    },
            )
        }
    }, modifier = Modifier.fillMaxSize()) { ms, c ->
        val ps = ms.map { it.measure(Constraints()) }
        layout(c.maxWidth, c.maxHeight) {
            ps.forEachIndexed { i, p ->
                val l = letters[i]
                p.place(
                    (l.x * c.maxWidth - p.width / 2f).roundToInt(), (l.y * c.maxHeight - p.height / 2f).roundToInt(),
                    zIndex = if (l.letter in lit) 1f else 0f,
                )
            }
        }
    }
}

/** A drawing with its letters over it, at the drawing's proportions. */
@Composable
fun LetteredDrawing(
    f: Block.Figure, letters: List<FigLetter>, maxWidth: Int, modifier: Modifier = Modifier, highlight: String? = null,
    onLetter: ((String) -> Unit)? = null, tappable: (String) -> Boolean = { true },
) {
    val ratio = if (f.width > 0 && f.height > 0) f.width.toFloat() / f.height else 1f
    Box(modifier.aspectRatio(ratio)) {
        Drawing(f.id, f.width, f.height, maxWidth, Modifier.fillMaxSize())
        LetterMarks(letters, highlight, onTap = onLetter, tappable = tappable)
    }
}

/** What the panel shows of the drawing: its width and top-left corner, in pixels of the panel. */
private data class View(val w: Float, val x: Float, val y: Float)

/** A letter touched in the text: its drawing, enlarged around it, without leaving the page (pinch and drag to
 *  look around; a letter touched goes to where the text first names it); back closes it.
 *  With no [letter] (a call "fig. 3" touched), the whole drawing. */
@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun LetterSheet(
    f: Block.Figure, letters: List<FigLetter>, letter: String, onDismiss: () -> Unit, onWhole: () -> Unit,
    onLetter: ((String) -> Unit)? = null, tappable: (String) -> Boolean = { true },
) {
    val paper = LocalPaper.current
    val all = letters.filter { it.letter in letterParts(letter) }
    // Most of the screen; the panel's own drag is off so that the drawing can be moved (back, × or the dimmed top close it).
    val state = rememberModalBottomSheetState(skipPartiallyExpanded = true)
    val screenH = LocalConfiguration.current.screenHeightDp.dp
    ModalBottomSheet(onDismissRequest = onDismiss, sheetState = state, containerColor = paper.screen, dragHandle = null, sheetGesturesEnabled = false) {
        Column(Modifier.fillMaxWidth().padding(top = 8.dp, bottom = 16.dp)) {
            Row(Modifier.fillMaxWidth().padding(start = 20.dp, end = 4.dp), verticalAlignment = Alignment.CenterVertically) {
                Text(
                    (f.number?.let { "Fig. $it" } ?: "Le dessin") + (if (letter.isNotEmpty()) ", en $letter" else ""), fontFamily = Garamond, fontSize = 20.sp,
                    fontWeight = FontWeight.SemiBold, color = paper.onScreen, modifier = Modifier.weight(1f),
                )
                TextButton(onClick = onWhole) { Text("Dessin entier") }
                IconButton(onClick = onDismiss) { Icon(Icons.Filled.Close, contentDescription = "Fermer", tint = paper.onScreen) }
            }
            BoxWithConstraints(
                Modifier.fillMaxWidth().height(screenH * 0.8f - 104.dp).padding(horizontal = 12.dp).clip(RoundedCornerShape(4.dp)),
            ) {
                val bw = constraints.maxWidth.toFloat(); val bh = constraints.maxHeight.toFloat()
                val ratio = f.height.toFloat() / f.width.coerceAtLeast(1)
                val fit = min(bw, bh / ratio)                     // the whole drawing
                val most = max(bw, fit) * 6
                fun clamp(w: Float, x: Float, y: Float): View {
                    val h = w * ratio
                    return View(w, if (w <= bw) (bw - w) / 2 else x.coerceIn(bw - w, 0f), if (h <= bh) (bh - h) / 2 else y.coerceIn(bh - h, 0f))
                }
                var view by remember(f.id, letter, bw, bh) {
                    mutableStateOf(
                        if (all.isEmpty()) clamp(fit, 0f, 0f)
                        else {
                            // Up to 1.6 times the panel’s width (twice was a little too close), centred on the letter (on all of
                            // them when it is engraved several times, as long as they fit).
                            val spanX = all.maxOf { it.x } - all.minOf { it.x }
                            val spanY = (all.maxOf { it.y } - all.minOf { it.y }) * ratio
                            val w = bw * minOf(1.6f, 0.8f / spanX.coerceAtLeast(0.01f), 0.8f * (bh / bw) / spanY.coerceAtLeast(0.01f)).coerceAtLeast(1f)
                            val fx = all.map { it.x }.average().toFloat(); val fy = all.map { it.y }.average().toFloat()
                            clamp(w, bw / 2 - w * fx, bh / 2 - w * ratio * fy)
                        },
                    )
                }
                // decoded once, sharp enough for the zoom
                val decode = remember(f.id) { min(2400, max(f.width * 2, (bw * 2).toInt())) }
                val slop = LocalDensity.current.run { 8.dp.toPx() }
                Layout(
                    content = {
                        Box(Modifier.fillMaxSize()) {
                            Drawing(f.id, f.width, f.height, decode, Modifier.fillMaxSize())
                            LetterMarks(letters, letter.ifEmpty { null }, size = 26.dp, onTap = onLetter, tappable = tappable)
                        }
                    },
                    modifier = Modifier.fillMaxSize()
                        .pointerInput(f.id, bw, bh) {
                            detectTapGestures(onDoubleTap = { p ->
                                val v = view
                                val nw = if (v.w > fit * 1.5f) fit else max(fit * 2.5f, bw)
                                val s = nw / v.w
                                view = clamp(nw, p.x - (p.x - v.x) * s, p.y - (p.y - v.y) * s)
                            })
                        }
                        .pointerInput(f.id, bw, bh) {
                            awaitEachGesture {
                                awaitFirstDown(requireUnconsumed = false)
                                var moved = 0f
                                var moving = false
                                do {
                                    val e = awaitPointerEvent()
                                    val z = e.calculateZoom()
                                    val pan = e.calculatePan()
                                    if (!moving) { moved += abs(pan.x) + abs(pan.y); moving = z != 1f || moved > slop }
                                    if (moving) {
                                        val c = e.calculateCentroid(useCurrent = false).takeIf { it != Offset.Unspecified } ?: Offset(bw / 2, bh / 2)
                                        val v = view
                                        val nw = (v.w * z).coerceIn(fit, most)
                                        val s = nw / v.w
                                        view = clamp(nw, c.x - (c.x - v.x) * s + pan.x, c.y - (c.y - v.y) * s + pan.y)
                                        e.changes.forEach { if (it.positionChanged()) it.consume() }
                                    }
                                } while (e.changes.any { it.pressed })
                            }
                        },
                ) { ms, c ->
                    val v = view
                    val p = ms.first().measure(Constraints.fixed(v.w.roundToInt().coerceAtLeast(1), (v.w * ratio).roundToInt().coerceAtLeast(1)))
                    layout(c.maxWidth, c.maxHeight) { p.place(v.x.roundToInt(), v.y.roundToInt()) }
                }
            }
            Text(
                when {
                    all.isEmpty() && letter.isNotEmpty() -> "Cette lettre n’est pas encore placée sur le dessin."
                    onLetter != null -> "Pincer pour agrandir ; toucher une lettre pour la retrouver dans le texte."
                    else -> "Pincer pour agrandir."
                },
                fontFamily = Garamond, fontSize = 15.sp, color = paper.ink.copy(alpha = 0.65f),
                modifier = Modifier.padding(horizontal = 20.dp, vertical = 6.dp),
            )
        }
    }
}
