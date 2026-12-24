let robot_identity = ParticipantIdentity("robot-1".to_string());

let robot = room
    .remote_participants()
    .get(&robot_identity)
    .context("Robot has not joined the room")?;

let attributes = robot.attributes();
let state = attributes
    .get("operation_state")
    .context("Robot has not published its state")?;

println!("Initial robot state: {state}");

