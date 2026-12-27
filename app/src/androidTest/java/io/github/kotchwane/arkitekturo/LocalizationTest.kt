package io.github.kotchwane.arkitekturo

import androidx.compose.ui.test.hasClickAction
import androidx.compose.ui.test.hasScrollAction
import androidx.compose.ui.test.hasSetTextAction
import androidx.compose.ui.test.hasText
import androidx.compose.ui.test.junit4.createAndroidComposeRule
import androidx.compose.ui.test.onAllNodesWithText
import androidx.compose.ui.test.onFirst
import androidx.compose.ui.test.onNodeWithContentDescription
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performScrollTo
import androidx.compose.ui.test.performScrollToNode
import androidx.compose.ui.test.performTextInput
import androidx.compose.ui.test.assertIsDisplayed
import androidx.test.ext.junit.runners.AndroidJUnit4
import org.junit.Before
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(AndroidJUnit4::class)
class LocalizationTest {
    @get:Rule val rule = createAndroidComposeRule<MainActivity>()

    @Before fun french() {
        rule.runOnUiThread { Lang.setLanguage(rule.activity, "fr") }
        rule.waitUntil(60_000) { rule.onAllNodesWithText("Arkitekturo").fetchSemanticsNodes().isNotEmpty() }
    }

    @Test fun russianSearchShowsSummaryAndOriginalLink() {
        chooseLanguage("Русский", "Интерфейс переведён. Для всех 497 статей есть краткие описания и ссылки на французский оригинал.")
        rule.onAllNodes(hasText("Статьи") and hasClickAction()).onFirst().performClick()
        rule.onAllNodes(hasSetTextAction()).onFirst().performTextInput("Абака")
        rule.waitUntil(10_000) { rule.onAllNodes(hasText("Абака") and hasClickAction() and !hasSetTextAction()).fetchSemanticsNodes().isNotEmpty() }
        rule.onAllNodes(hasText("Абака") and hasClickAction() and !hasSetTextAction()).onFirst().performClick()
        rule.waitUntil(10_000) { rule.onAllNodesWithText("Статья Виолле-ле-Дюка", substring = true).fetchSemanticsNodes().isNotEmpty() }
        rule.onNodeWithText("Статья Виолле-ле-Дюка", substring = true).performScrollTo().assertIsDisplayed()
        rule.onNodeWithText("Оригинал статьи на французском ›").performScrollTo().assertIsDisplayed()
    }

    @Test fun englishArticleLinksReadyWikisourceTranslation() {
        chooseLanguage("English", "Interface translated. All 497 articles have short descriptions; ready English Wikisource translations are linked for 10 articles.")
        rule.onAllNodes(hasText("Articles") and hasClickAction()).onFirst().performClick()
        rule.onAllNodes(hasSetTextAction()).onFirst().performTextInput("Abacus")
        rule.waitUntil(10_000) { rule.onAllNodes(hasText("Abacus") and hasClickAction() and !hasSetTextAction()).fetchSemanticsNodes().isNotEmpty() }
        rule.onAllNodes(hasText("Abacus") and hasClickAction() and !hasSetTextAction()).onFirst().performClick()
        rule.waitUntil(10_000) { rule.onAllNodesWithText("A slab crowning a column’s capital", substring = true).fetchSemanticsNodes().isNotEmpty() }
        rule.onNodeWithText("A slab crowning a column’s capital", substring = true).performScrollTo().assertIsDisplayed()
        rule.onNodeWithText("Original article in French ›").performScrollTo().assertIsDisplayed()
        rule.onNodeWithText("English translation on Wikisource ›").performScrollTo().assertIsDisplayed()
    }

    private fun chooseLanguage(language: String, completeness: String) {
        rule.onNodeWithContentDescription("Réglages").performClick()
        rule.onAllNodes(hasScrollAction()).onFirst().performScrollToNode(hasText(language))
        rule.onNodeWithText(language).performClick()
        rule.onNodeWithText(completeness).assertIsDisplayed()
        val back = if (language == "Русский") "Назад" else "Back"
        rule.onNodeWithContentDescription(back).performClick()
    }
}
