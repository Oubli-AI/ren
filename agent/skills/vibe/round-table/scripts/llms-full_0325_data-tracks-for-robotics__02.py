track = await room.local_participant.publish_data_track(
    name="rgb_sensor"
)

sensor = MyRgbSensor(sensor_config)

# Maintain ~30 FPS publish rate.
while track.is_published():
    await asyncio.sleep(1 / 30)
    reading = sensor.latest_reading()

    frame = rtc.DataTrackFrame(
        payload=reading.value,  # 3 bytes
        user_timestamp=reading.timestamp,
    )
    track.try_push(frame)

