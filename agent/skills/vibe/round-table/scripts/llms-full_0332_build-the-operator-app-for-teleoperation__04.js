const encoder = new TextEncoder();
const controlTrack = await room.localParticipant.publishDataTrack({
  name: 'robot.control',
});

let sequenceNumber = 0;

function publishControlFrame(controlValues, controlLeaseId) {
  const frame = {
    sequence_number: ++sequenceNumber,
    timestamp: Date.now(),
    control_values: controlValues,
    control_lease_id: controlLeaseId,
  };

  controlTrack.tryPush({
    payload: encoder.encode(JSON.stringify(frame)),
  });
}

publishControlFrame(
  { steering: 0.5, throttle: 0.5 },
  'lease_7f3a',
);

