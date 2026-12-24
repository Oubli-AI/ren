room.ActiveSpeakersChanged += (speakers) =>
{
    foreach (var speaker in speakers)
    {
        Debug.Log($"{speaker.Identity} is speaking");
    }
};

