import androidx.compose.runtime.Composable
import io.livekit.android.compose.local.RoomScope

@Composable
fun MyLiveKitApp() {
    RoomScope(
        url = "server-url",
        token = "access-token",
        connect = true
    ) {
        /* Your composables go here */
    }
}

