use strands::Agent;
use strands::vended_plugins::skills::{AgentSkills, AgentSkillsConfig};

let skills = AgentSkills::new(
    AgentSkillsConfig::builder()
        .skills(["./team-skills", "./project-skills"])
        .build(),
);
let _agent = Agent::builder().plugins([skills]).build()?;
