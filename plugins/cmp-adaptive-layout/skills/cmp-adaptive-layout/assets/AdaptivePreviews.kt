// Annotate one stateless screen composable per screen, not every component: each entry renders once.
package TODO.your.designsystem

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.tooling.preview.AndroidUiModes.UI_MODE_NIGHT_YES
import androidx.compose.ui.tooling.preview.AndroidUiModes.UI_MODE_TYPE_NORMAL
import androidx.compose.ui.tooling.preview.Preview
import androidx.compose.ui.unit.dp

/** Every window class the matrix covers, one annotation. */
@Preview(name = "Phone", group = "phone", widthDp = 411, heightDp = 891, showBackground = true)
@Preview(name = "Phone landscape", group = "phone", widthDp = 891, heightDp = 411, showBackground = true)
@Preview(name = "Small phone landscape", group = "phone", widthDp = 800, heightDp = 360, showBackground = true)
@Preview(name = "Tablet", group = "tablet", widthDp = 800, heightDp = 1280, showBackground = true)
@Preview(name = "Tablet landscape", group = "tablet", widthDp = 1280, heightDp = 800, showBackground = true)
@Preview(
    name = "Dark",
    group = "theme",
    widthDp = 411,
    heightDp = 891,
    uiMode = UI_MODE_NIGHT_YES or UI_MODE_TYPE_NORMAL,
)
@Preview(name = "Font 200 %", group = "font", widthDp = 411, heightDp = 891, fontScale = 2f, showBackground = true)
annotation class PreviewAdaptiveWindows

/** iPhone Duo window sizes. Size only: see [DuoPreviewFrame]. */
@Preview(name = "Duo open", group = "duo", widthDp = 951, heightDp = 669, showBackground = true)
@Preview(name = "Duo open portrait", group = "duo", widthDp = 669, heightDp = 951, showBackground = true)
@Preview(name = "Duo closed", group = "duo", widthDp = 466, heightDp = 678, showBackground = true)
@Preview(name = "Duo closed landscape", group = "duo", widthDp = 678, heightDp = 466, showBackground = true)
annotation class PreviewDuoWindows

private val duoCameraColumn = 84.dp
private val duoTopInset = 82.dp
private val duoHomeIndicator = 34.dp
private val duoFold = 40.dp
private val duoOpenMinSide = 900.dp
private val guideColor = Color(0x66FF0000)

/**
 * Draws the Duo over a preview, by window size: content padded as the safe area would, the camera
 * inset and the fold marked in red. A picture of the geometry, not a simulation. It runs on the host,
 * so it cannot show inset bugs or how the app really renders on iOS. The Simulator stays the proof.
 */
@Composable
fun DuoPreviewFrame(
    modifier: Modifier = Modifier,
    content: @Composable () -> Unit,
) {
    BoxWithConstraints(modifier.fillMaxSize()) {
        val openPortrait = maxHeight >= duoOpenMinSide
        val openLandscape = maxWidth >= duoOpenMinSide
        Box(
            Modifier.fillMaxSize().padding(
                top = if (openPortrait) duoTopInset else 0.dp,
                end = if (openPortrait) 0.dp else duoCameraColumn,
                bottom = duoHomeIndicator,
            ),
        ) { content() }
        if (openPortrait) {
            Box(
                Modifier
                    .align(Alignment.TopCenter)
                    .height(duoTopInset)
                    .fillMaxWidth()
                    .background(guideColor),
            )
            Box(
                Modifier
                    .align(Alignment.Center)
                    .height(duoFold)
                    .fillMaxWidth()
                    .background(guideColor),
            )
        } else {
            Box(
                Modifier
                    .align(Alignment.TopEnd)
                    .width(duoCameraColumn)
                    .fillMaxHeight()
                    .background(guideColor),
            )
        }
        if (openLandscape) {
            Box(
                Modifier
                    .align(Alignment.TopCenter)
                    .width(duoFold)
                    .fillMaxHeight()
                    .background(guideColor),
            )
        }
    }
}
