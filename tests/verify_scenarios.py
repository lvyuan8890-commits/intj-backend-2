import requests
import time

API_URL = "http://localhost:8000/api/v1/training/scenario/generate"
TOKEN = "test_token_placeholder" #  Assuming we have auto-login or mock auth in test environment or verify_chat.py logic

# Since we don't have easy token access here without login flow, let's reuse verify_chat.py's login logic if possible
# Or better, just check if the previous verify_chat.py can be adapted.

# Let's create a dedicated test script that logs in and pulls scenarios
import sys
import os

# Add parent dir to path to import app modules if needed, but requests is easier
# We will use the existing test pattern

def test_scenario_randomization():
    print("🧪 Testing Scenario Randomization...")
    
    # login first to get token
    login_url = "http://localhost:8000/api/v1/auth/login"
    # Using default test credentials if they exist, or creating a temp user
    # Based on previous interactions, we might just use the one from verified tests
    # Let's assume standard test user: test@example.com / password123 
    # If not exists, we might need to register. 
    # For simplicity, let's try to verify with the existing verify_chat.py approach which might mock or use a known user
    
    # Actually, let's just use a simple script that assumes the server is running and we can access it.
    # We will try to register a random user to ensure fresh state
    
    import random
    import time
    rand_id = random.randint(10000, 99999) + int(time.time())
    email = f"scenario_test_{rand_id}@example.com"
    password = "password123"
    
    # Register
    reg_res = requests.post("http://localhost:8000/api/v1/auth/register", json={
        "username": f"user_{rand_id}", 
        "email": email,
        "password": password,
        "full_name": "Scenario Tester"
    })
    
    if reg_res.status_code == 200:
        print(f"✅ Registered {email}")
    else:
        # Try login if already exists
        print(f"ℹ️ Register failed (maybe exists), trying login...")
        
    # Login
    login_res = requests.post("http://localhost:8000/api/v1/auth/login", data={
        "username": f"user_{rand_id}", 
        "password": password
    })
    
    if login_res.status_code != 200:
        print(f"❌ Login failed: {login_res.text}")
        return
        
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    
    titles = set()
    print("\n🔄 Generating 5 scenarios...")
    for i in range(5):
        try:
            res = requests.post(API_URL, headers=headers)
            if res.status_code == 200:
                data = res.json()
                title = data.get("title", "Unknown")
                print(f"   [{i+1}] {title}")
                titles.add(title)
            else:
                print(f"   [{i+1}] ❌ Error: {res.status_code}")
        except Exception as e:
            print(f"   [{i+1}] ❌ Exception: {e}")
        time.sleep(0.5)
        
    print("\n📊 Summary:")
    print(f"   Unique scenarios found: {len(titles)}")
    if len(titles) > 1:
        print("   ✅ Randomization working!")
    else:
        print("   ⚠️ Only one scenario found (could be bad luck or broken logic)")

if __name__ == "__main__":
    test_scenario_randomization()
