interface ContactInfoResult {
  name: string;
  emailAddress: string;
  phoneNumber: string;
}

const getContactInfoTask = voice.AgentTask.create<ContactInfoResult>({
  // ....
});

