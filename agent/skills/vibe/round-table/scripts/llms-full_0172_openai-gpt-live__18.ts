const live = this.duplexSession;
if (!(live instanceof openai.realtime.GPTLiveSession)) {
  throw new Error('Expected GPTLiveSession');
}

// thinking: silent context, which the model uses only if it becomes relevant
live.appendThinking('The caller is a Priority Plus member.');

// commentary: the model acts on this immediately, in its own words
live.appendCommentary('Tell the caller their delivery window just moved to Friday.');

// instructions: developer guidance for the rest of the session
live.appendInstructions('Confirm the delivery address before you book anything.');

