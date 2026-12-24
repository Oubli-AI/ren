import requests

url = "https://api.deepgram.com/v2/speak"

querystring = {"expressivity":"1","model":"flux-alexis-en","speed":"1.05"}

payload = { "text": "Your appointment is confirmed for 3pm tomorrow." }
headers = {
    "Authorization": "Token <apiKey>",
    "Content-Type": "application/json"
}

response = requests.post(url, json=payload, headers=headers, params=querystring)

print(response.json())
