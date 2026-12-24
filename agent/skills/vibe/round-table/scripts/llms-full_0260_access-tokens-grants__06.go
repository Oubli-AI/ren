import (
  "time"

  "github.com/livekit/protocol/auth"
)

func getSubscribeOnlyToken(apiKey, apiSecret, room, identity string) (string, error) {
  at := auth.NewAccessToken(apiKey, apiSecret)

  videoGrant := &auth.VideoGrant{
    RoomJoin: true,
    Room:     room,
  }
  videoGrant.SetCanSubscribe(true)
  videoGrant.SetCanPublish(false)
  videoGrant.SetCanPublishData(false)

  at.SetVideoGrant(videoGrant).
    SetIdentity(identity).
    SetValidFor(time.Hour)

  return at.ToJWT()
}

