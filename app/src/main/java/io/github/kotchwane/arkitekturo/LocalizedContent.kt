package io.github.kotchwane.arkitekturo

import android.content.Context
import android.net.Uri

/** A short, attributed presentation of an article whose full text has no bundled translation. */
data class ArticleLocalization(
    val title: String,
    val summary: String? = null,
    val translationUrl: String? = null,
)

/** English and Russian article titles, summaries and source links, keyed by the stable French title. */
object LocalizedContent {
    const val SUMMARY = "« %s » est le sujet d’un article du Dictionnaire de Viollet-le-Duc consacré à l’architecture française du XI^e au XVI^e siècle. Le texte intégral est disponible en français par le lien vers la source."
    private const val FRENCH_SOURCE = "https://fr.wikisource.org/wiki/Dictionnaire_raisonné_de_l’architecture_française_du_XIe_au_XVIe_siècle/"
    private val languages = setOf("en", "ru")
    private var articles: Map<String, Map<String, ArticleLocalization>> = emptyMap()

    fun load(context: Context) {
        if (articles.isNotEmpty()) return
        articles = languages.associateWith { language ->
            runCatching {
                context.assets.open("$language/articles.tsv").bufferedReader().useLines { lines ->
                    lines.filter { it.isNotBlank() && !it.startsWith("#") }.mapNotNull { line ->
                        val p = line.split('\t')
                        if (p.size < 2) null else p[0] to ArticleLocalization(p[1], p.getOrNull(2)?.ifBlank { null }, p.getOrNull(3)?.ifBlank { null })
                    }.toMap()
                }
            }.getOrDefault(emptyMap())
        }
    }

    fun hasSummaries(language: String) = language in languages

    fun of(language: String, frenchTitle: String): ArticleLocalization? = articles[language]?.get(frenchTitle)

    fun title(language: String, frenchTitle: String) = of(language, frenchTitle)?.title ?: frenchTitle

    fun term(language: String, french: String): String? = of(language, french)?.title

    fun summary(language: String, frenchTitle: String): String? = of(language, frenchTitle)?.let {
        it.summary ?: tr(SUMMARY, it.title)
    }

    fun originalUrl(frenchTitle: String) = FRENCH_SOURCE + Uri.encode(frenchTitle)

    fun present(article: Article, language: String): Article {
        val localization = of(language, article.frenchTitle) ?: return article
        val summary = localization.summary ?: tr(SUMMARY, localization.title)
        return article.copy(
            title = localization.title,
            blocks = listOf<Block>(Block.Paragraph(listOf(Span(summary)))) + article.blocks.filterIsInstance<Block.Figure>(),
            notes = emptyList(),
            original = null,
            sourceUrl = originalUrl(article.frenchTitle),
            translationUrl = localization.translationUrl,
        )
    }
}
