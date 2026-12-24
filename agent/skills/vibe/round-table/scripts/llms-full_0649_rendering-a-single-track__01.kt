import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import io.livekit.android.compose.state.rememberTracks
import io.livekit.android.room.track.Track
import io.livekit.android.util.flow

@Composable
fun CityVideoRenderer() {
    val trackRefs = rememberTracks(listOf(Track.Source.CAMERA))
    val tokyoCamTrackRef = trackRefs.find { trackRef ->
        trackRef.participant::name.flow.collectAsState().value == "tokyo"
    }

    // ...
}

