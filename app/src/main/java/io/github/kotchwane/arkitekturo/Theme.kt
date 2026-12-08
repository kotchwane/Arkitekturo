package io.github.kotchwane.arkitekturo

import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.Immutable
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.navigationBars
import androidx.compose.foundation.layout.asPaddingValues
import androidx.compose.ui.text.ExperimentalTextApi
import androidx.compose.ui.text.font.Font
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontStyle
import androidx.compose.ui.text.font.FontVariation
import androidx.compose.ui.text.font.FontWeight

/** The colours of the drawings: ink on paper. The paper stays light in the dark theme too
 *  (a print on a dark wall): inverted, an engraving's shading turns into a photo negative. */
@Immutable
data class Paper(
    val paper: Color, val ink: Color, val accent: Color, val rule: Color,
    /** his engraved letters: the marks over the drawings (on paper in both themes), and the letters in the text */
    val mark: Color = Color(0xFF1F4E8C), val letterText: Color = Color(0xFF1F4E8C),
)

val LocalPaper = staticCompositionLocalOf { lightPaper }

private val lightPaper = Paper(paper = Color(0xFFF6F0E3), ink = Color(0xFF34281E), accent = Color(0xFF9A2A1C), rule = Color(0xFFDDD3C1))
private val darkPaper = Paper(paper = Color(0xFFF0E8D6), ink = Color(0xFF2E241B), accent = Color(0xFFE8907A), rule = Color(0xFF3A3530), letterText = Color(0xFF8DB3E6))

private val lightColors = lightColorScheme(
    primary = Color(0xFF9A2A1C), onPrimary = Color(0xFFFBF8F1),
    secondaryContainer = Color(0xFFEBD9CC), onSecondaryContainer = Color(0xFF5A1A10),
    background = Color(0xFFF4EEE1), onBackground = Color(0xFF2B2119),
    surface = Color(0xFFF4EEE1), onSurface = Color(0xFF2B2119),
    surfaceVariant = Color(0xFFFBF8F1), onSurfaceVariant = Color(0xFF6B5D50),
    surfaceContainer = Color(0xFFFBF8F1), surfaceContainerHigh = Color(0xFFFBF8F1), surfaceContainerLow = Color(0xFFF7F2E8),
    outline = Color(0xFFCFC3AE), outlineVariant = Color(0xFFDDD3C1),
)
private val darkColors = darkColorScheme(
    primary = Color(0xFFE8907A), onPrimary = Color(0xFF17181B),
    secondaryContainer = Color(0xFF4A2C25), onSecondaryContainer = Color(0xFFF6D9CF),
    background = Color(0xFF17181B), onBackground = Color(0xFFEDE6D6),
    surface = Color(0xFF17181B), onSurface = Color(0xFFEDE6D6),
    surfaceVariant = Color(0xFF222327), onSurfaceVariant = Color(0xFFA89F90),
    surfaceContainer = Color(0xFF222327), surfaceContainerHigh = Color(0xFF26272B), surfaceContainerLow = Color(0xFF1C1D20),
    outline = Color(0xFF5A5348), outlineVariant = Color(0xFF3A3530),
)

@OptIn(ExperimentalTextApi::class)
val Garamond = FontFamily(
    Font(R.font.eb_garamond, FontWeight.Normal, FontStyle.Normal, variationSettings = FontVariation.Settings(FontVariation.weight(400))),
    Font(R.font.eb_garamond, FontWeight.Medium, FontStyle.Normal, variationSettings = FontVariation.Settings(FontVariation.weight(500))),
    Font(R.font.eb_garamond, FontWeight.SemiBold, FontStyle.Normal, variationSettings = FontVariation.Settings(FontVariation.weight(600))),
    Font(R.font.eb_garamond, FontWeight.Bold, FontStyle.Normal, variationSettings = FontVariation.Settings(FontVariation.weight(700))),
    Font(R.font.eb_garamond_italic, FontWeight.Normal, FontStyle.Italic, variationSettings = FontVariation.Settings(FontVariation.weight(400))),
    Font(R.font.eb_garamond_italic, FontWeight.Bold, FontStyle.Italic, variationSettings = FontVariation.Settings(FontVariation.weight(700))),
)

@Composable
fun ArkitekturoTheme(content: @Composable () -> Unit) {
    val dark = isSystemInDarkTheme()
    androidx.compose.runtime.CompositionLocalProvider(LocalPaper provides if (dark) darkPaper else lightPaper) {
        val colors = if (dark) darkColors else lightColors
        MaterialTheme(colorScheme = colors) {
            // The Surface gives every Text its colour (onBackground), in both themes.
            Surface(color = colors.background, contentColor = colors.onBackground, content = content)
        }
    }
}

/** Room at the end of a scrolling screen, above Android's navigation bar (gesture bar or buttons). */
@androidx.compose.runtime.Composable
fun endPadding(extra: androidx.compose.ui.unit.Dp = 32.dp): androidx.compose.foundation.layout.PaddingValues {
    val nav = WindowInsets.navigationBars.asPaddingValues().calculateBottomPadding()
    return androidx.compose.foundation.layout.PaddingValues(bottom = nav + extra)
}
