package io.github.kotchwane.arkitekturo

import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

/** The first launch's question is in French unless the phone is in Esperanto (the user, 2026-12-20). */
class AskInEsperantoTest {
    @Test fun askedInFrench() { for (l in listOf("fr", "en", "de", "pt", "zh")) assertFalse(l, askInEsperanto(l)) }
    @Test fun askedInEsperanto() = assertTrue(askInEsperanto("eo"))
}
