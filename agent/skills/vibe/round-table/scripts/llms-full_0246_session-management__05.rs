use futures::StreamExt;
use livekit_session::SessionEvent;

// session.messages() is the message history,
// session.subscribe() returns the event stream
let mut events = session.subscribe();
tokio::spawn(async move {
    while let Some(event) = events.next().await {
        if let SessionEvent::MessageUpserted(message) = event {
            // Transcripts update as they grow. Print each once it's complete
            if message.is_final {
                println!("{}: {}", message.participant_identity.as_str(), message.text);
            }
        }
    }
});

session.send_text("Hello!").await?;

