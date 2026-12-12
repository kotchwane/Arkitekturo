package io.github.kotchwane.arkitekturo

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.gestures.awaitEachGesture
import androidx.compose.foundation.gestures.awaitFirstDown
import androidx.compose.foundation.gestures.calculatePan
import androidx.compose.foundation.gestures.calculateZoom
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.grid.GridCells
import androidx.compose.foundation.lazy.grid.LazyVerticalGrid
import androidx.compose.foundation.lazy.grid.itemsIndexed
import androidx.compose.foundation.pager.HorizontalPager
import androidx.compose.foundation.pager.rememberPagerState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TopAppBar
import androidx.compose.material3.TopAppBarDefaults
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.clipToBounds
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.input.pointer.positionChanged
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

/** Every drawing of an article, as a grid: the quickest way to browse Viollet-le-Duc's figures. */
@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun GalleryScreen(article: Article, onBack: () -> Unit, onFigure: (Int) -> Unit) {
    val paper = LocalPaper.current
    Column(Modifier.fillMaxSize().background(MaterialTheme.colorScheme.background)) {
        TopAppBar(
            title = { Text(article.title, fontFamily = Garamond, fontSize = 22.sp, maxLines = 1) },
            navigationIcon = { IconButton(onClick = onBack) { Icon(Icons.AutoMirrored.Filled.ArrowBack, contentDescription = "Retour") } },
            actions = { HomeButton() },
            colors = TopAppBarDefaults.topAppBarColors(containerColor = MaterialTheme.colorScheme.background),
        )
        LazyVerticalGrid(GridCells.Adaptive(150.dp), Modifier.fillMaxSize().padding(horizontal = 8.dp), contentPadding = endPadding(16.dp)) {
            itemsIndexed(article.figures, key = { i, _ -> i }) { _, f ->
                Column(
                    Modifier.padding(4.dp).clip(RoundedCornerShape(4.dp)).background(paper.paper).clickable { onFigure(f.id) }.padding(6.dp),
                    horizontalAlignment = Alignment.CenterHorizontally,
                ) {
                    Box(Modifier.fillMaxWidth().aspectRatio(0.8f), contentAlignment = Alignment.Center) {
                        Drawing(f.id, f.width, f.height, maxWidth = 360)
                    }
                    f.number?.let { Text("Fig. $it", fontFamily = Garamond, fontSize = 14.sp, color = paper.ink.copy(alpha = 0.7f)) }
                }
            }
        }
    }
}

/** One drawing, full screen, zoomable (pinch, double tap); swipe to the other drawings of the set
 *  (an article's, or a place's: then [caption] names the article each comes from). */
@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun FigureScreen(
    title: String, figures: List<Block.Figure>, figureId: Int, onBack: () -> Unit,
    onText: ((figure: Int) -> Unit)? = null, letters: Map<Int, List<FigLetter>> = emptyMap(),
    /** a letter touched: where the text names it (null: not tappable) */
    onLetter: ((figure: Int, letter: String) -> Unit)? = null, tappable: (figure: Int, letter: String) -> Boolean = { _, _ -> false },
    caption: (Int) -> String? = { null },
) {
    val start = figures.indexOfFirst { it.id == figureId }.coerceAtLeast(0)
    val pager = rememberPagerState(initialPage = start) { figures.size }
    val paper = LocalPaper.current
    Column(Modifier.fillMaxSize().background(paper.screen)) {
        TopAppBar(
            title = {
                val f = figures.getOrNull(pager.currentPage)
                Column {
                    Text(title, fontFamily = Garamond, fontSize = 20.sp, maxLines = 1, color = paper.onScreen)
                    Text(
                        listOfNotNull(caption(pager.currentPage), f?.number?.let { "Fig. $it" }, f?.engraver?.let { "gravé par $it" }, "${pager.currentPage + 1} / ${figures.size}").joinToString(" · "),
                        fontSize = 13.sp, color = paper.onScreen.copy(alpha = 0.7f),
                    )
                }
            },
            navigationIcon = { IconButton(onClick = onBack) { Icon(Icons.AutoMirrored.Filled.ArrowBack, contentDescription = "Retour", tint = paper.onScreen) } },
            actions = {
                // The drawing where it stands in his text, with what he says of it.
                if (onText != null) TextButton(onClick = { figures.getOrNull(pager.currentPage)?.let { onText(it.id) } }) {
                    Text("Dans le texte", color = MaterialTheme.colorScheme.primary)
                }
                HomeButton(tint = paper.onScreen)
            },
            colors = TopAppBarDefaults.topAppBarColors(containerColor = paper.screen),
        )
        HorizontalPager(pager, Modifier.fillMaxSize().navigationBarsPadding(), beyondViewportPageCount = 1) { page ->
            val f = figures[page]
            Zoomable { maxPx -> LetteredDrawing(f, letters[f.id].orEmpty(), maxPx, Modifier.padding(8.dp),
                onLetter = onLetter?.let { go -> { l: String -> go(f.id, l) } }, tappable = { tappable(f.id, it) }) }
        }
    }
}

/** Pinch to zoom, drag to pan when zoomed, double tap to zoom in or out. At scale 1, horizontal drags
 *  go to the pager. The drawing is decoded at twice the screen width so the zoom stays sharp. */
@Composable
private fun Zoomable(content: @Composable (maxPx: Int) -> Unit) {
    var scale by remember { mutableFloatStateOf(1f) }
    var offset by remember { mutableStateOf(Offset.Zero) }
    BoxWithConstraints(
        Modifier.fillMaxSize()
            .clipToBounds()
            .pointerInput(Unit) {
                detectTapGestures(onDoubleTap = { tap ->
                    if (scale > 1f) { scale = 1f; offset = Offset.Zero }
                    else {
                        // Zoom in on the point tapped: it stays under the finger.
                        scale = 2.5f
                        val maxX = size.width * (scale - 1) / 2; val maxY = size.height * (scale - 1) / 2
                        offset = Offset(((size.width / 2f - tap.x) * (scale - 1)).coerceIn(-maxX, maxX), ((size.height / 2f - tap.y) * (scale - 1)).coerceIn(-maxY, maxY))
                    }
                })
            }
            .pointerInput(Unit) {
                awaitEachGesture {
                    awaitFirstDown(requireUnconsumed = false)
                    do {
                        val event = awaitPointerEvent()
                        val zoom = event.calculateZoom()
                        val pan = event.calculatePan()
                        if (zoom != 1f || scale > 1f) {
                            scale = (scale * zoom).coerceIn(1f, 8f)
                            val maxX = (size.width * (scale - 1)) / 2; val maxY = (size.height * (scale - 1)) / 2
                            offset = if (scale == 1f) Offset.Zero else Offset((offset.x + pan.x).coerceIn(-maxX, maxX), (offset.y + pan.y).coerceIn(-maxY, maxY))
                            event.changes.forEach { if (it.positionChanged()) it.consume() }
                        }
                    } while (event.changes.any { it.pressed })
                }
            },
        contentAlignment = Alignment.Center,
    ) {
        val px = with(LocalDensity.current) { maxWidth.roundToPx() } * 2
        Box(Modifier.graphicsLayer { scaleX = scale; scaleY = scale; translationX = offset.x; translationY = offset.y }) { content(px) }
    }
}
