import { Agent } from '@strands-agents/sdk'
import { AgentSkills, Skill } from '@strands-agents/sdk/vended-plugins/skills'

const plugin = new AgentSkills({
  skills: ['./skills/pdf-processing'],
})
const agent = new Agent({ model, plugins: [plugin] })

// View available skills
const available = await plugin.getAvailableSkills()
for (const skill of available) {
  console.log(`${skill.name}: ${skill.description}`)
}

// Add a new skill at runtime
const newSkill = new Skill({
  name: 'summarize',
  description: 'Summarize long documents',
  instructions: 'Read the document and produce a concise summary...',
})
plugin.setAvailableSkills([...available, newSkill])

// Replace all skills
plugin.setAvailableSkills(['./skills/new-set/'])

// Check which skills the agent has activated
const activated = plugin.getActivatedSkills(agent)
console.log(`Activated skills: ${activated}`)
