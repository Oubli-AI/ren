const MyApp = () => {
  const [room] = useState(() => new Room());
  
  useEffect(() => {
    room.connect('server-url', 'user-access-token');
    return () => room.disconnect();
  }, [room]);

  return (
    <RoomContext.Provider value={room}>
      {/* Components that need room context */}
      <ConnectionState />
    </RoomContext.Provider>
  );
};

