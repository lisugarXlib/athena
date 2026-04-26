import asyncio
import websockets
import json
import sys

async def verify_athena_streaming():
    url = "ws://localhost:8001/ws/chat"
    # Adding an Origin header can bypass simple CSRF checks on the server
    headers = {"Origin": "http://localhost:3000"}
    print(f"Connecting to {url} with Origin: {headers['Origin']}...")
    
    try:
        async with websockets.connect(url, additional_headers=headers) as websocket:
            payload = {
                "message": "Hello Athena, list 2 cool cars.",
                "session_id": "e2e-test-session",
                "token": None
            }
            
            await websocket.send(json.dumps(payload))
            print("Message sent. Waiting for stream...")
            
            received_chunks = 0
            
            while True:
                response = await websocket.recv()
                data = json.loads(response)
                
                if data.get("type") == "content":
                    print(data.get("content", ""), end="", flush=True)
                    received_chunks += 1
                elif data.get("type") == "end":
                    print("\n\n[Stream End Received]")
                    break
            
            if received_chunks > 0:
                print(f"E2E Success: Received {received_chunks} chunks.")
            else:
                print("E2E Failure: No content chunks received.")
                sys.exit(1)
                
    except Exception as e:
        print(f"Connection failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(verify_athena_streaming())
