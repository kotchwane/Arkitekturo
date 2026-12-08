package io.github.kotchwane.arkitekturo

import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.Home
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.LocalContentColor
import androidx.compose.runtime.Composable
import androidx.compose.runtime.compositionLocalOf
import androidx.compose.ui.graphics.Color

/** Back to the home screen (the index), from any depth; provided by the activity. */
val LocalGoHome = compositionLocalOf<(() -> Unit)?> { null }

/** The Home button of every top bar. */
@Composable
fun HomeButton(tint: Color = LocalContentColor.current) {
    val goHome = LocalGoHome.current ?: return
    IconButton(onClick = goHome) { Icon(Icons.Outlined.Home, contentDescription = "Accueil", tint = tint) }
}
