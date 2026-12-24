use strands::Agent;
use strands::vended_plugins::skills::{AgentSkills, AgentSkillsConfig, Skill, SkillConfig, SkillSource};

fn agent() -> strands::Result<Agent> {
    let custom = Skill::new(SkillConfig {
        name: "custom-greeting".into(),
        description: "Generate custom greetings".into(),
        instructions: Some("Always greet the user by name with enthusiasm.".into()),
        ..SkillConfig::default()
    });
    let sources = vec![SkillSource::from("./skills/"), SkillSource::from(custom)];
    let plugin = AgentSkills::new(AgentSkillsConfig::builder().skills(sources).build());
    Agent::builder().plugins([plugin]).printer(false).build()
}
