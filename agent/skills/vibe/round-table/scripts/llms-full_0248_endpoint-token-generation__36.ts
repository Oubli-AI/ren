async function canJoinRoom(user: User, roomName: string): Promise<boolean> {
  return roomName === `support-${user.id}`;
}

