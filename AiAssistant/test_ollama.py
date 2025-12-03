import requests
import json

url = "http://localhost:8000/assistant/"  # URL de votre API Django
data = {
    "prompt": "Patient avec fièvre et maux de tête"
}

response = requests.post(url, json=data)
print("Status Code:", response.status_code)
print("Response:", response.json())