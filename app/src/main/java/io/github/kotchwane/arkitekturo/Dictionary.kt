package io.github.kotchwane.arkitekturo

import android.content.Context
import android.database.sqlite.SQLiteDatabase
import org.json.JSONArray
import java.io.File
import java.text.Normalizer

/** One line of the alphabetical index; [group]: its letter there in Esperanto ("Ĉ"), null in French (from the title). */
data class Entry(val id: Int, val title: String, val nfig: Int, val group: Char? = null)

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

/**
 * A search result: [snippet] is null for a match on the title. A match in the text carries the words searched
 * ([terms], the last one a prefix) and the language: its snippet is cut from the article when shown
 * ([Dictionary.snippet]), as the search index keeps no copy of the text.
 */
data class Hit(val id: Int, val title: String, val snippet: String?, val terms: List<String>? = null, val eo: Boolean = false)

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
    /** dictionnaire.db mentions.id */
    val id: Int = 0,
    /** 1: a book reference in a note ("Monographie de l’église Saint-Eustache"), shown apart from the passages */
    val kind: Int = 0,
    /** a note: his sentence that calls it (a line of the church catalogue: the church) */
    val ctx: String? = null,
    /** a line of the church catalogue of Église: "Seine · Arrond. de Paris" */
    val cat: String? = null,
    /** a line of the church catalogue: its note, number and text */
    val cnum: Int? = null,
    val cnote: String? = null,
)

/** A drawing of a place, from one of the articles. */
/** A drawing made at a place; [caption]: his sentence that calls it. */
data class PlaceFigure(val figure: Block.Figure, val article: Int, val articleTitle: String, val building: Int?, val caption: String?)

/** A building's summary, written from its French Wikipedia article ([wiki]: the article's title). */
data class Notice(val text: String, val wiki: String?, /** the drawing shown above it */ val figure: Int? = null)

data class Place(
    val entry: PlaceEntry, val otherNames: List<String>, val lat: Double?, val lon: Double?,
    val buildings: List<BuildingEntry>, val mentions: List<Mention>, val figures: List<PlaceFigure>,
    /** The index's centuries, by (building or null, article). */
    val centuries: Map<Pair<Int?, Int>, String> = emptyMap(),
    /** The nearest other places, with their distance. */
    val near: List<PlaceEntry> = emptyList(),
    /** A short summary of some buildings, by building id. */
    val notices: Map<Int, Notice> = emptyMap(),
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
    /** Shown in Esperanto: his French, sentence by sentence (see [Esperanto]); null when shown as he wrote it */
    val original: Original? = null,
    val frenchTitle: String = title,
    /** Original and ready external translation, for languages with short article presentations. */
    val sourceUrl: String? = null,
    val translationUrl: String? = null,
) {
    val figures: List<Block.Figure> get() = blocks.filterIsInstance<Block.Figure>()
}

/**
 * The Dictionnaire raisonné, read from the SQLite database the pipeline builds (pipeline/build_db.py).
 * The database is shipped in the assets and copied out of the APK once per installed version.
 *
 * In Esperanto ([eo], by default the language chosen: [Lang.eo]), what it gives is in Esperanto where the translation
 * has it, from eo.db (pipeline/build_eo_db.py): the articles' titles and their order, his captions, the openings of
 * the articles, the sentences of the places' mentions, the search. English and Russian use [LocalizedContent] for
 * titles, short presentations and search. The names of places stay French, and of buildings their dedication.
 */
class Dictionary private constructor(private val db: SQLiteDatabase, private val eoDb: SQLiteDatabase?) {

    private class EoTitle(val title: String, val key: String, val letter: Char)

    /** The Esperanto titles, by article id. */
    private val eoTitles: Map<Int, EoTitle> by lazy {
        eoDb?.rawQuery("SELECT id, title, sort_key, letter FROM titles", null)?.use { c ->
            buildMap { while (c.moveToNext()) put(c.getInt(0), EoTitle(c.getString(1), c.getString(2), c.getString(3).first())) }
        } ?: emptyMap()
    }

    /** The article ids in the order of the Esperanto list. */
    private val eoOrder: List<Int> by lazy {
        db.rawQuery("SELECT id FROM articles ORDER BY sort_key", null).use { c -> buildList { while (c.moveToNext()) add(c.getInt(0)) } }
            .sortedBy { eoTitles[it]?.key ?: "\uFFFF" }
    }

    private fun title(id: Int, fr: String, eo: Boolean) = when {
        eo -> eoTitles[id]?.title ?: fr
        LocalizedContent.hasSummaries(Lang.code) -> LocalizedContent.title(Lang.code, fr)
        else -> fr
    }
    private fun entry(c: android.database.Cursor, eo: Boolean, i: Int = 0) =
        Entry(c.getInt(i), title(c.getInt(i), c.getString(i + 1), eo), c.getInt(i + 2), if (eo) eoTitles[c.getInt(i)]?.letter else null)
    private fun List<Entry>.inOrder(eo: Boolean) = when {
        eo -> sortedBy { eoTitles[it.id]?.key ?: "\uFFFF" }
        LocalizedContent.hasSummaries(Lang.code) -> sortedWith { a, b ->
            java.text.Collator.getInstance(java.util.Locale.forLanguageTag(Lang.code)).compare(a.title, b.title)
        }
        else -> this
    }

    /** The articles by their French title (the 3D page names them so). */
    fun idsByFrenchTitle(): Map<String, Int> = db.rawQuery("SELECT id, title FROM articles", null).use { c ->
        buildMap { while (c.moveToNext()) put(c.getString(1), c.getInt(0)) }
    }

    /** The Esperanto title of the article of French title [fr], or null. */
    fun esperantoTitle(fr: String): String? = idsByFrench[fr]?.let { eoTitles[it]?.title }
    private val idsByFrench by lazy { idsByFrenchTitle() }

    fun entries(eo: Boolean = Lang.eo): List<Entry> = db.rawQuery("SELECT id, title, nfig FROM articles ORDER BY sort_key", null).use { c ->
        buildList { while (c.moveToNext()) add(entry(c, eo)) }
    }.inOrder(eo)

    fun article(id: Int, eo: Boolean = Lang.eo): Article {
        val (title, vol, page, blocks, notes, key) = db.rawQuery(
            "SELECT title, vol, page, blocks, notes, sort_key FROM articles WHERE id = ?", arrayOf(id.toString())
        ).use { c ->
            c.moveToFirst()
            Six(c.getString(0), c.getInt(1), c.getInt(2), c.getString(3), c.getString(4), c.getString(5))
        }
        val links = db.rawQuery(
            "SELECT a.id, a.title, a.nfig FROM links l JOIN articles a ON a.id = l.dst WHERE l.src = ? ORDER BY a.sort_key",
            arrayOf(id.toString())
        ).use { c -> buildList { while (c.moveToNext()) add(entry(c, eo)) } }.inOrder(eo)
        fun neighbour(sql: String, arg: String) = db.rawQuery(sql, arrayOf(arg)).use { c ->
            if (c.moveToFirst()) entry(c, eo) else null
        }
        val one = "SELECT id, title, nfig FROM articles WHERE id = ?"
        // Translated titles use their own alphabetical order.
        val order = when {
            eo && id in eoTitles -> eoOrder
            !eo && LocalizedContent.hasSummaries(Lang.code) -> entries(false).map { it.id }
            else -> emptyList()
        }
        val at = order.indexOf(id)
        val parsed = parseBlocks(JSONArray(blocks))
        return Article(
            id, title(id, title, eo), vol, page, parsed, parseNotes(JSONArray(notes)), links,
            if (at >= 0) order.getOrNull(at - 1)?.let { neighbour(one, it.toString()) }
            else neighbour("SELECT id, title, nfig FROM articles WHERE sort_key < ? ORDER BY sort_key DESC LIMIT 1", key),
            if (at >= 0) order.getOrNull(at + 1)?.let { neighbour(one, it.toString()) }
            else neighbour("SELECT id, title, nfig FROM articles WHERE sort_key > ? ORDER BY sort_key LIMIT 1", key),
            letters(parsed.filterIsInstance<Block.Figure>().map { it.id }),
            frenchTitle = title,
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
    fun search(query: String, limit: Int = 200, eo: Boolean = Lang.eo): List<Hit> {
        if (eo && eoDb != null) return searchEo(query, limit)
        if (!eo && LocalizedContent.hasSummaries(Lang.code)) return searchLocalized(query, limit)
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
                "SELECT a.id, a.title, matchinfo(search, 'x') FROM search JOIN articles a ON a.id = search.docid WHERE search MATCH ?",
                arrayOf(match)
            ).use { c -> ranked(c, limit) }.filter { seen.add(it.first) }.map { (id, title) -> Hit(id, title, null, words) }
        } catch (e: android.database.sqlite.SQLiteException) {
            android.util.Log.w("Arkitekturo", "search failed: $match", e)
            emptyList()
        }
        return titles + text
    }

    /** Search the translated titles and the short presentations bundled for English and Russian. */
    private fun searchLocalized(query: String, limit: Int): List<Hit> {
        val words = Regex("[\\p{L}\\p{N}]+").findAll(fold(query)).map { it.value }.toList()
        if (words.isEmpty()) return emptyList()
        val typed = words.joinToString(" ")
        val hits = idsByFrench.mapNotNull { (french, id) ->
            val localized = LocalizedContent.of(Lang.code, french) ?: return@mapNotNull null
            val title = fold(localized.title)
            val original = fold(french)
            val summary = LocalizedContent.summary(Lang.code, french).orEmpty()
            when {
                title.startsWith(typed) || original.startsWith(typed) -> 0 to Hit(id, localized.title, null)
                words.all { title.contains(it) || original.contains(it) } -> 1 to Hit(id, localized.title, null)
                words.all { fold(summary).contains(it) } -> 2 to Hit(id, localized.title, summary)
                else -> null
            }
        }
        return hits.sortedWith(compareBy<Pair<Int, Hit>> { it.first }.thenBy { it.second.title }).take(limit).map { it.second }
    }

    /**
     * In Esperanto: the Esperanto titles starting with the query (accents aside: "c" finds "ĉ"; "cx" is "ĉ"), then
     * the French titles starting with it, then the articles whose Esperanto text contains every word.
     */
    private fun searchEo(query: String, limit: Int): List<Hit> {
        val eoDb = eoDb ?: return emptyList()
        val x = query.lowercase().replace(Regex("([cghjsu])x")) { m -> "ĉĝĥĵŝŭ"["cghjsu".indexOf(m.groupValues[1])].toString() }
        val words = Regex("[\\p{L}\\p{N}]+").findAll(x).map { it.value }.toList()
        if (words.isEmpty()) return emptyList()
        fun plain(s: String) = fold(s).replace(Regex("[^a-z0-9 ]"), " ").replace(Regex(" +"), " ").trim()
        val typed = plain(x)
        val seen = mutableSetOf<Int>()
        val titles = eoTitles.entries.filter { plain(it.value.title).startsWith(typed) }.sortedBy { it.value.key }
            .map { Hit(it.key, it.value.title, null) }.onEach { seen.add(it.id) }
        val french = db.rawQuery(
            "SELECT id, title FROM articles WHERE sort_key LIKE ? ESCAPE '\\' ORDER BY sort_key LIMIT 20",
            arrayOf(plain(query).replace("%", "\\%").replace("_", "\\_") + "%")
        ).use { c -> buildList { while (c.moveToNext()) if (seen.add(c.getInt(0))) add(Hit(c.getInt(0), title(c.getInt(0), c.getString(1), true), null)) } }
        val match = words.mapIndexed { i, w -> if (i == words.lastIndex) "body:$w*" else "body:$w" }.joinToString(" ")
        val text = try {
            eoDb.rawQuery("SELECT docid, '', matchinfo(search, 'x') FROM search WHERE search MATCH ?", arrayOf(match))
                .use { c -> ranked(c, limit) }.filter { seen.add(it.first) }
                .map { (id, _) -> Hit(id, eoTitles[id]?.title ?: "", null, words, eo = true) }
        } catch (e: android.database.sqlite.SQLiteException) {
            android.util.Log.w("Arkitekturo", "search failed: $match", e)
            emptyList()
        }
        return titles.take(20) + french + text
    }

    /**
     * The rows (id, title, matchinfo 'x') of a text search, the most matches first, as many as [limit]. The index is
     * contentless (it keeps no copy of the text: the articles have it), so it has matchinfo but no offsets or snippet.
     * 'x' gives, for each phrase and column (title, body), three integers: the first is its matches in this row.
     */
    private fun ranked(c: android.database.Cursor, limit: Int): List<Pair<Int, String>> {
        val rows = ArrayList<Triple<Int, String, Int>>()
        while (c.moveToNext()) {
            val b = java.nio.ByteBuffer.wrap(c.getBlob(2)).order(java.nio.ByteOrder.nativeOrder()).asIntBuffer()
            var hits = 0
            var i = 0
            while (i + 2 < b.limit()) { hits += b.get(i); i += 3 }
            rows.add(Triple(c.getInt(0), c.getString(1), hits))
        }
        return rows.sortedByDescending { it.third }.take(limit).map { it.first to it.second }
    }

    private val texts = object : LinkedHashMap<Pair<Boolean, Int>, String>(64, 0.75f, true) {
        override fun removeEldestEntry(eldest: MutableMap.MutableEntry<Pair<Boolean, Int>, String>?) = size > 12
    }

    /** The text searched of an article (French, or Esperanto from its translation), as the index was given it. */
    private fun searchedText(context: Context, id: Int, eo: Boolean): String? = synchronized(texts) { texts[eo to id] } ?: run {
        val (blocks, notes) = if (eo) {
            val o = runCatching { org.json.JSONObject(context.assets.open("eo/articles/$id.json").bufferedReader().use { it.readText() }) }.getOrNull() ?: return null
            parseBlocks(o.getJSONArray("blocks")) to parseNotes(o.getJSONArray("notes"))
        } else db.rawQuery("SELECT blocks, notes FROM articles WHERE id = ?", arrayOf(id.toString())).use { c ->
            if (!c.moveToFirst()) return null
            parseBlocks(JSONArray(c.getString(0))) to parseNotes(JSONArray(c.getString(1) ?: "[]"))
        }
        val t = buildString {
            blocks.forEach { b -> spansOf(b)?.forEach { if (it.note == null) append(it.text) }; append('\n') }
            notes.forEach { n -> append(n.joinToString(" ") { it.text }); append('\n') }
        }
        synchronized(texts) { texts[eo to id] = t }
        t
    }

    /** The snippet of a match in the text: the words around the most of the words searched, marked with « ». Slow. */
    fun snippet(context: Context, hit: Hit): String? {
        val terms = hit.terms ?: return hit.snippet
        return snippetOf(searchedText(context, hit.id, hit.eo) ?: return null, terms)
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
                    val b = BuildingEntry(c.getInt(5), c.getInt(0), c.getString(1), buildingName(c.getString(6)), c.getInt(7), c.getInt(8))
                    // One word at least in the building's own name: "paris" alone doesn't list Paris's buildings.
                    val own = " " + fold(c.getString(6)).replace(Regex("[^a-z0-9]+"), " ")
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
    fun partArticles(part: Int, eo: Boolean = Lang.eo): List<PartArticle> = db.rawQuery(
        """SELECT a.id, a.title, a.nfig FROM part_articles pa JOIN articles a ON a.id = pa.article
           WHERE pa.part = ? ORDER BY pa.n""", arrayOf(part.toString())
    ).use { c -> buildList { while (c.moveToNext()) add(entry(c, eo)) } }
        .map { e ->
            val figs = if (e.nfig > 0) article(e.id, eo).figures else emptyList()
            PartArticle(e, figs, captions(figs.map { it.id }, eo))
        }

    /** His sentences that call these drawings (in Esperanto, their Esperanto; his French where there is none). */
    fun captions(figures: List<Int>, eo: Boolean = Lang.eo): Map<Int, String> {
        if (figures.isEmpty()) return emptyMap()
        val fr = db.rawQuery(
            "SELECT figure, caption FROM captions WHERE figure IN (${figures.joinToString(",")})", null
        ).use { c -> buildMap { while (c.moveToNext()) put(c.getInt(0), c.getString(1)) } }
        if (!eo || eoDb == null) return fr
        return fr + eoDb.rawQuery("SELECT figure, caption FROM captions WHERE figure IN (${figures.joinToString(",")})", null)
            .use { c -> buildMap { while (c.moveToNext()) put(c.getInt(0), c.getString(1)) } }
    }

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
    private fun whereOf(building: String?, place: String?, eo: Boolean = false): String? {
        if (place == null) return building
        val of = when {
            eo -> "de $place"
            place in withArticle -> withArticle.getValue(place)
            place.first().lowercaseChar() in "aeiouyhàâéèêîôû" -> "d’$place"
            else -> "de $place"
        }
        return if (building == null) place else "$building $of"
    }
    private val withArticle = mapOf("Thor" to "du Thor")

    /**
     * A building's name in the language chosen: in Esperanto its kind is translated and its dedication stays French,
     * as the place names do ("Église Saint-Wulfrand" → "Preĝejo Saint-Wulfrand"). The kinds are the articles'
     * Esperanto headwords where the building is what the article describes, else the translations' terms.
     */
    fun buildingName(name: String, eo: Boolean = Lang.eo): String {
        if (!eo) return name
        if (name.startsWith("Hôtel ")) return "Palaco" + name.substring(5)  // a named mansion: "palaco de Jacques Cœur"
        val kind = kinds.keys.filter { name == it || name.startsWith("$it ") }.maxByOrNull { it.length } ?: return name
        return kinds.getValue(kind) + name.substring(kind.length)
    }
    private val kinds = mapOf(
        "Église" to "Preĝejo", "Cathédrale" to "Katedralo", "Château" to "Kastelo", "Abbaye" to "Abatejo",
        "Maison" to "Domo", "Porte" to "Pordego", "Cloître" to "Klostro", "Palais" to "Palaco", "Chapelle" to "Kapelo",
        "Tour" to "Turo", "Hôtel" to "Urba palaco", "Enceinte" to "Ĉirkaŭmuro", "Donjon" to "Ĉefturo",
        "Évêché" to "Episkopejo", "Salle" to "Halo", "Beffroi" to "Sonorilturo", "Prieuré" to "Priorejo",
        "Hôpital" to "Malsanulejo", "Manoir" to "Sinjordomo", "Pont" to "Ponto", "Collégiale" to "Kanonikara preĝejo",
        "Archevêché" to "Ĉefepiskopejo", "Couvent" to "Monaĥejo", "Hôtel-Dieu" to "Malsanulejo", "Hôtel-dieu" to "Malsanulejo", "Halle" to "Halo",
        "Chartreuse" to "Kartuzio",
    )

    /** The drawings that carry names to touch, with their names. */
    fun labelledFigures(eo: Boolean = Lang.eo): List<LabelledFigure> = db.rawQuery(
        """SELECT l.figure, l.n, f.w, f.h, l.source, a.title, l.x, l.y, l.name, l.article, t.title, d.title, d.grp,
                  (SELECT b.name FROM place_figures pf JOIN buildings b ON b.id = pf.building WHERE pf.figure = l.figure LIMIT 1),
                  (SELECT p.name FROM place_figures pf JOIN places p ON p.id = pf.place WHERE pf.figure = l.figure LIMIT 1) FROM labels l
           JOIN labelled d ON d.figure = l.figure JOIN figures f ON f.id = l.figure JOIN articles a ON a.id = l.source
           JOIN articles t ON t.id = l.article ORDER BY d.ord, l.rowid""", null
    ).use { c ->
        val out = LinkedHashMap<Int, LabelledFigure>()
        while (c.moveToNext()) {
            val id = c.getInt(0)
            val lf = out.getOrPut(id) { LabelledFigure(Block.Figure(id, c.getString(1), c.getInt(2), c.getInt(3)), c.getInt(4), title(c.getInt(4), c.getString(5), eo), c.getString(11), c.getString(12), emptyList(), whereOf(c.getString(13)?.let { buildingName(it, eo) }, c.getString(14), eo)) }
            out[id] = lf.copy(labels = lf.labels + Label(c.getFloat(6), c.getFloat(7), c.getString(8), c.getInt(9), title(c.getInt(9), c.getString(10), eo)))
        }
        out.values.toList()
    }

    /** The opening of an article, in his words (shown under a name touched on a drawing). */
    fun intro(article: Int): String? = intro(article, Lang.eo)
    fun intro(article: Int, eo: Boolean): String? {
        if (!eo && LocalizedContent.hasSummaries(Lang.code)) {
            val french = db.rawQuery("SELECT title FROM articles WHERE id = ?", arrayOf(article.toString()))
                .use { c -> if (c.moveToFirst()) c.getString(0) else null } ?: return null
            return LocalizedContent.summary(Lang.code, french)
        }
        return (if (eo && eoDb != null) eoDb else db)
            .rawQuery("SELECT text FROM intros WHERE article = ?", arrayOf(article.toString()))
            .use { c -> if (c.moveToFirst()) c.getString(0) else null }
    }

    fun place(id: Int, eo: Boolean = Lang.eo): Place {
        val (entry, names, lat, lon) = db.rawQuery(
            "SELECT id, name, dept, nmention, nfig, names, lat, lon FROM places WHERE id = ?", arrayOf(id.toString())
        ).use { c ->
            c.moveToFirst()
            val a = JSONArray(c.getString(5) ?: "[]")
            Quad(placeEntry(c), List(a.length()) { a.getString(it) }, if (c.isNull(6)) null else c.getDouble(6), if (c.isNull(7)) null else c.getDouble(7))
        }
        val buildings = db.rawQuery(
            "SELECT id, name, nmention, nfig FROM buildings WHERE place = ? ORDER BY nmention + nfig DESC, name", arrayOf(id.toString())
        ).use { c -> buildList { while (c.moveToNext()) add(BuildingEntry(c.getInt(0), id, entry.name, buildingName(c.getString(1), eo), c.getInt(2), c.getInt(3))) } }
        val mentions = db.rawQuery(
            """SELECT m.article, a.title, m.building, m.part, m.idx, m.start, m."end", m.snippet, m.hs, m.he, m.id,
                      m.kind, m.ctx, m.cat, m.cnum, m.cnote
               FROM mentions m JOIN articles a ON a.id = m.article WHERE m.place = ? ORDER BY a.sort_key, m.part, m.idx, m.start""",
            arrayOf(id.toString())
        ).use { c ->
            buildList {
                while (c.moveToNext()) add(Mention(c.getInt(0), title(c.getInt(0), c.getString(1), eo), if (c.isNull(2)) null else c.getInt(2), c.getInt(3), c.getInt(4),
                    c.getInt(5), c.getInt(6), c.getString(7), c.getInt(8), c.getInt(9), c.getInt(10),
                    c.getInt(11), c.getString(12), c.getString(13), if (c.isNull(14)) null else c.getInt(14), c.getString(15)))
            }
        }.let { if (eo) esperantoMentions(it).sortedBy { m -> eoTitles[m.article]?.key ?: "\uFFFF" } else it }
        val figures = db.rawQuery(
            """SELECT pf.figure, pf.n, f.w, f.h, pf.article, a.title, pf.building, pf.caption FROM place_figures pf
               JOIN figures f ON f.id = pf.figure JOIN articles a ON a.id = pf.article WHERE pf.place = ? ORDER BY a.sort_key, pf.figure""",
            arrayOf(id.toString())
        ).use { c ->
            buildList {
                while (c.moveToNext()) add(PlaceFigure(
                    Block.Figure(c.getInt(0), c.getString(1), if (c.isNull(2)) 600 else c.getInt(2), if (c.isNull(3)) 600 else c.getInt(3)),
                    c.getInt(4), title(c.getInt(4), c.getString(5), eo), if (c.isNull(6)) null else c.getInt(6), c.getString(7)))
            }
        }.let { if (eo) esperantoFigures(id, it).sortedBy { f -> eoTitles[f.article]?.key ?: "\uFFFF" } else it }
        val centuries = db.rawQuery("SELECT building, article, century FROM centuries WHERE place = ?", arrayOf(id.toString())).use { c ->
            buildMap { while (c.moveToNext()) put((if (c.isNull(0)) null else c.getInt(0)) to c.getInt(1), c.getString(2)) }
        }
        val near = if (lat != null && lon != null) nearby(lat, lon, 7).filter { it.id != id }.take(6) else emptyList()
        return Place(entry, names, lat, lon, buildings, mentions, figures, centuries, near, notices(buildings.map { it.id }, eo))
    }

    /** The summaries of [ids] (in Esperanto only those translated). */
    private fun notices(ids: List<Int>, eo: Boolean): Map<Int, Notice> {
        if (ids.isEmpty()) return emptyMap()
        val q = ids.joinToString(",")
        val fr = db.rawQuery("SELECT building, text, wiki, figure FROM notices WHERE building IN ($q)", null)
            .use { c -> buildMap { while (c.moveToNext()) put(c.getInt(0), Notice(c.getString(1), c.getString(2), if (c.isNull(3)) null else c.getInt(3))) } }
        if (!eo) return fr
        val eoDb = eoDb ?: return emptyMap()
        return eoDb.rawQuery("SELECT building, text FROM notices WHERE building IN ($q)", null)
            .use { c -> buildMap { while (c.moveToNext()) put(c.getInt(0), Notice(c.getString(1), fr[c.getInt(0)]?.wiki, fr[c.getInt(0)]?.figure)) } }
    }

    /** [ms] with their sentences in Esperanto, and the place's characters in the Esperanto text (for the focus). */
    private fun esperantoMentions(ms: List<Mention>): List<Mention> {
        val eoDb = eoDb ?: return ms
        if (ms.isEmpty()) return ms
        val eo = HashMap<Int, Mention>()
        ms.chunked(500).forEach { chunk ->
            eoDb.rawQuery("SELECT id, snippet, hs, he, start, \"end\", ctx, cat, cnote FROM mentions WHERE id IN (${chunk.joinToString(",") { it.id.toString() }})", null).use { c ->
                val byId = chunk.associateBy { it.id }
                while (c.moveToNext()) byId[c.getInt(0)]?.let { m ->
                    eo[m.id] = m.copy(snippet = c.getString(1), hs = c.getInt(2), he = c.getInt(3), start = c.getInt(4), end = c.getInt(5),
                        ctx = c.getString(6), cat = c.getString(7) ?: m.cat, cnote = c.getString(8))
                }
            }
        }
        return ms.map { eo[it.id] ?: it }
    }

    /** The drawings of place [place] with their captions in Esperanto. */
    private fun esperantoFigures(place: Int, fs: List<PlaceFigure>): List<PlaceFigure> {
        val eoDb = eoDb ?: return fs
        val own = eoDb.rawQuery("SELECT figure, caption FROM place_captions WHERE place = ?", arrayOf(place.toString()))
            .use { c -> buildMap { while (c.moveToNext()) put(c.getInt(0), c.getString(1)) } }
        val general = captions(fs.filter { it.caption != null && it.figure.id !in own }.map { it.figure.id }, true)
        return fs.map { f -> if (f.caption == null) f else f.copy(caption = own[f.figure.id] ?: general[f.figure.id] ?: f.caption) }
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
        private fun spansOf(b: Block): List<Span>? = when (b) { is Block.Paragraph -> b.spans; is Block.Heading -> b.spans; else -> null }

        /**
         * As SQLite's snippet(search, '«', '»', '…', 1, 14): fourteen words of [text] around the most of [terms]
         * (accents and case aside; the last term a prefix), the words found between « », "…" where it is cut.
         */
        internal fun snippetOf(text: String, terms: List<String>, size: Int = 14): String? {
            val keys = terms.map { fold(it) }
            // The words, by hand: Regex.findAll copies the whole text at every word found (Android's ICU matcher), and
            // on the longest articles, a few rows at once filled the memory and the app was killed.
            val starts = ArrayList<Int>(); val ends = ArrayList<Int>(); val hits = ArrayList<Int>()
            var i = 0
            while (i < text.length) {
                if (!Character.isLetterOrDigit(text[i])) { i++; continue }
                val st = i
                while (i < text.length && Character.isLetterOrDigit(text[i])) i++
                val w = fold(text.substring(st, i))
                starts.add(st); ends.add(i)
                hits.add(keys.indices.firstOrNull { k -> if (k == keys.lastIndex) w.startsWith(keys[k]) else w == keys[k] } ?: -1)
            }
            val n = starts.size
            if (n == 0) return null
            var best = -1; var bestScore = -1
            val seen = BooleanArray(keys.size)
            for (m in 0 until n) {
                if (hits[m] < 0) continue
                val s = (m - 3).coerceIn(0, maxOf(0, n - size))
                seen.fill(false); var inside = 0
                for (j in s until minOf(n, s + size)) if (hits[j] >= 0) { inside++; seen[hits[j]] = true }
                val score = seen.count { it } * 1000 + inside
                if (score > bestScore) { best = s; bestScore = score }
                if (bestScore >= keys.size * 1000 + size) break
            }
            if (best < 0) return null
            val end = minOf(n, best + size) - 1
            return buildString {
                if (best > 0) append('…')
                var at = if (best > 0) starts[best] else 0
                for (j in best..end) {
                    append(text, at, starts[j])
                    if (hits[j] >= 0) append('«').append(text, starts[j], ends[j]).append('»') else append(text, starts[j], ends[j])
                    at = ends[j]
                }
                if (end < n - 1) append('…') else append(text, at, text.length)
            }.replace(SPACES, " ").trim()
        }
        private val SPACES = Regex("\\s+")

        private const val ASSET = "dictionnaire.db"
        private const val EO_ASSET = "eo.db"

        /** Great-circle distance, in kilometres. */
        fun distanceKm(lat1: Double, lon1: Double, lat2: Double, lon2: Double): Double {
            val r = 6371.0
            val dLat = Math.toRadians(lat2 - lat1); val dLon = Math.toRadians(lon2 - lon1)
            val a = Math.sin(dLat / 2).let { it * it } +
                Math.cos(Math.toRadians(lat1)) * Math.cos(Math.toRadians(lat2)) * Math.sin(dLon / 2).let { it * it }
            return 2 * r * Math.asin(Math.sqrt(a))
        }

        fun fold(s: String): String =
            if (s.all { it < '\u0080' }) s.lowercase()   // most words: no accents to take off, and much faster
            else Normalizer.normalize(s.lowercase(), Normalizer.Form.NFD).replace(MARKS, "").replace("œ", "oe").replace("æ", "ae")
        private val MARKS = Regex("\\p{Mn}+")

        /** Copies the databases out of the APK when this version of the app hasn't yet. Slow: not on the main thread. */
        fun open(context: Context): Dictionary {
            val version = context.packageManager.getPackageInfo(context.packageName, 0).lastUpdateTime
            fun copied(asset: String, prefix: String): File {
                val file = File(context.noBackupFilesDir, "$prefix-$version.db")
                if (!file.exists()) {
                    context.noBackupFilesDir.listFiles { f -> f.name.startsWith("$prefix-") }?.forEach { it.delete() }
                    val tmp = File(file.path + ".tmp")
                    context.assets.open(asset).use { input -> tmp.outputStream().use { input.copyTo(it) } }
                    tmp.renameTo(file)
                }
                return file
            }
            val main = copied(ASSET, "dictionnaire")
            // the Esperanto (pipeline/build_eo_db.py); without it, everything shows in French
            val eo = runCatching { SQLiteDatabase.openDatabase(copied(EO_ASSET, "esperanto").path, null, SQLiteDatabase.OPEN_READONLY) }.getOrNull()
            return Dictionary(SQLiteDatabase.openDatabase(main.path, null, SQLiteDatabase.OPEN_READONLY), eo)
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

        internal fun parseBlocks(a: JSONArray): List<Block> = List(a.length()) { i ->
            val o = a.getJSONObject(i)
            when (o.getString("t")) {
                "h" -> Block.Heading(parseSpans(o.getJSONArray("s")))
                "fig" -> Block.Figure(o.getInt("fi"), o.optString("n").ifEmpty { null }, o.optInt("w", 600), o.optInt("h", 600), o.optString("g").ifEmpty { null })
                "hr" -> Block.Rule
                else -> Block.Paragraph(parseSpans(o.getJSONArray("s")), o.optString("al").firstOrNull(), o.has("v"))
            }
        }

        internal fun parseNotes(a: JSONArray): List<List<Span>> = List(a.length()) { parseSpans(a.getJSONArray(it)) }
    }
}
