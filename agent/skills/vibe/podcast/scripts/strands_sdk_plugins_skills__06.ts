import { Agent } from '@strands-agents/sdk'
import { AgentSkills } from '@strands-agents/sdk/vended-plugins/skills'
import { bash } from '@strands-agents/sdk/vended-tools/bash'
import { fileEditor } from '@strands-agents/sdk/vended-tools/file-editor'

const plugin = new AgentSkills({
  skills: ['./skills/'],
})

const agent = new Agent({
  model,
  plugins: [plugin],
  tools: [bash, fileEditor],
})
