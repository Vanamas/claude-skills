package TODO.your.package

import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.displayCutout
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.navigationBars
import androidx.compose.foundation.layout.safeContent
import androidx.compose.foundation.layout.safeDrawing
import androidx.compose.foundation.layout.statusBars
import androidx.compose.foundation.layout.systemBars
import androidx.compose.foundation.layout.systemGestures
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.platform.LocalLayoutDirection
import TODO.your.sizeclass.LocalWindowSizeClass
import io.github.aakira.napier.Napier

// TEMPORARY measuring probe. Never commit. Fix the package and the size-class import.
@Composable
fun AdaptiveProbe() {
    val density = LocalDensity.current
    val dir = LocalLayoutDirection.current
    val sc = LocalWindowSizeClass.current
    val insets = listOf(
        "systemBars" to WindowInsets.systemBars,
        "statusBars" to WindowInsets.statusBars,
        "navigationBars" to WindowInsets.navigationBars,
        "displayCutout" to WindowInsets.displayCutout,
        "safeDrawing" to WindowInsets.safeDrawing,
        "safeContent" to WindowInsets.safeContent,
        "systemGestures" to WindowInsets.systemGestures,
    )
    BoxWithConstraints(Modifier.fillMaxSize()) {
        val line = buildString {
            append("window=").append(maxWidth.value.toInt()).append('x').append(maxHeight.value.toInt())
            append(" class=").append(sc.width).append('/').append(sc.height)
            insets.forEach { (name, i) ->
                fun dp(px: Int) = with(density) { px.toDp().value.toInt() }
                append(' ').append(name).append("=L").append(dp(i.getLeft(density, dir)))
                append(",T").append(dp(i.getTop(density)))
                append(",R").append(dp(i.getRight(density, dir)))
                append(",B").append(dp(i.getBottom(density)))
            }
        }
        LaunchedEffect(line) { Napier.i("ADAPTIVE_PROBE $line") }
    }
}
