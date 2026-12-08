package io.github.kotchwane.arkitekturo

import android.content.Context
import android.database.sqlite.SQLiteDatabase
import org.json.JSONArray
import java.io.File
import java.text.Normalizer

/** One line of the alphabetical index. */
data class Entry(val id: Int, val title: String, val nfig: Int)

/** "Où regardez-vous ?": a part of the church, its cover drawing, how many articles and drawings treat it. */
data class PartEntry(val id: Int, val name: String, val cover: Block.Figure, val articles: Int, val drawings: Int)
/** An article of a part, with its drawings and his sentence that calls each (by figure id). */
data class PartArticle(val entry: Entry, val figures: List<Block.Figure>, val captions: Map<Int, String> = emptyMap())
data class PartPoint(val x: Float, val y: Float, val part: PartEntry, val article: Int?)
/** The parts of the church placed on his ideal cathedral. */
data class PartsMap(val figure: Block.Figure, val points: List<PartPoint>)

/** A name placed on a drawing (x, y: fractions of its width and height); touching it opens [article]. */
data class Label(val x: Float, val y: Float, val name: String, val article: Int, val articleTitle: String)
/** [where]: the building it shows, "Cathédrale Notre-Dame de Paris" (null for his generic drawings) */
data class LabelledFigure(val figure: Block.Figure, val article: Int, val articleTitle: String, val title: String, val group: String, val labels: List<Label>, val where: String? = null)

/** A search result: [snippet] is null for a match on the title. */
data class Hit(val id: Int, val title: String, val snippet: String?)

/** A town or village Viollet-le-Duc speaks of; [distanceKm] is set in the "near me" list. */
data class PlaceEntry(
    val id: Int, val name: String, val dept: String?, val mentions: Int, val figures: Int, val distanceKm: Double? = null,
)

/** A building of a place: "Cathédrale" of Chartres, "Église Saint-Urbain" of Troyes. */
data class BuildingEntry(val id: Int, val place: Int, val placeName: String, val name: String, val mentions: Int, val figures: Int)

/** A place-search result: the place itself, or one of its buildings. */
data class PlaceHit(val place: PlaceEntry, val building: BuildingEntry?)

/** Where an article names a place: [part] 0 is the text (block [index]), 1 a note ([index] from 0). */
data class Mention(
    val article: Int, val articleTitle: String, val building: Int?, val part: Int, val index: Int,
    val start: Int, val end: Int, val snippet: String, val hs: Int, val he: Int,
)

/** A drawing of a place, from one of the articles. */
/** A drawing made at a place; [caption]: his sentence that calls it. */
data class PlaceFigure(val figure: Block.Figure, val article: Int, val articleTitle: String, val building: Int?, val caption: String?)

data class Place(
    val entry: PlaceEntry, val otherNames: List<String>, val lat: Double?, val lon: Double?,
    val buildings: List<BuildingEntry>, val mentions: List<Mention>, val figures: List<PlaceFigure>,
    /** The index's centuries, by (building or null, article). */
    val centuries: Map<Pair<Int?, Int>, String> = emptyMap(),
    /** The nearest other places, with their distance. */
    val near: List<PlaceEntry> = emptyList(),
)

/** A place named in an article's text, to make it tappable. */
data class TextMention(val part: Int, val index: Int, val start: Int, val end: Int, val place: Int)

data class Span(
    val text: String,
    val italic: Boolean = false,
    val bold: Boolean = false,
    val smallCaps: Boolean = false,
    val sup: Boolean = false,
    /** Another article ("voy. ARC-BOUTANT") */
    val link: Int? = null,
    /** A place, tagged by Wikisource ("A#Amiens"): used by the churches, later */
    val place: String? = null,
    /** A footnote's number */
    val note: Int? = null,
    /** An engraved letter of a drawing ("derrière l’abside en L"): that drawing's id; the letter is [text] */
    val figure: Int? = null,
    /** The number of a call to a drawing of the article ("fig. 3"): that drawing's id */
    val figureCall: Int? = null,
)

/** An engraved letter on a drawing, as fractions of it. */
/** One engraved letter; [guess]: named by the text but missing from the engraving, placed where the text puts it. */
data class FigLetter(val letter: String, val x: Float, val y: Float, val guess: Boolean = false)

sealed interface Block {
    data class Paragraph(val spans: List<Span>, val align: Char? = null, val verse: Boolean = false) : Block
    data class Heading(val spans: List<Span>) : Block
    /** [engraver]: the name he signed on it ("Pégard"), taken off the improved drawing and credited in the caption */
    data class Figure(val id: Int, val number: String?, val width: Int, val height: Int, val engraver: String? = null) : Block
    data object Rule : Block
}

data class Article(
    val id: Int,
    val title: String,
    val volume: Int,
    val page: Int,
    val blocks: List<Block>,
    val notes: List<List<Span>>,
    val links: List<Entry>,
    val previous: Entry?,
    val next: Entry?,
    /** The engraved letters of its drawings, by drawing id */
    val letters: Map<Int, List<FigLetter>> = emptyMap(),
) {
    val figures: List<Block.Figure> get() = blocks.filterIsInstance<Block.Figure>()
}

/**
 * The Dictionnaire raisonné, read from the SQLite database the pipeline builds (pipeline/build_db.py).
 * The database is shipped in the assets and copied out of the APK once per installed version.
 */
class Dictionary private constructor(private val db: SQLiteDatabase) {

    fun entries(): List<Entry> = db.rawQuery("SELECT id, title, nfig FROM articles ORDER BY sort_key", null).use { c ->
        buildList { while (c.moveToNext()) add(Entry(c.getInt(0), c.getString(1), c.getInt(2))) }
    }

    fun article(id: Int): Article {
        val (title, vol, page, blocks, notes, key) = db.rawQuery(
            "SELECT title, vol, page, blocks, notes, sort_key FROM articles WHERE id = ?", arrayOf(id.toString())
        ).use { c ->
            c.moveToFirst()
            Six(c.getString(0), c.getInt(1), c.getInt(2), c.getString(3), c.getString(4), c.getString(5))
        }
        val links = db.rawQuery(
            "SELECT a.id, a.title, a.nfig FROM links l JOIN articles a ON a.id = l.dst WHERE l.src = ? ORDER BY a.sort_key",
            arrayOf(id.toString())
        ).use { c -> buildList { while (c.moveToNext()) add(Entry(c.getInt(0), c.getString(1), c.getInt(2))) } }
        fun neighbour(sql: String) = db.rawQuery(sql, arrayOf(key)).use { c ->
            if (c.moveToFirst()) Entry(c.getInt(0), c.getString(1), c.getInt(2)) else null
        }
        val parsed = parseBlocks(JSONArray(blocks))
        return Article(
            id, title, vol, page, parsed, parseNotes(JSONArray(notes)), links,
            neighbour("SELECT id, title, nfig FROM articles WHERE sort_key < ? ORDER BY sort_key DESC LIMIT 1"),
            neighbour("SELECT id, title, nfig FROM articles WHERE sort_key > ? ORDER BY sort_key LIMIT 1"),
            letters(parsed.filterIsInstance<Block.Figure>().map { it.id }),
        )
    }

    /** The engraved letters of these drawings. */
    fun letters(figures: List<Int>): Map<Int, List<FigLetter>> = if (figures.isEmpty()) emptyMap() else db.rawQuery(
        "SELECT figure, letter, x, y, guess FROM letters WHERE figure IN (${figures.joinToString(",")}) ORDER BY rowid", null
    ).use { c ->
        val out = LinkedHashMap<Int, MutableList<FigLetter>>()
        while (c.moveToNext()) out.getOrPut(c.getInt(0)) { mutableListOf() } += FigLetter(c.getString(1), c.getFloat(2), c.getFloat(3), c.getInt(4) == 1)
        out
    }

    /**
     * Titles starting with the query first, then the articles whose text contains every word.
     * Accents and case don't matter (FTS4 unicode61 tokenizer; titles through [fold]).
     */
    fun search(query: String, limit: Int = 200): List<Hit> {
        val words = Regex("[\\p{L}\\p{N}]+").findAll(query.lowercase()).map { it.value }.toList()
        if (words.isEmpty()) return emptyList()
        // The same key as the pipeline's sort_key: no accents, punctuation as spaces.
        val folded = fold(query).replace(Regex("[^a-z0-9 ]"), " ").replace(Regex(" +"), " ").trim()
        val titles = db.rawQuery(
            "SELECT id, title FROM articles WHERE sort_key LIKE ? ESCAPE '\\' ORDER BY sort_key LIMIT 20",
            arrayOf(folded.replace("%", "\\%").replace("_", "\\_") + "%")
        ).use { c -> buildList { while (c.moveToNext()) add(Hit(c.getInt(0), c.getString(1), null)) } }
        // The last word may be unfinished: match it as a prefix. "œ" is not decomposed by the tokenizer.
        val match = words.mapIndexed { i, w ->
            val t = if (i == words.lastIndex) "$w*" else w
            // Standard FTS syntax (Android has no parentheses): OR binds tighter than the implicit AND.
            if ("oe" in w) "body:$t OR body:${t.replace("oe", "œ")}" else "body:$t"
        }.joinToString(" ")
        val seen = titles.map { it.id }.toMutableSet()
        val text = try {
            db.rawQuery(
                """SELECT a.id, a.title, snippet(search, '«', '»', '…', 1, 14)
                   FROM search JOIN articles a ON a.id = search.docid
                   WHERE search MATCH ? ORDER BY length(offsets(search)) DESC LIMIT ?""",
                arrayOf(match, limit.toString())
            ).use { c -> buildList { while (c.moveToNext()) if (seen.add(c.getInt(0))) add(Hit(c.getInt(0), c.getString(1), c.getString(2))) } }
        } catch (e: android.database.sqlite.SQLiteException) {
            android.util.Log.w("Arkitekturo", "search failed: $match", e)
            emptyList()
        }
        return titles + text
    }

    // ---- places ------------------------------------------------------------------------------------

    private fun placeEntry(c: android.database.Cursor, distance: Double? = null) =
        PlaceEntry(c.getInt(0), c.getString(1), c.getString(2), c.getInt(3), c.getInt(4), distance)

    fun places(): List<PlaceEntry> =
        db.rawQuery("SELECT id, name, dept, nmention, nfig FROM places ORDER BY fold", null).use { c ->
            buildList { while (c.moveToNext()) add(placeEntry(c)) }
        }

    /** Places whose name (or another spelling) starts a word with the query, and buildings matching every word. */
    /**
     * The places and buildings whose names contain the words typed, each word matched at the start of a word
     * ("par" finds Paris and Paray-le-Monial before Saint-Pargoire). A building is found by its own name
     * ("notre dame", "sainte chapelle") or by its name and its town together ("notre dame paris"): typing a
     * town lists the town, not each of its buildings.
     */
    fun searchPlaces(query: String, limit: Int = 80): List<PlaceHit> {
        val words = fold(query).replace(Regex("[^a-z0-9]+"), " ").trim().split(" ").filter { it.isNotEmpty() }
            .map { when (it) { "st" -> "saint"; "ste" -> "sainte"; else -> it } }
        if (words.isEmpty()) return emptyList()
        val args = words.map { "% $it%" }
        val placeRows = db.rawQuery(
            """SELECT id, name, dept, nmention, nfig FROM places WHERE ${words.joinToString(" AND ") { "(' ' || fold) LIKE ?" }}
               ORDER BY fold LIKE ? DESC, nmention + nfig DESC LIMIT ?""",
            (args + "${words.joinToString(" ")}%" + limit.toString()).toTypedArray()
        ).use { c -> buildList { while (c.moveToNext()) add(PlaceHit(placeEntry(c), null)) } }
        val buildingRows = db.rawQuery(
            """SELECT p.id, p.name, p.dept, p.nmention, p.nfig, b.id, b.name, b.nmention, b.nfig FROM buildings b
               JOIN places p ON p.id = b.place WHERE ${words.joinToString(" AND ") { "(' ' || b.fold) LIKE ?" }}
               ORDER BY b.nmention + b.nfig DESC""",
            args.toTypedArray()
        ).use { c ->
            buildList {
                while (c.moveToNext()) {
                    val b = BuildingEntry(c.getInt(5), c.getInt(0), c.getString(1), c.getString(6), c.getInt(7), c.getInt(8))
                    // One word at least in the building's own name: "paris" alone doesn't list Paris's buildings.
                    val own = " " + fold(b.name).replace(Regex("[^a-z0-9]+"), " ")
                    if (words.any { own.contains(" $it") }) add(PlaceHit(placeEntry(c), b))
                }
            }
        }
        // "chartres", "st denis": the towns first, then the buildings; "notre dame paris": the buildings first.
        val typed = words.joinToString(" ")
        val townFirst = words.size == 1 || buildingRows.isEmpty() ||
            placeRows.any { fold(it.place.name).replace(Regex("[^a-z0-9]+"), " ").startsWith(typed) }
        return (if (townFirst) placeRows + buildingRows else buildingRows + placeRows).take(limit)
    }

    fun parts(): List<PartEntry> = db.rawQuery(
        """SELECT p.id, p.name, f.id, f.w, f.h, count(*), sum(a.nfig) FROM parts p JOIN figures f ON f.id = p.figure
           JOIN part_articles pa ON pa.part = p.id JOIN articles a ON a.id = pa.article GROUP BY p.id ORDER BY p.id""", null
    ).use { c ->
        buildList {
            while (c.moveToNext()) add(PartEntry(c.getInt(0), c.getString(1), Block.Figure(c.getInt(2), null, c.getInt(3), c.getInt(4)), c.getInt(5), c.getInt(6)))
        }
    }

    /** Each article's part of the church and its rank there (the order of pipeline/parts.tsv). */
    fun articleParts(): Map<Int, Pair<Int, Int>> = db.rawQuery("SELECT article, part, n FROM part_articles", null).use { c ->
        buildMap { while (c.moveToNext()) put(c.getInt(0), c.getInt(1) to c.getInt(2)) }
    }

    /** The articles of a part, in the order of pipeline/parts.tsv (the main one first), each with its drawings. */
    fun partArticles(part: Int): List<PartArticle> = db.rawQuery(
        """SELECT a.id, a.title, a.nfig FROM part_articles pa JOIN articles a ON a.id = pa.article
           WHERE pa.part = ? ORDER BY pa.n""", arrayOf(part.toString())
    ).use { c -> buildList { while (c.moveToNext()) add(Entry(c.getInt(0), c.getString(1), c.getInt(2))) } }
        .map { e ->
            val figs = if (e.nfig > 0) article(e.id).figures else emptyList()
            PartArticle(e, figs, captions(figs.map { it.id }))
        }

    /** His sentences that call these drawings. */
    fun captions(figures: List<Int>): Map<Int, String> = if (figures.isEmpty()) emptyMap() else db.rawQuery(
        "SELECT figure, caption FROM captions WHERE figure IN (${figures.joinToString(",")})", null
    ).use { c -> buildMap { while (c.moveToNext()) put(c.getInt(0), c.getString(1)) } }

    /** The parts of the church on his ideal cathedral, or null when none is placed. */
    fun partsMap(parts: List<PartEntry>): PartsMap? {
        val byId = parts.associateBy { it.id }
        var fig: Block.Figure? = null
        val points = db.rawQuery(
            """SELECT p.figure, f.w, f.h, p.x, p.y, p.part, pa.article FROM part_points p JOIN figures f ON f.id = p.figure
               LEFT JOIN part_articles pa ON pa.part = p.part AND pa.n = 0 ORDER BY p.rowid""", null
        ).use { c ->
            buildList {
                while (c.moveToNext()) {
                    if (fig == null) fig = Block.Figure(c.getInt(0), "18", c.getInt(1), c.getInt(2))
                    byId[c.getInt(5)]?.let { add(PartPoint(c.getFloat(3), c.getFloat(4), it, if (c.isNull(6)) null else c.getInt(6))) }
                }
            }
        }
        return fig?.let { PartsMap(it, points) }
    }

    /** "Cathédrale Notre-Dame" at "Paris" → "Cathédrale Notre-Dame de Paris"; "Église" at "Thor" → "Église du Thor". */
    private fun whereOf(building: String?, place: String?): String? {
        if (place == null) return building
        val of = when {
            place in withArticle -> withArticle.getValue(place)
            place.first().lowercaseChar() in "aeiouyhàâéèêîôû" -> "d’$place"
            else -> "de $place"
        }
        return if (building == null) place else "$building $of"
    }
    private val withArticle = mapOf("Thor" to "du Thor")

    /** The drawings that carry names to touch, with their names. */
    fun labelledFigures(): List<LabelledFigure> = db.rawQuery(
        """SELECT l.figure, l.n, f.w, f.h, l.source, a.title, l.x, l.y, l.name, l.article, t.title, d.title, d.grp,
                  (SELECT b.name FROM place_figures pf JOIN buildings b ON b.id = pf.building WHERE pf.figure = l.figure LIMIT 1),
                  (SELECT p.name FROM place_figures pf JOIN places p ON p.id = pf.place WHERE pf.figure = l.figure LIMIT 1) FROM labels l
           JOIN labelled d ON d.figure = l.figure JOIN figures f ON f.id = l.figure JOIN articles a ON a.id = l.source
           JOIN articles t ON t.id = l.article ORDER BY d.ord, l.rowid""", null
    ).use { c ->
        val out = LinkedHashMap<Int, LabelledFigure>()
        while (c.moveToNext()) {
            val id = c.getInt(0)
            val lf = out.getOrPut(id) { LabelledFigure(Block.Figure(id, c.getString(1), c.getInt(2), c.getInt(3)), c.getInt(4), c.getString(5), c.getString(11), c.getString(12), emptyList(), whereOf(c.getString(13), c.getString(14))) }
            out[id] = lf.copy(labels = lf.labels + Label(c.getFloat(6), c.getFloat(7), c.getString(8), c.getInt(9), c.getString(10)))
        }
        out.values.toList()
    }

    /** The opening of an article, in his words (shown under a name touched on a drawing). */
    fun intro(article: Int): String? = db.rawQuery("SELECT text FROM intros WHERE article = ?", arrayOf(article.toString()))
        .use { c -> if (c.moveToFirst()) c.getString(0) else null }

    /** A drawing by its file name (the home screen's: Cathédrale, fig. 18). */
    fun figureNamed(name: String): Block.Figure? = db.rawQuery(
        "SELECT id, w, h FROM figures WHERE name = ?", arrayOf(name)
    ).use { c -> if (c.moveToFirst()) Block.Figure(c.getInt(0), null, c.getInt(1), c.getInt(2)) else null }

    fun place(id: Int): Place {
        val (entry, names, lat, lon) = db.rawQuery(
            "SELECT id, name, dept, nmention, nfig, names, lat, lon FROM places WHERE id = ?", arrayOf(id.toString())
        ).use { c ->
            c.moveToFirst()
            val a = JSONArray(c.getString(5) ?: "[]")
            Quad(placeEntry(c), List(a.length()) { a.getString(it) }, if (c.isNull(6)) null else c.getDouble(6), if (c.isNull(7)) null else c.getDouble(7))
        }
        val buildings = db.rawQuery(
            "SELECT id, name, nmention, nfig FROM buildings WHERE place = ? ORDER BY nmention + nfig DESC, name", arrayOf(id.toString())
        ).use { c -> buildList { while (c.moveToNext()) add(BuildingEntry(c.getInt(0), id, entry.name, c.getString(1), c.getInt(2), c.getInt(3))) } }
        val mentions = db.rawQuery(
            """SELECT m.article, a.title, m.building, m.part, m.idx, m.start, m."end", m.snippet, m.hs, m.he
               FROM mentions m JOIN articles a ON a.id = m.article WHERE m.place = ? ORDER BY a.sort_key, m.part, m.idx, m.start""",
            arrayOf(id.toString())
        ).use { c ->
            buildList {
                while (c.moveToNext()) add(Mention(c.getInt(0), c.getString(1), if (c.isNull(2)) null else c.getInt(2), c.getInt(3), c.getInt(4),
                    c.getInt(5), c.getInt(6), c.getString(7), c.getInt(8), c.getInt(9)))
            }
        }
        val figures = db.rawQuery(
            """SELECT pf.figure, pf.n, f.w, f.h, pf.article, a.title, pf.building, pf.caption FROM place_figures pf
               JOIN figures f ON f.id = pf.figure JOIN articles a ON a.id = pf.article WHERE pf.place = ? ORDER BY a.sort_key, pf.figure""",
            arrayOf(id.toString())
        ).use { c ->
            buildList {
                while (c.moveToNext()) add(PlaceFigure(
                    Block.Figure(c.getInt(0), c.getString(1), if (c.isNull(2)) 600 else c.getInt(2), if (c.isNull(3)) 600 else c.getInt(3)),
                    c.getInt(4), c.getString(5), if (c.isNull(6)) null else c.getInt(6), c.getString(7)))
            }
        }
        val centuries = db.rawQuery("SELECT building, article, century FROM centuries WHERE place = ?", arrayOf(id.toString())).use { c ->
            buildMap { while (c.moveToNext()) put((if (c.isNull(0)) null else c.getInt(0)) to c.getInt(1), c.getString(2)) }
        }
        val near = if (lat != null && lon != null) nearby(lat, lon, 7).filter { it.id != id }.take(6) else emptyList()
        return Place(entry, names, lat, lon, buildings, mentions, figures, centuries, near)
    }

    /** The places named in an article, to make them tappable in the text. */
    fun textMentions(article: Int): List<TextMention> = db.rawQuery(
        """SELECT part, idx, start, "end", place FROM mentions WHERE article = ? ORDER BY part, idx, start""", arrayOf(article.toString())
    ).use { c -> buildList { while (c.moveToNext()) add(TextMention(c.getInt(0), c.getInt(1), c.getInt(2), c.getInt(3), c.getInt(4))) } }

    /** The places nearest to a point, with their distance (places without coordinates are left out). */
    fun nearby(lat: Double, lon: Double, limit: Int = 40): List<PlaceEntry> {
        val all = db.rawQuery("SELECT id, name, dept, nmention, nfig, lat, lon FROM places WHERE lat IS NOT NULL", null).use { c ->
            buildList { while (c.moveToNext()) add(placeEntry(c, distanceKm(lat, lon, c.getDouble(5), c.getDouble(6)))) }
        }
        return all.sortedBy { it.distanceKm }.take(limit)
    }

    private data class Quad<A, B, C, D>(val a: A, val b: B, val c: C, val d: D)

    private data class Six(val a: String, val b: Int, val c: Int, val d: String, val e: String, val f: String)

    companion object {
        private const val ASSET = "dictionnaire.db"

        /** Great-circle distance, in kilometres. */
        fun distanceKm(lat1: Double, lon1: Double, lat2: Double, lon2: Double): Double {
            val r = 6371.0
            val dLat = Math.toRadians(lat2 - lat1); val dLon = Math.toRadians(lon2 - lon1)
            val a = Math.sin(dLat / 2).let { it * it } +
                Math.cos(Math.toRadians(lat1)) * Math.cos(Math.toRadians(lat2)) * Math.sin(dLon / 2).let { it * it }
            return 2 * r * Math.asin(Math.sqrt(a))
        }

        fun fold(s: String): String =
            Normalizer.normalize(s.lowercase(), Normalizer.Form.NFD).replace(Regex("\\p{Mn}+"), "")
                .replace("œ", "oe").replace("æ", "ae")

        /** Copies the database out of the APK when this version of the app hasn't yet. Slow: not on the main thread. */
        fun open(context: Context): Dictionary {
            val version = context.packageManager.getPackageInfo(context.packageName, 0).lastUpdateTime
            val file = File(context.noBackupFilesDir, "dictionnaire-$version.db")
            if (!file.exists()) {
                context.noBackupFilesDir.listFiles { f -> f.name.startsWith("dictionnaire-") }?.forEach { it.delete() }
                val tmp = File(file.path + ".tmp")
                context.assets.open(ASSET).use { input -> tmp.outputStream().use { input.copyTo(it) } }
                tmp.renameTo(file)
            }
            return Dictionary(SQLiteDatabase.openDatabase(file.path, null, SQLiteDatabase.OPEN_READONLY))
        }

        private fun parseSpans(a: JSONArray): List<Span> = List(a.length()) { i ->
            val o = a.getJSONObject(i)
            Span(
                text = o.getString("x"),
                italic = o.has("i"), bold = o.has("b"), smallCaps = o.has("sc"), sup = o.has("sup"),
                link = o.optInt("l", 0).takeIf { it > 0 },
                place = o.optString("pl").ifEmpty { null },
                note = o.optInt("n", 0).takeIf { it > 0 },
                figure = o.optInt("lf", 0).takeIf { it > 0 },
                figureCall = o.optInt("ff", 0).takeIf { it > 0 },
            )
        }

        private fun parseBlocks(a: JSONArray): List<Block> = List(a.length()) { i ->
            val o = a.getJSONObject(i)
            when (o.getString("t")) {
                "h" -> Block.Heading(parseSpans(o.getJSONArray("s")))
                "fig" -> Block.Figure(o.getInt("fi"), o.optString("n").ifEmpty { null }, o.optInt("w", 600), o.optInt("h", 600), o.optString("g").ifEmpty { null })
                "hr" -> Block.Rule
                else -> Block.Paragraph(parseSpans(o.getJSONArray("s")), o.optString("al").firstOrNull(), o.has("v"))
            }
        }

        private fun parseNotes(a: JSONArray): List<List<Span>> = List(a.length()) { parseSpans(a.getJSONArray(it)) }
    }
}
