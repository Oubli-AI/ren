const configUpdates = session.history.items.filter(
  (item) => item.type === 'agent_config_update',
);

for (const item of configUpdates) {
  console.log(item.toolsAdded, item.toolsRemoved, item.instructions);
}

