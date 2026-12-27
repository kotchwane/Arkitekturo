package io.github.kotchwane.arkitekturo

import androidx.compose.ui.text.buildAnnotatedString
import org.junit.Assert.assertEquals
import org.junit.Test

/** Centuries in small capitals with a raised "e": a numeral, never the start of a word ("Vers 1230", the user, 2026-12-18). */
class CenturiesTest {
    private fun styled(t: String) = buildAnnotatedString { appendWithCenturies(t) }

    @Test fun wordsStartingWithNumeralsStayAsTheyAre() {
        val s = styled("Vers 1230, fenêtres hautes agrandies. Vie, Ier.")
        assertEquals("Vers 1230, fenêtres hautes agrandies. Vie, ier.", s.text)
        assertEquals(1, s.spanStyles.count { it.item.fontFeatureSettings != null })
    }

    @Test fun centuriesAreStyled() {
        val s = styled("au XIIIe siècle et au Ve")
        assertEquals("au xiiie siècle et au ve", s.text)
        assertEquals(2, s.spanStyles.count { it.item.fontFeatureSettings != null })
    }
}
