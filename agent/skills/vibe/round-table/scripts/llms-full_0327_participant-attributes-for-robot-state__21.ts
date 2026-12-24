function isTeleopAllowed(participant: RemoteParticipant): boolean {
  const canTeleop = participant.attributes['can_teleop'];

  switch (canTeleop) {
    case 'true':
      return true;
    case 'false':
      return false;
    case undefined:
      throw new Error('Missing permission attribute');
    default:
      throw new Error(
        `Unsupported attribute value '${canTeleop}'`
      );
  }
}

