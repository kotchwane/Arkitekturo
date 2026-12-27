package io.github.kotchwane.arkitekturo

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.selection.selectable
import androidx.compose.ui.semantics.Role
import androidx.compose.material3.RadioButton
import androidx.compose.ui.Alignment
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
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
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalUriHandler
import androidx.compose.ui.text.SpanStyle
import androidx.compose.ui.text.buildAnnotatedString
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.style.BaselineShift
import androidx.compose.ui.text.withStyle
import androidx.compose.ui.unit.em
import androidx.compose.ui.text.font.FontStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

/** The settings: the language, light or dark, the drawings in the dark; and, last, À propos (credits and licences).
 *  Reached by the gear of every top bar, so the theme can change without going back home. */
@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun SettingsScreen(onBack: () -> Unit, onAbout: () -> Unit) {
    val colors = MaterialTheme.colorScheme
    Column(Modifier.fillMaxSize().background(colors.background)) {
        TopAppBar(
            title = { Text(tr("Réglages"), fontFamily = Garamond, fontSize = 22.sp, maxLines = 1) },
            navigationIcon = { IconButton(onClick = onBack) { Icon(Icons.AutoMirrored.Filled.ArrowBack, contentDescription = tr("Retour")) } },
            actions = { HomeButton() },
            colors = TopAppBarDefaults.topAppBarColors(containerColor = colors.background),
        )
        LazyColumn(Modifier.fillMaxSize(), contentPadding = endPadding()) {
            item(key = "theme") { ThemeChoice() }
            // how the drawings look in the dark: not asked when the app is always light
            if (Appearance.theme != 1) item(key = "night") { NightChoice() }
            item(key = "font") { FontChoice() }
            item(key = "lang") { LangChoice() }
            item(key = "about") {
                Row(
                    Modifier.padding(start = 16.dp, end = 16.dp, top = 22.dp).fillMaxWidth().clip(RoundedCornerShape(12.dp))
                        .background(colors.surfaceVariant).border(1.dp, colors.outlineVariant, RoundedCornerShape(12.dp))
                        .clickable(onClick = onAbout).padding(horizontal = 14.dp, vertical = 14.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    Text(tr("À propos"), fontFamily = Garamond, fontSize = 19.sp, color = colors.primary, modifier = Modifier.weight(1f))
                    Text("›", fontFamily = Garamond, fontSize = 22.sp, color = colors.primary)
                }
            }
        }
    }
}

/** One choice of the settings: a small heading over a card of options, as in the mockup chosen (2026-12-16). */
private class Option(val label: String, val selected: Boolean, val detail: String? = null, val font: FontFamily = Garamond, val onClick: () -> Unit)

@Composable
private fun ChoiceGroup(title: String, options: List<Option>) {
    val colors = MaterialTheme.colorScheme
    Column(Modifier.fillMaxWidth().padding(start = 16.dp, end = 16.dp, top = 18.dp)) {
        Text(title, style = MaterialTheme.typography.labelLarge, color = colors.onSurfaceVariant, modifier = Modifier.padding(start = 4.dp, bottom = 6.dp))
        Column(Modifier.fillMaxWidth().clip(RoundedCornerShape(12.dp)).background(colors.surfaceVariant)
            .border(1.dp, colors.outlineVariant, RoundedCornerShape(12.dp)).padding(vertical = 2.dp)) {
            options.forEach { o ->
                Row(
                    Modifier.fillMaxWidth().selectable(selected = o.selected, role = Role.RadioButton, onClick = o.onClick)
                        .padding(horizontal = 14.dp, vertical = 10.dp),
                    verticalAlignment = if (o.detail == null) Alignment.CenterVertically else Alignment.Top,
                ) {
                    RadioButton(selected = o.selected, onClick = null, modifier = Modifier.padding(end = 12.dp))
                    Column {
                        Text(o.label, fontFamily = o.font, fontWeight = FontWeight.Medium, fontSize = 18.sp)
                        o.detail?.let { Text(it, fontSize = 13.sp, lineHeight = 18.sp, color = colors.onSurfaceVariant) }
                    }
                }
            }
        }
    }
}

/** Light or dark: as the phone (the default), or always one of them. */
@Composable
internal fun ThemeChoice() {
    val context = LocalContext.current
    ChoiceGroup(tr("Thème"), listOf(0 to "Comme le téléphone", 1 to "Clair", 2 to "Sombre").map { (t, label) ->
        Option(tr(label), Appearance.theme == t) { Appearance.setTheme(context, t) }
    })
}

/** The dark theme's drawings: as printed, or à la craie. */
@Composable
internal fun NightChoice() {
    val context = LocalContext.current
    ChoiceGroup(tr("Les dessins, en sombre"), listOf(
        Triple(false, "Sur papier", "Tels qu’ils ont été gravés et imprimés, sur un papier atténué."),
        Triple(true, "À la craie", "Traits clairs sur fond sombre : plus reposant la nuit, mais ombres et lumières sont inversées."),
    ).map { (chalk, label, detail) -> Option(tr(label), Appearance.chalk == chalk, tr(detail)) { Appearance.setChalk(context, chalk) } })
}

/** The language and the actual coverage of the bundled article translations. */
@Composable
internal fun LangChoice() {
    val context = LocalContext.current
    ChoiceGroup(tr("Langue"), listOf(
        Option("Français (original)", Lang.code == "fr", tr("Texte original intégral en français.")) { Lang.setLanguage(context, "fr") },
        Option("Esperanto", Lang.code == "eo", tr("Les articles sont traduits en espéranto ; un appui long sur une phrase montre l’original.")) { Lang.setLanguage(context, "eo") },
        Option("English", Lang.code == "en", tr("Interface traduite. Les 497 articles ont une courte description ; les traductions anglaises disponibles sur Wikisource sont liées pour 10 articles.")) { Lang.setLanguage(context, "en") },
        Option("Русский", Lang.code == "ru", tr("Interface traduite. Les 497 articles ont une courte description et un lien vers l’original français.")) { Lang.setLanguage(context, "ru") },
    ))
}

/** The font of the articles' text, each name shown in its own font. */
@Composable
internal fun FontChoice() {
    val context = LocalContext.current
    ChoiceGroup(tr("Police des articles"), listOf(
        Triple("EB Garamond", Garamond, "D’après les caractères de Claude Garamond (XVIᵉ siècle) : celle par défaut."),
        Triple("Literata", Literata, "Dessinée pour la lecture sur écran : plus grande, plus nette."),
        Triple("Source Sans 3", SourceSans, "Sans empattements, sobre et moderne."),
    ).mapIndexed { i, (label, font, detail) -> Option(label, Appearance.font == i, tr(detail), font) { Appearance.setFont(context, i) } })
}
