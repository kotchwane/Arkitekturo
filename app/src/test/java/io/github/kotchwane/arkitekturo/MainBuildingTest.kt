package io.github.kotchwane.arkitekturo

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

/** The town's page shows the summary of its one main building, and only when there is one (2026-12-20). */
class MainBuildingTest {
    // the real counts (mentions + drawings), 2026-12-20
    @Test fun pierrefonds() = assertEquals(1, mainBuilding(133, listOf(Triple(1, 69, true), Triple(2, 16, true))))
    @Test fun paris() = assertNull(mainBuilding(1717, listOf(Triple(1, 625, true), Triple(2, 162, true), Triple(3, 101, true))))
    @Test fun rouen() = assertNull(mainBuilding(269, listOf(Triple(1, 102, true), Triple(2, 40, true))))
    @Test fun aSecondBigBuilding() = assertNull(mainBuilding(100, listOf(Triple(1, 50, true), Triple(2, 20, false))))
    @Test fun noSummary() = assertNull(mainBuilding(20, listOf(Triple(1, 18, false))))
}
