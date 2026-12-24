public class MyObject : MonoBehaviour
{
    public Room Room;

    IEnumerator Start()
    {
        Room = new Room();
        var c = Room.Connect("<your LiveKit server URL>", "<generate a token>");
        yield return c;

        if (!c.IsError) {
            // Connected
        }
    }
}

