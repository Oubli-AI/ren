fn is_teleop_allowed(participant: &RemoteParticipant) -> Result<bool> {
    let attributes = participant.attributes();
    let can_teleop = attributes.get("can_teleop")
        .context("Missing permission attribute")?;

    match can_teleop.as_str() {
        "true" => Ok(true),
        "false" => Ok(false),
        other => Err(anyhow!("Unsupported attribute value '{other}'")),
    }
}

