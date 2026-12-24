import 'dart:convert';

import 'package:livekit_client/livekit_client.dart';

Future<void> publishControlFrame({
  required Room room,
  required int sequenceNumber,
  required Map<String, num> controlValues,
  required String controlLeaseId,
  required String robotIdentity,
}) async {
  final frame = {
    'sequence_number': sequenceNumber,
    'timestamp': DateTime.now().millisecondsSinceEpoch,
    'control_values': controlValues,
    'control_lease_id': controlLeaseId,
  };

  await room.localParticipant.publishData(
    utf8.encode(jsonEncode(frame)),
    reliable: false,
    destinationIdentities: [robotIdentity],
    topic: 'robot.control',
  );
}

await publishControlFrame(
  room: room,
  sequenceNumber: 1,
  controlValues: {'steering': 0.5, 'throttle': 0.5},
  controlLeaseId: 'lease_7f3a',
  robotIdentity: 'robot',
);

