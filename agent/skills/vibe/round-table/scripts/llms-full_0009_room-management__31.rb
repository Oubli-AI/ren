begin
  lkapi.room.create_room('myroom')
rescue LiveKit::ServerError => e
  puts "#{e.code}: #{e.message}"
end

