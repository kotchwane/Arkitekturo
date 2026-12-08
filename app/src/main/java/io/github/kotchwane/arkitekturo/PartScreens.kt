package io.github.kotchwane.arkitekturo

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyListScope
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.material3.TopAppBar
import androidx.compose.material3.TopAppBarDefaults
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

private const val BIG = 2

/** One part: each article that treats it, its first drawings large with his sentence, the others in a row;
 *  the title opens the article. */
@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun PartScreen(
    part: PartEntry,
    articles: List<PartArticle>?,
    onBack: () -> Unit,
    onArticle: (Int) -> Unit,
    onFigure: (article: Int, figure: Int) -> Unit,
    onText: (article: Int, figure: Int) -> Unit,
) {
    val colors = MaterialTheme.colorScheme
    val paper = LocalPaper.current
    Column(Modifier.fillMaxSize().background(colors.background)) {
        TopAppBar(
            title = { Text(part.name, fontFamily = Garamond, fontSize = 22.sp, maxLines = 1) },
            navigationIcon = { IconButton(onClick = onBack) { Icon(Icons.AutoMirrored.Filled.ArrowBack, contentDescription = "Retour") } },
            actions = { HomeButton() },
            colors = TopAppBarDefaults.topAppBarColors(containerColor = colors.background),
        )
        LazyColumn(Modifier.fillMaxSize(), contentPadding = endPadding()) {
            item(key = "count") {
                Text(
                    (if (part.articles == 1) "1 article" else "${part.articles} articles") + " · " + drawingsLabel(part.drawings),
                    style = MaterialTheme.typography.labelLarge, color = colors.onSurfaceVariant,
                    modifier = Modifier.padding(horizontal = 20.dp, vertical = 4.dp),
                )
            }
            articles?.forEach { pa ->
                item(key = "a${pa.entry.id}") {
                    Row(
                        Modifier.fillMaxWidth().padding(top = 18.dp).clickable { onArticle(pa.entry.id) }.padding(horizontal = 20.dp, vertical = 6.dp),
                        verticalAlignment = Alignment.Bottom,
                    ) {
                        Text(pa.entry.title + " ›", fontFamily = Garamond, fontWeight = FontWeight.Medium, fontSize = 26.sp, lineHeight = 30.sp,
                            color = colors.primary, modifier = Modifier.weight(1f))
                        if (pa.figures.isNotEmpty()) Text(drawingsLabel(pa.figures.size), style = MaterialTheme.typography.labelMedium, color = colors.onSurfaceVariant)
                    }
                }
                // His first drawings large, with his sentence; the others in a row.
                val big = pa.figures.take(BIG)
                items(big, key = { "f${pa.entry.id}-${it.id}" }) { f ->
                    VisitFigure(PlaceFigure(f, pa.entry.id, pa.entry.title, null, pa.captions[f.id]), paper,
                        onOpen = { onFigure(pa.entry.id, f.id) }, onText = { onText(pa.entry.id, f.id) })
                }
                val rest = pa.figures.drop(BIG)
                if (rest.isNotEmpty()) item(key = "r${pa.entry.id}") {
                    LazyRow(
                        contentPadding = PaddingValues(horizontal = 16.dp), horizontalArrangement = Arrangement.spacedBy(10.dp),
                        modifier = Modifier.padding(bottom = 8.dp),
                    ) {
                        items(rest, key = { it.id }) { f ->
                            Column(
                                Modifier.width(140.dp).clip(RoundedCornerShape(4.dp)).background(paper.paper)
                                    .border(1.dp, paper.rule, RoundedCornerShape(4.dp)).clickable { onFigure(pa.entry.id, f.id) }.padding(6.dp),
                                horizontalAlignment = Alignment.CenterHorizontally,
                            ) {
                                Box(Modifier.fillMaxWidth().height(140.dp), contentAlignment = Alignment.Center) {
                                    Drawing(f.id, f.width, f.height, maxWidth = 360)
                                }
                                f.number?.let { Text("fig. $it", fontFamily = Garamond, fontSize = 13.sp, color = paper.ink.copy(alpha = 0.75f)) }
                            }
                        }
                    }
                }
            }
        }
    }
}
