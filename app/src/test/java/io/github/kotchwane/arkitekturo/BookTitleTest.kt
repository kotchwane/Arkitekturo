package io.github.kotchwane.arkitekturo

import org.junit.Assert.assertEquals
import org.junit.Test

/** The books a place page lists apart ("Ouvrages qu’il cite"): his reference without "Voy.". */
class BookTitleTest {
    @Test fun dropsSee() {
        assertEquals("L’Église Saint-Eustache à Paris, par Victor Calliat.", bookTitle("Voy. L’Église Saint-Eustache à Paris, par Victor Calliat."))
        assertEquals("L’ouvrage de M. Caillat, Monographie de l’église Saint-Eustache.", bookTitle("Voyez l’ouvrage de M. Caillat, Monographie de l’église Saint-Eustache."))
        assertEquals("La Monographie de Saint-Yved de Braisne.", bookTitle("Voyez aussi la Monographie de Saint-Yved de Braisne."))
    }

    @Test fun keepsASentenceThatGoesOn() {
        val s = "Voyez, pour tous les détails du siège : le Journal du siège d’Orléans."
        assertEquals(s, bookTitle(s))
        assertEquals("Hist. de la ville de Paris, par D. Felibien.", bookTitle("…Hist. de la ville de Paris, par D. Felibien."))
    }
}
