package io.github.kotchwane.arkitekturo

import android.content.Context
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.util.LruCache
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.ColorFilter
import androidx.compose.ui.graphics.ColorMatrix
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalContext
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext

/**
 * The drawings: greyscale WebP in the assets (figures/<id>.webp), made by pipeline/build_figures.py with the
 * paper turned pure white. They are tinted at drawing time (ink → [Paper.ink], white → [Paper.paper]), so the
 * same file serves every theme.
 */
object Drawings {
    private val cache = object : LruCache<String, Bitmap>(48 * 1024 * 1024) {
        override fun sizeOf(key: String, value: Bitmap) = value.byteCount
    }

    /** Decodes the drawing at no more than [maxWidth] pixels wide, or null if it isn't in this build. */
    fun load(context: Context, id: Int, maxWidth: Int): Bitmap? {
        val key = "$id/$maxWidth"
        cache.get(key)?.let { return it }
        val path = "figures/$id.webp"
        val bounds = BitmapFactory.Options().apply { inJustDecodeBounds = true }
        try {
            context.assets.open(path).use { BitmapFactory.decodeStream(it, null, bounds) }
        } catch (e: java.io.IOException) {
            return null
        }
        var sample = 1
        while (bounds.outWidth / (sample * 2) >= maxWidth) sample *= 2
        val bitmap = context.assets.open(path).use {
            BitmapFactory.decodeStream(it, null, BitmapFactory.Options().apply { inSampleSize = sample })
        } ?: return null
        cache.put(key, bitmap)
        return bitmap
    }

    /** Maps grey g to paper·g + ink·(1 − g), channel by channel. */
    fun tint(paper: Paper): ColorFilter {
        val p = paper.paper; val i = paper.ink
        fun row(pc: Float, ic: Float, n: Int) = FloatArray(5).also { it[n] = pc - ic; it[4] = ic * 255f }
        val m = row(p.red, i.red, 0) + row(p.green, i.green, 1) + row(p.blue, i.blue, 2) + floatArrayOf(0f, 0f, 0f, 1f, 0f)
        return ColorFilter.colorMatrix(ColorMatrix(m))
    }
}

/** A drawing, tinted, loaded off the main thread; a placeholder of the right shape while it loads. */
@Composable
fun Drawing(id: Int, width: Int, height: Int, maxWidth: Int, modifier: Modifier = Modifier, contentScale: ContentScale = ContentScale.Fit) {
    val context = LocalContext.current
    val paper = LocalPaper.current
    var image by remember(id, maxWidth) { mutableStateOf<ImageBitmap?>(null) }
    var missing by remember(id) { mutableStateOf(false) }
    LaunchedEffect(id, maxWidth) {
        val b = withContext(Dispatchers.IO) { Drawings.load(context, id, maxWidth) }
        if (b == null) missing = true else image = b.asImageBitmap()
    }
    val ratio = if (width > 0 && height > 0) width.toFloat() / height else 1f
    val img = image
    if (img != null) {
        Image(img, contentDescription = null, modifier = modifier.aspectRatio(ratio), contentScale = contentScale,
            colorFilter = Drawings.tint(paper))
    } else {
        Box(modifier.aspectRatio(ratio).background(paper.paper), contentAlignment = Alignment.Center) {
            if (missing) Text("Dessin à venir", color = paper.ink.copy(alpha = 0.5f))
        }
    }
}

@Composable
fun DrawingFill(id: Int, width: Int, height: Int, maxWidth: Int) =
    Drawing(id, width, height, maxWidth, Modifier.fillMaxSize(), ContentScale.Fit)
