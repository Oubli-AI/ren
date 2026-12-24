import 'package:flutter/widgets.dart';
import 'package:livekit_client/livekit_client.dart';

class RobotVideoView extends StatefulWidget {
  const RobotVideoView({required this.robot, super.key});

  final Participant robot;

  @override
  State<RobotVideoView> createState() => _RobotVideoViewState();
}

class _RobotVideoViewState extends State<RobotVideoView> {
  TrackPublication? videoPublication;

  @override
  void initState() {
    super.initState();
    widget.robot.addListener(_onParticipantChanged);
    _onParticipantChanged();
  }

  @override
  void dispose() {
    widget.robot.removeListener(_onParticipantChanged);
    super.dispose();
  }

  void _onParticipantChanged() {
    final subscribedVideos = widget.robot.videoTrackPublications.where((publication) {
      return publication.kind == TrackType.VIDEO &&
          !publication.isScreenShare &&
          publication.subscribed;
    });

    setState(() {
      videoPublication = subscribedVideos.isEmpty || subscribedVideos.first.muted
          ? null
          : subscribedVideos.first;
    });
  }

  @override
  Widget build(BuildContext context) {
    final track = videoPublication?.track;

    return track is VideoTrack
        ? VideoTrackRenderer(track)
        : const SizedBox.shrink();
  }
}

