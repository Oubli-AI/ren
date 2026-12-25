/* Every state the voice screen has, in the order they are met. Each is what the panel is told to be; `for` is how long it stays in the story. */
const ASKED = 'Hey Oubli, call Maya and see if we can move the pitch to 5.', CALLING = 'Calling Maya now. I’ll ask you before I move anything.'
const HELLO = 'Hi Maya, it’s Oubli, calling for Alex. Could the pitch move to five?', YES = 'Five works. Tell Alex to go.', ASK = 'Maya says five works. Update the calendar event?'
const call = { call: 1, head: 'On the phone with Maya', mic: 'off', clock: '3:06' }, small = true

export const LINES = [['you', '3:05', ASKED], ['oubli', '3:05', CALLING], ['call', 'Call with Maya · 0:24'], ['oubli', '3:06', HELLO], ['maya', '3:06', YES], ['oubli', '3:06', ASK]]

export const STATES = [
  { id: 'ready', group: 'Talking', name: 'Ready', for: 3.4, look: 'idle', word: 'Say “Hey Oubli” or tap', mic: 'ready', clock: '3:04', say: ['oubli', 'Good afternoon. What can I take off your mind?', 0.1], heard: 0 },
  { id: 'listening', group: 'Talking', name: 'Listening', for: 5, look: 'listening', word: 'Listening', mic: 'on', say: ['you', ASKED, 0.27], loud: 3.7, heard: 0 },
  { id: 'thinking', group: 'Talking', name: 'Thinking', for: 1.5, look: 'thinking', word: 'Thinking', mic: 'stop', say: ['you', ASKED, 0], heard: 1 },
  { id: 'speaking', group: 'Talking', name: 'Speaking', for: 3.6, look: 'speaking', word: 'Speaking', mic: 'stop', say: ['oubli', CALLING, 0.21], loud: 2.6, heard: 2 },
  { id: 'calling', group: 'On the phone', name: 'Calling', for: 4, look: 'thinking', word: 'Calling', ...call, clock: '3:05', head: 'Oubli', ring: 1, say: ['oubli', 'Maya Chen', 0.12], aside: 'Asking if the pitch can move to five', heard: 2 },
  { id: 'oubli', group: 'On the phone', name: 'Oubli talking', for: 5, look: 'speaking', word: 'Oubli', ...call, turn: -1, since: 2, say: ['oubli', HELLO, 0.25], loud: 3.7, heard: 3 },
  { id: 'maya', group: 'On the phone', name: 'Maya talking', for: 3.4, look: 'listening', word: 'Maya', ...call, turn: 1, since: 20, say: ['maya', YES, 0.29], loud: 2, heard: 4 },
  { id: 'ended', group: 'On the phone', name: 'Call ended', for: 1.9, look: 'thinking', word: 'Call ended', ...call, head: 'Oubli', over: 1, mic: 'quiet', say: ['oubli', 'Maya Chen', 0.1], aside: '0:24', heard: 5 },
  { id: 'hold', group: 'On the phone', name: 'On hold', look: 'idle', word: 'On hold', ...call, head: 'On the phone with Bay Dental', with: 'dental', over: 0.5, clock: '3:18', since: 732, say: ['oubli', 'I’ll stay on the line.', 0.16], aside: 'You’ll hear from me when somebody picks up.', heard: 0 },
  { id: 'away', group: 'On the phone', name: 'No answer', look: 'speaking', word: 'Speaking', mic: 'quiet', clock: '3:06', card: 'away', show: 1, say: ['oubli', 'Maya didn’t pick up.\nTry her again?', 0.18, small], heard: 2 },
  { id: 'approve', group: 'Your say', name: 'Approve', for: 5.2, look: 'listening', word: 'Say “Approve” or tap', mic: 'quiet', clock: '3:06', card: 'maya', show: 1, say: ['oubli', ASK, 0.18, small], tap: 4.7, heard: 6 },
  { id: 'approved', group: 'Your say', name: 'Approved', for: 4.2, look: 'speaking', word: 'Speaking', mic: 'stop', clock: '3:07', card: 'maya', show: 1, done: 1, say: ['oubli', 'Done. The pitch is at five.', 0.18, small], loud: 1.4, heard: 6 },
  { id: 'later', group: 'Your say', name: 'Not now', look: 'speaking', word: 'Speaking', mic: 'stop', clock: '3:07', card: 'maya', show: 1, done: 1, answer: 'no', say: ['oubli', 'Okay. The pitch stays at four.', 0.18, small], loud: 1.6, heard: 6 },
  { id: 'request', group: 'Your say', name: 'Anything else', look: 'listening', word: 'Say “Approve” or tap', mic: 'quiet', clock: '3:52', card: 'text', show: 1, say: ['oubli', 'Want me to let Sam know?', 0.18, small], heard: 0 },
  { id: 'transcript', group: 'More', name: 'Transcript open', look: 'idle', word: 'Say “Hey Oubli” or tap', mic: 'ready', clock: '3:07', open: 1, heard: 6 },
  { id: 'typing', group: 'More', name: 'Typing', look: 'idle', word: 'Typing', mic: 'off', type: 1, typed: 'Text Sam I’m on my way', say: ['oubli', 'What can I take off your mind?', 0.1, small], heard: 0 },
  { id: 'sharing', group: 'More', name: 'Sharing your screen', look: 'speaking', word: 'Speaking', mic: 'stop', sharing: 'Sharing your screen', say: ['oubli', 'I can see the invoice. The total is on page two.', 0.2], loud: 2.4, heard: 0 },
  { id: 'muted', group: 'More', name: 'Muted', look: 'asleep', word: 'Muted', mic: 'off', say: ['oubli', 'I’m not listening.', 0.16], aside: 'Tap the microphone when you want me.', heard: 2 },
  { id: 'missed', group: 'More', name: 'Didn’t catch that', look: 'listening', word: 'Listening', mic: 'on', say: ['oubli', 'Sorry, say that once more?', 0.18], heard: 0 },
  { id: 'offline', group: 'More', name: 'No connection', look: 'asleep', word: 'No connection', mic: 'off', say: ['oubli', 'I lost the connection.', 0.16], aside: 'Nothing was sent or changed.', offer: 'Try again', heard: 2 },
  { id: 'nomic', group: 'More', name: 'Microphone off', look: 'idle', word: 'Microphone off', mic: 'off', say: ['oubli', 'I can’t hear you yet.', 0.16], offer: 'Turn on the microphone', heard: 0 },
]
