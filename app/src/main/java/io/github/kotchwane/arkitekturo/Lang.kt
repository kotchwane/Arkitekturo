package io.github.kotchwane.arkitekturo

import android.app.LocaleManager
import android.content.Context
import android.content.res.Resources
import android.os.Build
import android.os.LocaleList
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue

/**
 * The app's language, asked on the first launch and changed in Settings or Android's "App languages".
 * French is the original. Esperanto has the complete article translations; English and Russian have translated
 * interfaces, titles and short, attributed article presentations. Missing interface texts fall back to French.
 */
object Lang {
    val supported = listOf("fr", "eo", "en", "ru")
    var code by mutableStateOf("fr")
        private set
    val eo: Boolean get() = code == "eo"
    private var table: Map<String, String> = emptyMap()
    private fun prefs(context: Context) = context.getSharedPreferences("appearance", Context.MODE_PRIVATE)

    /** The first launch after a fresh install: the language not chosen yet ([LanguagePick] asks). */
    var asking by mutableStateOf(false)
        private set

    fun load(context: Context) {
        val p = prefs(context)
        val system = systemChoice(context)
        val saved = p.getString("language", null)?.takeIf { it in supported }
            ?: if (p.getBoolean("eo", false)) "eo" else "fr"
        val hasChoice = p.contains("language") || p.contains("eo")
        when {
            system != null -> saveChoice(context, system)
            !hasChoice && freshInstall(context) -> asking = true
            !hasChoice -> saveChoice(context, "fr")
        }
        code = system ?: saved
        table = read(context, code)
        LocalizedContent.load(context)
    }

    fun setLanguage(context: Context, language: String) {
        if (language !in supported) return
        table = read(context, language)
        LocalizedContent.load(context)
        code = language
        asking = false
        saveChoice(context, language)
        if (Build.VERSION.SDK_INT >= 33) context.getSystemService(LocaleManager::class.java)?.applicationLocales =
            LocaleList.forLanguageTags(language)
    }

    fun setEo(context: Context, on: Boolean) = setLanguage(context, if (on) "eo" else "fr")

    private fun saveChoice(context: Context, language: String) {
        prefs(context).edit().putString("language", language).putBoolean("eo", language == "eo").apply()
    }

    /** Android's "App languages" changed while the app ran (the activity takes locale changes itself). */
    fun syncSystem(context: Context) {
        systemChoice(context)?.let { if (it != code || asking) setLanguage(context, it) }
    }

    private fun systemChoice(context: Context): String? {
        if (Build.VERSION.SDK_INT < 33) return null
        val locales = context.getSystemService(LocaleManager::class.java)?.applicationLocales ?: return null
        return (if (locales.isEmpty) null else locales[0].language)?.takeIf { it in supported }
    }

    private fun freshInstall(context: Context): Boolean = runCatching {
        val info = context.packageManager.getPackageInfo(context.packageName, 0)
        info.firstInstallTime == info.lastUpdateTime
    }.getOrDefault(false)

    /** The phone's own language (not the app's). */
    fun phoneLanguage(): String = Resources.getSystem().configuration.locales[0].language

    /** The current translation of [fr], for the 3D page, which asks for its own words. */
    fun translation(fr: String): String? = if (code == "fr") null else table[fr] ?: LocalizedContent.term(code, fr)

    /** French texts asked for in another language and not in the tables (since the start). */
    val missing = mutableSetOf<String>()

    fun tr(fr: String): String {
        if (code == "fr") return fr
        return table[fr] ?: LocalizedContent.term(code, fr) ?: fr.also { if (fr.isNotBlank()) missing.add(fr) }
    }

    private fun read(context: Context, language: String): Map<String, String> = runCatching {
        context.assets.open("$language.tsv").bufferedReader().useLines { lines ->
            lines.filter { it.isNotBlank() && !it.startsWith("#") }.mapNotNull { l ->
                val tab = l.indexOf('\t'); if (tab < 0) null else l.substring(0, tab) to l.substring(tab + 1).replace("\\n", "\n")
            }.toMap()
        }
    }.getOrDefault(emptyMap())
}

/** [fr] in the chosen language. Read in composition, so a change of language redraws what shows it. */
fun tr(fr: String): String = Lang.tr(fr)

/** A template ("Tome %s", "%d dessins") in the chosen language, then filled. */
fun tr(fr: String, vararg args: Any): String = Lang.tr(fr).format(*args)

/** "1 dessin" / "%d dessins", in the chosen language: [one] for 1, [many] (with %d) otherwise. */
fun count(n: Int, one: String, many: String): String = if (n == 1) tr(one) else tr(many, n)

/** Kept for the existing phone-language test and first-launch wording. */
fun askInEsperanto(phoneLanguage: String): Boolean = phoneLanguage == "eo"
