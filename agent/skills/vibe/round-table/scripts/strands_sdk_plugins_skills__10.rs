use strands::vended_plugins::skills::{Skill, SkillConfig, SkillLoadOptions};

fn load() -> strands::Result<Vec<Skill>> {
    let direct = Skill::new(SkillConfig {
        name: "code-review".into(),
        description: "Review code for best practices and bugs".into(),
        instructions: Some("Review the provided code. Check for...".into()),
        ..SkillConfig::default()
    });
    let parsed = Skill::from_content(
        "---\nname: code-review\ndescription: Review code for best \
         practices\n---\nReview the provided code. Check for...\n",
        SkillLoadOptions::default(),
    )?;
    let loaded = Skill::from_file("./skills/code-review", SkillLoadOptions::default())?;
    let mut skills = Skill::from_directory("./skills/", SkillLoadOptions::default())?;
    skills.extend([direct, parsed, loaded]);
    Ok(skills)
}
