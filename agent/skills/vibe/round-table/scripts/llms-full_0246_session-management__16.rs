let fetch_options = TokenSourceFetchOptions::new()
    .with_agent_name("my-agent")
    .with_deployment("staging");
let session_options = SessionOptions::new_configurable_source(token_source, fetch_options);
let session = Session::new(session_options);

