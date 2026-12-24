use livekit_session::{Session, SessionOptions};
use livekit_token_source::{development_token_server, TokenSourceFetchOptions};

let token_source = development_token_server("<your development token server id>");
let fetch_options = TokenSourceFetchOptions::new().with_agent_name("my-agent");
let session_options = SessionOptions::new_configurable_source(token_source, fetch_options);
let session = Session::new(session_options);

// Start the session
session.start().await?;

// End the session
session.end().await;

