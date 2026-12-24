import { Agent } from '@strands-agents/sdk'
import { AgentSkills, Skill } from '@strands-agents/sdk/vended-plugins/skills'

// Single skill directory
const plugin = new AgentSkills({
  skills: ['./skills/pdf-processing'],
})

// Parent directory loads all child directories
// containing SKILL.md
const pluginFromDir = new AgentSkills({
  skills: ['./skills/'],
})

// Mixed sources
const pluginMixed = new AgentSkills({
  skills: [
    './skills/pdf-processing',
    './skills/',
    new Skill({
      name: 'custom-greeting',
      description: 'Generate custom greetings',
      instructions: 'Always greet the user by name with enthusiasm.',
    }),
  ],
})

const agent = new Agent({
  model,
  plugins: [pluginMixed],
})
