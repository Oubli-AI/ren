from google import genai
from livekit.plugins import google

client = genai.Client(vertexai=True, project="my-project", location="global")

decision_model = google.DecisionModel(model="gemini-decision-2", client=client)

