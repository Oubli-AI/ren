use livekit_api::services::LiveKitApi;
use livekit_protocol::CreateAgentDispatchRequest;

let api = LiveKitApi::new("https://my-livekit-host")?;
let dispatch = api
    .agent_dispatch()
    .create_dispatch(CreateAgentDispatchRequest {
        room: "my-room".to_string(),
        agent_name: "test-agent".to_string(),
        metadata: "{\"user_id\": \"12345\"}".to_string(),
        ..Default::default()
    })
    .await?;
println!("created dispatch {:?}", dispatch);

let dispatches = api.agent_dispatch().list_dispatch("my-room").await?;
println!("there are {} dispatches in my-room", dispatches.len());

