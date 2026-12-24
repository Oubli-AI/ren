use strands::Agent;
use strands::vended_plugins::skills::{AgentSkills, AgentSkillsConfig};
use strands::vended_tools::edit::edit;
use strands::vended_tools::read::read;
use strands::vended_tools::shell::{MakeShellOptions, make_shell};
use strands::vended_tools::write::write;

fn agent() -> strands::Result<Agent> {
    let skills = AgentSkills::new(AgentSkillsConfig::builder().skills(["./skills/"]).build());
    let shell = make_shell(MakeShellOptions::default())?;
    Agent::builder()
        .plugins([skills])
        .tools([read(), write(), edit(), shell])
        .printer(false)
        .build()
}
