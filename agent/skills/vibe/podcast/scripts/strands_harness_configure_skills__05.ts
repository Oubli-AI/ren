// npm install @strands-agents/sdk
import { Agent } from '@strands-agents/sdk'
import { AgentSkills } from '@strands-agents/sdk/vended-plugins/skills'

const plugin = new AgentSkills({ skills: ['./team-skills', './project-skills'] })
const agent = new Agent({ plugins: [plugin] })
