require 'livekit'

lkapi = LiveKit::LiveKitAPI.new
output = LiveKit::Proto::DirectFileOutput.new(
  filepath: "{room_name}/{track_id}",
  azure: LiveKit::Proto::AzureBlobUpload.new(
    account_name: "account",
    account_key: "account-key",
    container_name: "container"
  )
)

lkapi.egress.start_track_egress("my-room", output, "TR_TRACK_ID")

