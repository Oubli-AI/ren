import { Skill } from '@strands-agents/sdk/vended-plugins/skills'

// Create directly
const skill = new Skill({
  name: 'code-review',
  description: 'Review code for best practices and bugs',
  instructions: 'Review the provided code. Check for...',
})

// Parse from SKILL.md content
const parsed = Skill.fromContent(
  '---\n' +
    'name: code-review\n' +
    'description: Review code for best practices\n' +
    '---\n' +
    'Review the provided code. Check for...\n'
)

// Load from a specific directory
const loaded = Skill.fromFile('./skills/code-review')

// Load all skills from a parent directory
const skills = Skill.fromDirectory('./skills/')
