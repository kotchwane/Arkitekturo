package io.github.kotchwane.arkitekturo

import androidx.compose.foundation.background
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

/** A section of the credits: a heading, paragraphs, links (label, address), and a licence text to unfold
 *  (a file of app/src/main/assets, copied there from licenses/ by the build). */
private class Credit(val title: String, val text: List<String>, val links: List<Pair<String, String>> = emptyList(), val licence: String? = null)

private val CREDITS = listOf(
    Credit(
        "Le texte",
        listOf(
            "Eugène Viollet-le-Duc, Dictionnaire raisonné de l’architecture française du XI^e au XVI^e siècle, Paris, 1854–1868, " +
                "dix volumes. Domaine public.",
            "Transcription de Wikisource, par ses contributeurs bénévoles, sous licence Creative Commons Attribution – Partage dans " +
                "les mêmes conditions 4.0 (CC BY-SA 4.0). Le texte est repris tel quel et mis en forme pour l’écran : coupé en articles, " +
                "ses renvois et les lettres de ses dessins rendus touchables. Les erreurs trouvées sont corrigées sur Wikisource, " +
                "pas dans l’application.",
        ),
        listOf(
            "Le Dictionnaire sur Wikisource" to "https://fr.wikisource.org/wiki/Dictionnaire_raisonn%C3%A9_de_l%E2%80%99architecture_fran%C3%A7aise_du_XIe_au_XVIe_si%C3%A8cle",
            "La licence CC BY-SA 4.0" to "https://creativecommons.org/licenses/by-sa/4.0/deed.fr",
        ),
    ),
    Credit(
        "Les traductions anglaises",
        listOf("Les termes anglais et dix résumés s’appuient sur la traduction collaborative de l’English Wikisource (CC BY-SA 4.0)."),
        listOf("La traduction anglaise sur Wikisource" to "https://en.wikisource.org/wiki/Translation:Dictionary_of_French_Architecture_from_the_11th_to_16th_Century"),
    ),
    Credit(
        "Les dessins",
        listOf(
            "Les figures du Dictionnaire, gravées d’après ses dessins, sont dans le domaine public. Les fichiers viennent de " +
                "Wikimedia Commons ; les numéros de figure, les signatures des graveurs et les notes ajoutées sur certaines copies " +
                "en ont été effacés.",
            "Seules exceptions, les deux accolades du tableau des couleurs de l’article Vitrail : des images de Vieux têtard, " +
                "sous licence Creative Commons Attribution – Partage dans les mêmes conditions 3.0 (CC BY-SA 3.0).",
        ),
        listOf("Les dessins sur Wikimedia Commons" to "https://commons.wikimedia.org/wiki/Category:Dictionnaire_raisonn%C3%A9_de_l%E2%80%99architecture_fran%C3%A7aise_du_XIe_au_XVIe_si%C3%A8cle"),
    ),
    Credit(
        "Les lieux",
        listOf(
            "La liste des lieux vient de l’« Index communes » du Dictionnaire sur Wikisource. Les coordonnées et les dédicaces " +
                "viennent de Wikidata (domaine public, CC0) ; quelques lieux ont été placés à la main.",
        ),
        listOf("Wikidata" to "https://www.wikidata.org"),
    ),
    Credit(
        "L’église en 3D",
        listOf(
            "Modélisée pour l’application d’après sa cathédrale idéale (article Cathédrale, fig. 18) et ses dessins de Notre-Dame " +
                "de Paris, de Senlis, d’Amiens et de Reims. Affichée avec three.js (©\u00A0les auteurs de three.js, licence MIT).",
        ),
        licence = "MIT-three.js.txt",
    ),
    Credit(
        "La typographie",
        listOf(
            "EB Garamond, de Georg Duffner et Octavio Pardo (©\u00A0The EB Garamond Project Authors), sous licence SIL Open Font License 1.1.",
            "Pour les articles, au choix : Literata (©\u00A0The Literata Project Authors) et Source Sans 3 (©\u00A0Adobe), sous la même licence.",
        ),
        licence = "OFL-fonts.txt",
    ),
    Credit(
        "Le code source",
        listOf("Arkitekturo est un logiciel libre, sous licence GNU GPL version 3 : chacun peut l’étudier, le modifier et le redistribuer sous la même licence."),
        listOf(
            "Le code sur GitHub" to "https://github.com/kotchwane/Arkitekturo",
            "La licence GNU GPL v3" to "https://www.gnu.org/licenses/gpl-3.0.fr.html",
        ),
    ),
    Credit(
        "Vie privée",
        listOf(
            "L’application ne collecte rien et n’a pas accès à Internet. Si vous autorisez la position, elle sert seulement, sur " +
                "le téléphone, à proposer les lieux proches : elle n’est ni enregistrée ni envoyée.",
        ),
    ),
)

/** Where the name comes from, and what Esperanto is. */
private const val NAME = "Arkitekturo veut dire « architecture » en espéranto, la langue internationale publiée en 1887 par " +
    "L.\u00A0L.\u00A0Zamenhof : régulière, faite de racines qui se combinent, elle s’apprend vite et se parle dans le monde entier."

/** "XI^e" → XI with a superscript e, as the title is set on the home screen. */
private fun withSuperscripts(text: String) = buildAnnotatedString {
    val sup = SpanStyle(baselineShift = BaselineShift.Superscript, fontSize = 0.7.em)
    text.split("^e").forEachIndexed { i, part -> if (i > 0) withStyle(sup) { append("e") }; append(part) }
}

/** The credits and licences: where the text, the drawings and the places come from, and under which licences. */
@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun AboutScreen(onBack: () -> Unit) {
    val colors = MaterialTheme.colorScheme
    val context = LocalContext.current
    val uri = LocalUriHandler.current
    val version = remember { runCatching { context.packageManager.getPackageInfo(context.packageName, 0).versionName }.getOrNull().orEmpty() }
    var open by rememberSaveable { mutableStateOf<String?>(null) }   // the licence unfolded
    Column(Modifier.fillMaxSize().background(colors.background)) {
        TopAppBar(
            title = { Text(tr("À propos"), fontFamily = Garamond, fontSize = 22.sp, maxLines = 1) },
            navigationIcon = { IconButton(onClick = onBack) { Icon(Icons.AutoMirrored.Filled.ArrowBack, contentDescription = tr("Retour")) } },
            actions = { HomeButton() },
            colors = TopAppBarDefaults.topAppBarColors(containerColor = colors.background),
        )
        LazyColumn(Modifier.fillMaxSize(), contentPadding = endPadding()) {
            item(key = "head") {
                Column(Modifier.padding(horizontal = 20.dp, vertical = 4.dp)) {
                    Text("Arkitekturo" + if (version.isNotEmpty()) " $version" else "", fontFamily = Garamond, fontWeight = FontWeight.SemiBold, fontSize = 26.sp)
                    // the work it is made from, in full (the home screen says only « d’après Viollet-le-Duc »)
                    Text(
                        withSuperscripts(tr("D’après le Dictionnaire raisonné de l’architecture française du XI^e au XVI^e siècle d’Eugène Viollet-le-Duc (1854–1868).")),
                        fontFamily = Garamond, fontSize = 17.sp, lineHeight = 23.sp, modifier = Modifier.padding(top = 2.dp, bottom = 8.dp),
                    )
                    Text(
                        tr("Découvrir et comprendre l’architecture médiévale à travers le chef-d’œuvre de Viollet-le-Duc."),
                        fontFamily = Garamond, fontStyle = FontStyle.Italic, fontSize = 17.sp, lineHeight = 23.sp, color = colors.onSurfaceVariant,
                    )
                    Text(
                        tr("Arkitekturo est un logiciel libre, gratuit, sans publicité, sans traçage, que chacun est libre d’étudier et de " +
                            "modifier – sous licence GNU GPL v3."),
                        fontFamily = Garamond, fontSize = 17.sp, lineHeight = 24.sp, modifier = Modifier.padding(top = 14.dp),
                    )
                }
            }
            item(key = "name") {
                Column(Modifier.fillMaxWidth().padding(start = 20.dp, end = 20.dp, top = 22.dp)) {
                    Text(tr("Le nom"), fontFamily = Garamond, fontWeight = FontWeight.SemiBold, fontSize = 21.sp)
                    Text(tr(NAME), fontFamily = Garamond, fontSize = 17.sp, lineHeight = 24.sp, modifier = Modifier.padding(top = 6.dp))
                }
            }
            CREDITS.forEach { c ->
                item(key = c.title) {
                    Column(Modifier.fillMaxWidth().padding(start = 20.dp, end = 20.dp, top = 22.dp)) {
                        Text(tr(c.title), fontFamily = Garamond, fontWeight = FontWeight.SemiBold, fontSize = 21.sp)
                        c.text.forEach {
                            Text(withSuperscripts(tr(it)), fontFamily = Garamond, fontSize = 17.sp, lineHeight = 24.sp, modifier = Modifier.padding(top = 6.dp))
                        }
                        c.links.forEach { (label, url) ->
                            Text(
                                "${tr(label)} ›", fontFamily = Garamond, fontSize = 17.sp, color = colors.primary,
                                modifier = Modifier.padding(top = 6.dp).clip(RoundedCornerShape(4.dp)).clickable { runCatching { uri.openUri(url) } }.padding(vertical = 4.dp),
                            )
                        }
                        c.licence?.let { file ->
                            val shown = open == file
                            Text(
                                if (shown) tr("Masquer la licence") else tr("Lire la licence ›"), fontFamily = Garamond, fontSize = 17.sp, color = colors.primary,
                                modifier = Modifier.padding(top = 6.dp).clip(RoundedCornerShape(4.dp)).clickable { open = if (shown) null else file }.padding(vertical = 4.dp),
                            )
                            if (shown) {
                                val text = remember(file) { runCatching { context.assets.open(file).bufferedReader().use { it.readText() } }.getOrDefault("") }
                                Text(
                                    text, fontFamily = FontFamily.Monospace, fontSize = 12.sp, lineHeight = 16.sp, color = colors.onSurfaceVariant,
                                    modifier = Modifier.padding(top = 8.dp).fillMaxWidth().background(colors.surfaceVariant, RoundedCornerShape(6.dp)).padding(12.dp),
                                )
                            }
                        }
                    }
                }
            }
        }
    }
}
