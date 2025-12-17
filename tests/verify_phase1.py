import asyncio
import sys
import os
import aiohttp
import json

# Adjust path to find app
sys.path.append(os.path.join(os.path.dirname(__file__), ".."))

async def test_chat():
    url = "http://localhost:8000/api/v1/intj/chat"
    
    scenarios = [
        {
            "name": "Te Deficit Test",
            "message": "我想赚钱，但是不知道怎么做，感觉好难啊，每天都很焦虑。",
            "expected_deficit": "Te_Deficit"
        },
        {
            "name": "Ni Deficit Test",
            "message": "我觉得生活像白开水一样没意思，我看不到未来的方向，很迷茫。",
            "expected_deficit": "Ni_Deficit"
        },
        {
            "name": "Fi Resistance Test",
            "message": "别跟我讲道理，你根本不懂我的感受！烦死了！",
            "expected_deficit": "Fi_Resistance"
        }
    ]
    
    async with aiohttp.ClientSession() as session:
        for scenario in scenarios:
            print(f"\n--- Testing: {scenario['name']} ---")
            payload = {
                "user_id": "test_verify_phase1",
                "message": scenario['message']
            }
            try:
                async with session.post(url, json=payload) as resp:
                    if resp.status != 200:
                        print(f"Error: {resp.status} - {await resp.text()}")
                        continue
                    
                    data = await resp.json()
                    print(f"Response: {data['text'][:100]}...")
                    
                    # Verify Analysis
                    analysis = data.get("analysis")
                    if analysis:
                        print(f"Detected Deficit: {analysis.get('primary_deficit')}")
                        if analysis.get('primary_deficit') == scenario['expected_deficit']:
                             print("✅ PASS")
                        else:
                             print(f"❌ FAIL: Expected {scenario['expected_deficit']}, got {analysis.get('primary_deficit')}")
                    else:
                        print("❌ FAIL: No analysis field in response")
                        
            except Exception as e:
                print(f"Request Failed: {e}")

if __name__ == "__main__":
    # If server is running
    try:
        if sys.platform == 'win32':
            asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
        asyncio.run(test_chat())
    except Exception as e:
        print(f"Main Error: {e}")
