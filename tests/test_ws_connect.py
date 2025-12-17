import asyncio
import websockets
import json

async def test_ws():
    uri = "ws://localhost:8000/api/v1/live-chat/ws/stepaudio"
    print(f"Connecting to {uri}...")
    try:
        async with websockets.connect(uri) as websocket:
            print("Convert to WebSocket successfully!")
            await websocket.send(b"test_audio_data")
            print("Sent test data")
            response = await websocket.recv()
            print(f"Received: {response}")
    except Exception as e:
        print(f"Connection failed: {e}")

if __name__ == "__main__":
    asyncio.run(test_ws())
