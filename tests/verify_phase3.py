# -*- coding: utf-8 -*-
"""
Phase 3 Verification Script
Test GLM-4 Intelligence and Edge-TTS
"""

import asyncio
import os
import sys

# Ensure backend root is in path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import aiohttp
from app.services.actor_agent import actor_agent
from app.services.critic_agent import StrategicAnalysis, CognitiveDistortion
from app.services.tts_service import tts_service

async def test_glm4_intelligence():
    print("\n🧠 Testing GLM-4 Intelligence...")
    
    # Mock Analysis
    analysis = StrategicAnalysis(
        emotional_state="Anxious",
        risk_level="Medium",
        distortions=[CognitiveDistortion(
            name="Catastrophizing", 
            evidence="This project is doomed", 
            explanation="Predicting the worst possible outcome"
        )]
    )
    
    user_input = "我觉得这个项目肯定要完蛋了，我们赶不上截止日期的。"
    
    print(f"   Input: {user_input}")
    print("   Analysis:", analysis)
    print("   Streaming Response:")
    
    chunks = []
    async for chunk in actor_agent.generate_response(user_input, analysis):
        print(chunk, end="", flush=True)
        chunks.append(chunk)
    print("\n")
    
    full_text = "".join(chunks)
    if len(full_text) > 20 and "INTJ" not in full_text: # GLM-4 might not mention INTJ explicitly but should follow style
        print("   ✅ Response generated successfully.")
        return True
    else:
        print(f"   ⚠️ Response seems short or empty: {len(full_text)} chars")
        return len(full_text) > 0

async def test_tts_generation():
    print("\n🗣️ Testing TTS Generation...")
    
    # Debug: List voices
    try:
        print("   Checking available voices...")
        voices = await tts_service.get_voices()
        voice_names = [v['ShortName'] for v in voices]
        print(f"   Found {len(voices)} voices. Examples: {voice_names[:3]}")
        
        if "zh-CN-YunxiNeural" not in voice_names:
             print("   ⚠️ Default voice 'zh-CN-YunxiNeural' not found!")
             if voice_names:
                 voice = voice_names[0] # Fallback
                 print(f"   Using fallback: {voice}")
             else:
                 print("   ❌ No voices available (Network issue?)")
                 return False
        
    except Exception as e:
        print(f"   ❌ Failed to list voices: {e}")

    text = "逻辑是检验真理的唯一标准。"
    voice = "zh-CN-YunxiNeural"
    
    print(f"   Generating audio for: '{text}'")
    
    try:
        url = await tts_service.generate_audio(text, voice)
        print(f"   Audio URL: {url}")
        
        # Verify file exists
        # URL is /static/audio_cache/uuid.mp3
        # File is backend/static/audio_cache/uuid.mp3
        
        filename = os.path.basename(url)
        filepath = os.path.join("static", "audio_cache", filename)
        
        if os.path.exists(filepath):
            size = os.path.getsize(filepath)
            print(f"   ✅ File created: {filepath} ({size} bytes)")
            return True
        else:
            print(f"   ❌ File not found at {filepath}")
            return False
            
    except Exception as e:
        print(f"   ❌ TTS Failed: {e}")
        return False

async def main():
    print("🚀 Starting Phase 3 Verification")
    
    glm_ok = await test_glm4_intelligence()
    tts_ok = await test_tts_generation()
    
    print("-" * 30)
    if glm_ok and tts_ok:
        print("🎉 Phase 3 Verified Successfully!")
    else:
        print("⚠️ Verification Verification Failed.")

if __name__ == "__main__":
    loop = asyncio.get_event_loop()
    loop.run_until_complete(main())
