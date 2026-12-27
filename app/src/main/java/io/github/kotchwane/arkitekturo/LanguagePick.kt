package io.github.kotchwane.arkitekturo

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.safeDrawingPadding
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

/** The first launch after a fresh install: the four languages, with the original first. */
@Composable
fun LanguagePick(phoneLanguage: String, onPick: (language: String) -> Unit) {
    val choices = listOf("Français (original)" to "fr", "Esperanto" to "eo", "English" to "en", "Русский" to "ru")
    val question = when (phoneLanguage) {
        "eo" -> "Elektu vian lingvon"
        "en" -> "Choose your language"
        "ru" -> "Выберите язык"
        else -> "Choisissez votre langue"
    }
    Box(Modifier.fillMaxSize().background(MaterialTheme.colorScheme.background).safeDrawingPadding(), contentAlignment = Alignment.Center) {
        Column(Modifier.widthIn(max = 360.dp).padding(horizontal = 32.dp), horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.Center) {
            Text(question, fontFamily = Garamond, fontSize = 28.sp, fontWeight = FontWeight.SemiBold, textAlign = TextAlign.Center,
                color = MaterialTheme.colorScheme.onBackground)
            Spacer(Modifier.height(32.dp))
            for ((label, language) in choices) {
                OutlinedButton(onClick = { onPick(language) }, shape = RoundedCornerShape(28.dp), modifier = Modifier.fillMaxWidth().padding(vertical = 6.dp)) {
                    Text(label, fontFamily = Garamond, fontSize = 21.sp, fontWeight = FontWeight.SemiBold,
                        color = MaterialTheme.colorScheme.onBackground, modifier = Modifier.padding(vertical = 6.dp))
                }
            }
        }
    }
}
