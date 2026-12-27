package io.github.kotchwane.arkitekturo

import androidx.compose.ui.test.assertCountEquals
import androidx.compose.ui.test.hasClickAction
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onAllNodesWithText
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.test.ext.junit.runners.AndroidJUnit4
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith

/** The first launch's question, all four languages with French first, and the language code returned by a tap. */
@RunWith(AndroidJUnit4::class)
class LanguagePickTest {
    @get:Rule val rule = createComposeRule()

    private fun show(phoneLanguage: String = "fr"): MutableList<String> {
        val picked = mutableListOf<String>()
        rule.setContent { ArkitekturoTheme { LanguagePick(phoneLanguage) { picked.add(it) } } }
        return picked
    }

    private fun topOf(text: String) = rule.onNodeWithText(text).fetchSemanticsNode().boundsInRoot.top

    @Test fun askedInFrench_frenchFirst() {
        val picked = show()
        rule.onNodeWithText("Choisissez votre langue").assertExists()
        rule.onAllNodesWithText("Elektu vian lingvon").assertCountEquals(0)
        assertTrue("French above Esperanto", topOf("Français (original)") < topOf("Esperanto"))
        rule.onNodeWithText("Esperanto").performClick()
        assertEquals(listOf("eo"), picked)
    }

    @Test fun esperantoPhone_askedInEsperanto_frenchStillFirst() {
        val picked = show(phoneLanguage = "eo")
        rule.onNodeWithText("Elektu vian lingvon").assertExists()
        rule.onAllNodesWithText("Choisissez votre langue").assertCountEquals(0)
        assertTrue("French above Esperanto", topOf("Français (original)") < topOf("Esperanto"))
        rule.onNodeWithText("Français (original)").performClick()
        assertEquals(listOf("fr"), picked)
    }

    @Test fun russianPhone_askedInRussian() {
        show(phoneLanguage = "ru")
        rule.onNodeWithText("Выберите язык").assertExists()
        rule.onNodeWithText("Русский").assertExists()
        rule.onNodeWithText("English").assertExists()
    }

    @Test fun nothingElseToTap() {
        show()
        rule.onAllNodes(hasClickAction()).assertCountEquals(4)
    }
}
