package io.github.kotchwane.arkitekturo

import androidx.activity.enableEdgeToEdge
import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.Immutable
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import android.content.Context
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.luminance
import androidx.compose.ui.unit.dp
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.navigationBars
import androidx.compose.foundation.layout.asPaddingValues
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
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
    /** the screen around a drawing shown on its own, and the text on it: the paper itself in the light
     *  theme; in the dark one, the dark background, the drawing framed in it like a print on a wall */
    val screen: Color = paper, val onScreen: Color = ink,
) {
    val framed: Boolean get() = screen != paper
}

val LocalPaper = staticCompositionLocalOf { lightPaper }

private val lightPaper = Paper(paper = Color(0xFFF6F0E3), ink = Color(0xFF34281E), accent = Color(0xFF1F4E8C), rule = Color(0xFFDDD3C1))
private val darkPaper = Paper(paper = Color(0xFFDDD1B8), ink = Color(0xFF2A2018), accent = Color(0xFF1F4E8C), rule = Color(0xFF3A3129), letterText = Color(0xFF8DB3E6),
    screen = Color(0xFF1A1613), onScreen = Color(0xFFECE2D0))

/** The other dark theme, "à la craie": the drawings inverted, light lines on dark paper. Striking and restful at
 *  night, but the engravings' shading is reversed, so it is a choice in À propos, not the default. */
private val chalkPaper = Paper(paper = Color(0xFF221C17), ink = Color(0xFFE6DAC2), accent = Color(0xFF8DB3E6), rule = Color(0xFF3A3129),
    mark = Color(0xFF8DB3E6), letterText = Color(0xFF8DB3E6), screen = Color(0xFF1A1613), onScreen = Color(0xFFECE2D0))

/** The theme ([theme]: 0 as the phone, 1 light, 2 dark), and how the drawings look in the dark theme: on dimmed
 *  paper (as printed, the default) or à la craie. Saved on the phone. */
object Appearance {
    var chalk by mutableStateOf(false)
        private set
    var theme by mutableStateOf(0)
        private set
    private fun prefs(context: Context) = context.getSharedPreferences("appearance", Context.MODE_PRIVATE)
    fun load(context: Context) { chalk = prefs(context).getBoolean("chalk", false); theme = prefs(context).getInt("theme", 0) }
    fun setChalk(context: Context, on: Boolean) { chalk = on; prefs(context).edit().putBoolean("chalk", on).apply() }
    fun setTheme(context: Context, t: Int) { theme = t; prefs(context).edit().putInt("theme", t).apply() }
    /** Whether the app is dark, outside composition (the 3D page's first load): the choice, else the phone's. */
    fun isDark(context: Context) = when (theme) {
        1 -> false
        2 -> true
        else -> (context.resources.configuration.uiMode and android.content.res.Configuration.UI_MODE_NIGHT_MASK) == android.content.res.Configuration.UI_MODE_NIGHT_YES
    }
}

private val lightColors = lightColorScheme(
    primary = Color(0xFF1F4E8C), onPrimary = Color(0xFFFBF8F1),
    secondaryContainer = Color(0xFFDCE4EE), onSecondaryContainer = Color(0xFF13304F),
    background = Color(0xFFF4EEE1), onBackground = Color(0xFF2B2119),
    surface = Color(0xFFF4EEE1), onSurface = Color(0xFF2B2119),
    surfaceVariant = Color(0xFFFBF8F1), onSurfaceVariant = Color(0xFF6B5D50),
    surfaceContainer = Color(0xFFFBF8F1), surfaceContainerHigh = Color(0xFFFBF8F1), surfaceContainerLow = Color(0xFFF7F2E8),
    outline = Color(0xFFCFC3AE), outlineVariant = Color(0xFFDDD3C1),
)
private val darkColors = darkColorScheme(
    primary = Color(0xFF8DB3E6), onPrimary = Color(0xFF1A1613),
    secondaryContainer = Color(0xFF2B3442), onSecondaryContainer = Color(0xFFD6E3F5),
    background = Color(0xFF1A1613), onBackground = Color(0xFFECE2D0),
    surface = Color(0xFF1A1613), onSurface = Color(0xFFECE2D0),
    surfaceVariant = Color(0xFF26201B), onSurfaceVariant = Color(0xFFB0A391),
    surfaceContainer = Color(0xFF26201B), surfaceContainerHigh = Color(0xFF2C251F), surfaceContainerLow = Color(0xFF1F1A16),
    outline = Color(0xFF5E5245), outlineVariant = Color(0xFF3A3129),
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
    val system = isSystemInDarkTheme()
    val dark = when (Appearance.theme) { 1 -> false; 2 -> true; else -> system }
    // the icons of the status and navigation bars, light on the dark theme (by default they follow the phone)
    val activity = androidx.compose.ui.platform.LocalContext.current as? androidx.activity.ComponentActivity
    androidx.compose.runtime.LaunchedEffect(dark) {
        val t = android.graphics.Color.TRANSPARENT
        activity?.enableEdgeToEdge(
            statusBarStyle = androidx.activity.SystemBarStyle.auto(t, t) { dark },
            navigationBarStyle = androidx.activity.SystemBarStyle.auto(android.graphics.Color.argb(0xe6, 0xFF, 0xFF, 0xFF), android.graphics.Color.argb(0x80, 0x1b, 0x1b, 0x1b)) { dark },
        )
    }
    androidx.compose.runtime.CompositionLocalProvider(LocalPaper provides if (!dark) lightPaper else if (Appearance.chalk) chalkPaper else darkPaper) {
        val colors = if (dark) darkColors else lightColors
        MaterialTheme(colorScheme = colors) {
            // The Surface gives every Text its colour (onBackground), in both themes.
            Surface(color = colors.background, contentColor = colors.onBackground, content = content)
        }
    }
}

/** Content laid on the paper (text, chips, buttons inside a drawing's card): the colours of the theme that
 *  matches the paper, light paper in the dark theme included, ink as the text colour. */
@Composable
fun OnPaper(content: @Composable () -> Unit) {
    val paper = LocalPaper.current
    val scheme = if (paper.paper.luminance() > 0.5f) lightColors else darkColors
    // The dimmed paper of the dark theme is darker than the light theme's: outlines a shade stronger.
    val onDimmed = if (paper.framed && scheme === lightColors) scheme.copy(outline = Color(0xFFA89A82), outlineVariant = Color(0xFFBFB39C)) else scheme
    MaterialTheme(colorScheme = onDimmed) {
        androidx.compose.runtime.CompositionLocalProvider(androidx.compose.material3.LocalContentColor provides paper.ink, content = content)
    }
}

/** The short gold rule under a section title: the titles are in ink, like a printed book's. */
@Composable
fun TitleRule(modifier: androidx.compose.ui.Modifier = androidx.compose.ui.Modifier) {
    androidx.compose.foundation.layout.Box(
        modifier.padding(top = 4.dp, bottom = 2.dp).size(width = 38.dp, height = 2.dp)
            .background(Color(0xFFC9A24A)),
    )
}

/** Room at the end of a scrolling screen, above Android's navigation bar (gesture bar or buttons). */
@androidx.compose.runtime.Composable
fun endPadding(extra: androidx.compose.ui.unit.Dp = 32.dp): androidx.compose.foundation.layout.PaddingValues {
    val nav = WindowInsets.navigationBars.asPaddingValues().calculateBottomPadding()
    return androidx.compose.foundation.layout.PaddingValues(bottom = nav + extra)
}
