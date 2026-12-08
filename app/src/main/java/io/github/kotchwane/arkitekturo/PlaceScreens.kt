package io.github.kotchwane.arkitekturo

import android.Manifest
import android.annotation.SuppressLint
import android.content.Context
import android.content.pm.PackageManager
import android.location.Location
import android.location.LocationManager
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.ExperimentalFoundationApi
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyListScope
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.filled.LocationOn
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.FilterChip
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.material3.TopAppBar
import androidx.compose.material3.TopAppBarDefaults
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.SpanStyle
import androidx.compose.ui.text.buildAnnotatedString
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.withStyle
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.core.content.ContextCompat
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.suspendCancellableCoroutine
import kotlinx.coroutines.withContext
import kotlinx.coroutines.withTimeoutOrNull
import kotlin.coroutines.resume

fun mentionsLabel(n: Int) = if (n == 1) "1 mention" else "$n mentions"
fun drawingsLabel(n: Int) = if (n == 1) "1 dessin" else "$n dessins"

/** The places, A to Z, with "Autour de moi" on top: the location is asked for only when that button is tapped. */
@OptIn(ExperimentalFoundationApi::class)
fun LazyListScope.placesList(
    places: List<PlaceEntry>,
    nearby: NearbyState,
    onNearby: () -> Unit,
    onPlace: (Int) -> Unit,
) {
    item(key = "near") { NearbyCard(nearby, onNearby, onPlace) }
    places.groupBy { Dictionary.fold(it.name).first().uppercaseChar() }.forEach { (letter, list) ->
        item(key = "p$letter") { LetterHeader(letter) }
        items(list, key = { "p${it.id}" }) { p -> PlaceRow(p) { onPlace(p.id) } }
    }
}

@Composable
fun LetterHeader(letter: Char) {
    Text(
        letter.toString(), fontFamily = Garamond, fontWeight = FontWeight.SemiBold, fontSize = 22.sp,
        color = MaterialTheme.colorScheme.primary,
        modifier = Modifier.fillMaxWidth().background(MaterialTheme.colorScheme.background).padding(horizontal = 20.dp, vertical = 4.dp),
    )
}

@Composable
fun PlaceRow(p: PlaceEntry, buildingName: String? = null, onClick: () -> Unit) {
    Row(
        Modifier.fillMaxWidth().clickable(onClick = onClick).heightIn(min = 52.dp).padding(horizontal = 20.dp, vertical = 8.dp),
        verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        Column(Modifier.weight(1f)) {
            Text(
                if (buildingName != null) "$buildingName · ${p.name}" else p.name,
                fontFamily = Garamond, fontSize = 20.sp, maxLines = 2,
            )
            val sub = listOfNotNull(p.distanceKm?.let { formatKm(it) }, p.dept).joinToString(" · ")
            if (sub.isNotEmpty()) Text(sub, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
        }
        Text(
            listOfNotNull(mentionsLabel(p.mentions).takeIf { p.mentions > 0 }, drawingsLabel(p.figures).takeIf { p.figures > 0 }).joinToString("\n"),
            style = MaterialTheme.typography.labelMedium, color = MaterialTheme.colorScheme.onSurfaceVariant,
            textAlign = androidx.compose.ui.text.style.TextAlign.End,
        )
    }
}

fun formatKm(km: Double) = if (km < 10) "%.1f km".format(java.util.Locale.FRANCE, km) else "${km.toInt()} km"

// ---- near me -----------------------------------------------------------------------------------------

sealed interface NearbyState {
    data object Idle : NearbyState
    data object Locating : NearbyState
    data object Denied : NearbyState
    data object Unavailable : NearbyState
    data class Found(val places: List<PlaceEntry>) : NearbyState
}

@Composable
private fun NearbyCard(state: NearbyState, onNearby: () -> Unit, onPlace: (Int) -> Unit) {
    val colors = MaterialTheme.colorScheme
    Column(Modifier.fillMaxWidth().padding(vertical = 8.dp)) {
        val pad = Modifier.padding(horizontal = 20.dp)  // the place rows have their own
        when (state) {
            NearbyState.Idle, NearbyState.Denied, NearbyState.Unavailable -> {
                OutlinedButton(onClick = onNearby, modifier = pad) {
                    Icon(Icons.Filled.LocationOn, contentDescription = null, modifier = Modifier.size(18.dp))
                    Spacer(Modifier.width(8.dp)); Text("Autour de moi")
                }
                Text(
                    when (state) {
                        NearbyState.Denied -> "Sans l’accès à la position, chercher le lieu par son nom."
                        NearbyState.Unavailable -> "Position introuvable pour le moment (localisation désactivée ?)."
                        else -> "La position sert seulement à trier les lieux par distance ; elle ne quitte pas le téléphone."
                    },
                    style = MaterialTheme.typography.bodySmall, color = colors.onSurfaceVariant, modifier = pad.padding(top = 4.dp),
                )
            }
            NearbyState.Locating -> Row(pad, verticalAlignment = Alignment.CenterVertically) {
                CircularProgressIndicator(Modifier.size(18.dp), strokeWidth = 2.dp); Spacer(Modifier.width(12.dp)); Text("Recherche de la position…")
            }
            is NearbyState.Found -> {
                Text("Autour de moi", style = MaterialTheme.typography.titleSmall, color = colors.onSurfaceVariant, modifier = pad)
                state.places.take(8).forEach { p -> PlaceRow(p) { onPlace(p.id) } }
                HorizontalDivider(pad.padding(top = 8.dp), color = colors.outlineVariant)
            }
        }
    }
}

/** Asks for the coarse location (town level is enough) and returns the places nearest to it. */
@Composable
fun rememberNearby(dictionary: Dictionary): Pair<NearbyState, () -> Unit> {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    var state by remember { mutableStateOf<NearbyState>(NearbyState.Idle) }
    fun locate() {
        state = NearbyState.Locating
        scope.launch {
            val loc = currentLocation(context)
            state = if (loc == null) NearbyState.Unavailable
            else NearbyState.Found(withContext(Dispatchers.IO) { dictionary.nearby(loc.latitude, loc.longitude) })
        }
    }
    val launcher = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) { granted ->
        if (granted) locate() else state = NearbyState.Denied
    }
    return state to {
        if (ContextCompat.checkSelfPermission(context, Manifest.permission.ACCESS_COARSE_LOCATION) == PackageManager.PERMISSION_GRANTED) locate()
        else launcher.launch(Manifest.permission.ACCESS_COARSE_LOCATION)
    }
}

/** One fix from the platform's location service (no Google services: works on de-Googled phones).
 *  Every enabled provider is asked at once (fused, network, GPS); the first answer wins. */
@SuppressLint("MissingPermission")
private suspend fun currentLocation(context: Context): Location? {
    val lm = context.getSystemService(Context.LOCATION_SERVICE) as LocationManager
    val providers = lm.getProviders(true).filter { it != LocationManager.PASSIVE_PROVIDER }
    val recent = providers.mapNotNull { lm.getLastKnownLocation(it) }
        .filter { System.currentTimeMillis() - it.time < 2 * 60_000 }.maxByOrNull { it.time }
    if (recent != null) return recent
    val fresh = withTimeoutOrNull(30_000) {
        suspendCancellableCoroutine<Location> { cont ->
            val listener = object : android.location.LocationListener {
                override fun onLocationChanged(location: Location) {
                    lm.removeUpdates(this)
                    if (cont.isActive) cont.resume(location)
                }
                @Deprecated("Deprecated in Java") override fun onStatusChanged(p: String?, s: Int, e: android.os.Bundle?) {}
                override fun onProviderDisabled(provider: String) {}
                override fun onProviderEnabled(provider: String) {}
            }
            cont.invokeOnCancellation { lm.removeUpdates(listener) }
            for (pr in providers) lm.requestLocationUpdates(pr, 0L, 0f, listener, android.os.Looper.getMainLooper())
        }
    }
    return fresh ?: providers.mapNotNull { lm.getLastKnownLocation(it) }.maxByOrNull { it.time }
}
