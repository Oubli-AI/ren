use livekit::e2ee::{
    key_provider::{KeyProvider, KeyProviderOptions},
    E2eeOptions, EncryptionType,
};
use livekit::prelude::RoomOptions;
use livekit_session::{Session, SessionOptions};
use livekit_token_source::{development_token_server, TokenSourceFetchOptions};

let token_source = development_token_server("<your development token server id>");
let fetch_options = TokenSourceFetchOptions::new().with_agent_name("my-agent");

let key_provider =
    KeyProvider::with_shared_key(KeyProviderOptions::default(), b"your-shared-key".to_vec());
let mut room_options = RoomOptions::default();
room_options.encryption = Some(E2eeOptions { encryption_type: EncryptionType::Gcm, key_provider });

let session_options = SessionOptions::new_configurable_source(token_source, fetch_options)
    .with_room_options(room_options);
let session = Session::new(session_options);

session.start().await?;

