room.TrackSubscribed += (track, publication, participant) =>
{
    publication.SetEnabled(false);
};

