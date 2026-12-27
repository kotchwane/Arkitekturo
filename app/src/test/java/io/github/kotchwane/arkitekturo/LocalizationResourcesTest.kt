package io.github.kotchwane.arkitekturo

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

class LocalizationResourcesTest {
    private val assets = File("app/src/main/assets").let { if (it.isDirectory) it else File("src/main/assets") }

    private fun table(path: String): List<List<String>> = File(assets, path).readLines()
        .filter { it.isNotBlank() && !it.startsWith("#") }.map { it.split('\t') }

    @Test fun englishAndRussianCoverEveryArticleAndAppString() {
        val appWords = table("eo.tsv").map { it[0] }
        for (language in listOf("en", "ru")) {
            val articles = table("$language/articles.tsv")
            assertEquals(language, 497, articles.size)
            assertEquals(language, 497, articles.map { it[0] }.toSet().size)
            assertTrue(language, articles.all { it.size >= 3 && it[1].isNotBlank() && it[2].isNotBlank() })
            assertTrue(language, articles.all { Regex("[.!?](?:\\s|$)").findAll(it[2]).count() <= 5 })
            val known = articles.map { it[0] }.toSet() + table("$language.tsv").map { it[0] }
            assertTrue(language, (appWords - known).isEmpty())
        }
    }

    @Test fun sourceBasedEnglishSummariesAreShortAndLinked() {
        val sourced = table("en/articles.tsv").filter { it.size >= 4 }
        assertEquals(10, sourced.size)
        for (row in sourced) {
            assertTrue(row[0], row[2].isNotBlank())
            assertTrue(row[0], Regex("[.!?](?:\\s|$)").findAll(row[2]).count() <= 5)
            assertTrue(row[0], row[3].startsWith("https://en.wikisource.org/wiki/Translation:Dictionary_of_French_Architecture"))
        }
    }
}
