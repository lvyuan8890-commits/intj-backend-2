import sys
import os

# Add backend to path BEFORE importing app
sys.path.append(os.path.join(os.path.dirname(__file__), ".."))

from app.core.config import settings
from zhipuai import ZhipuAI

print(f"Checking GLM_API_KEY...")
if not settings.GLM_API_KEY:
    print("❌ GLM_API_KEY is missing or empty in settings!")
    sys.exit(1)
else:
    print(f"✅ GLM_API_KEY found (starts with {settings.GLM_API_KEY[:5]}...)")

print("Initializing Client...")
try:
    client = ZhipuAI(api_key=settings.GLM_API_KEY)
    print("✅ Client initialized.")
except Exception as e:
    print(f"❌ Client init failed: {e}")
    sys.exit(1)

print("Sending Test Request...")
try:
    response = client.chat.completions.create(
        model="glm-4-flash",
        messages=[
            {"role": "user", "content": "Hello"}
        ]
    )
    print(f"✅ Response received: {response.choices[0].message.content}")
except Exception as e:
    print(f"❌ API Call failed: {e}")
