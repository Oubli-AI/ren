// 1. Initialize the key provider with your externally distributed shared key
let key_provider = KeyProvider::with_shared_key(
    KeyProviderOptions::default(),
    YOUR_SHARED_KEY
);

// 2. Configure room options with E2EE
let mut options = RoomOptions::default();
options.encryption = E2eeOptions {
    key_provider,
    encryption_type: EncryptionType::Gcm
}.into();

// 3. Connect to the room
let (room, _) = Room::connect(url, token, options).await?;

// 4. Enable E2EE for all local tracks
room.e2ee_manager().set_enabled(true);

