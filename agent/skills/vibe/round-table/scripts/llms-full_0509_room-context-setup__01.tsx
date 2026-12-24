import * as React from 'react';
import { RoomContext } from '@livekit/components-react';
import { Room } from 'livekit-client';

const MyLiveKitApp = () => {
  const [room] = useState(() => new Room({}));
  
  // You can manage room connection lifecycle here
  useEffect(() => {
    room.connect('your-server-url', 'your-token');
    return () => {
      room.disconnect();
    };
  }, [room]);

  return (
    <RoomContext.Provider value={room}>
      {/* Your components go here */}
    </RoomContext.Provider>
  );
};

