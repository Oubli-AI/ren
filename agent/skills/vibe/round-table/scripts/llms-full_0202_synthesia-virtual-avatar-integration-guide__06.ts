await avatar.swapAvatar('2d1e1b5f-8ce0-4c3f-b0d3-9c4a1a6e5f77');
await avatar.swapAvatar('default'); // back to the first ID
await avatar.swapAvatar('2d1e1b5f-8ce0-4c3f-b0d3-9c4a1a6e5f77', { timeout: 5000 }); // wait up to 5 seconds

