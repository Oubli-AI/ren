if let Err(e) = api.room().create_room("myroom", Default::default()).await {
    eprintln!("create_room failed: {e}");
}

