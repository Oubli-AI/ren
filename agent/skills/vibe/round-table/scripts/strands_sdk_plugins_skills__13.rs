use strands::Agent;
use strands::vended_plugins::skills::{AgentSkills, AgentSkillsConfig, Skill, SkillConfig};

async fn update(plugin: &AgentSkills, agent: &Agent) -> strands::Result<Vec<String>> {
    let summarize = Skill::new(SkillConfig {
        name: "summarize".into(),
        description: "Summarize long documents".into(),
        instructions: Some("Read the document and produce a concise summary...".into()),
        ..SkillConfig::default()
    });
    let mut available = plugin.get_available_skills(Some(agent.local())).await;
    available.push(summarize);
    plugin.set_available_skills(available);
    Ok(plugin.get_activated_skills(agent.local()))
}

fn plugin() -> AgentSkills {
    AgentSkills::new(AgentSkillsConfig::builder().skills(["./skills/"]).build())
}
