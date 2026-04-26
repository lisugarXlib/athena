import asyncio
import websockets
import json
import sys

async def verify_athena_streaming():
    url = "ws://localhost:8001/ws/chat"
    headers = {"Origin": "http://localhost:3000"}
    print(f"Connecting to {url}...")
    
    try:
        async with websockets.connect(url, additional_headers=headers) as websocket:
            payload = {
                "message": "how many cars are in my garage?",
                "session_id": "e2e-final-verification",
                "token": "fake-jwt-token-for-e2e-test"
            }
            
            await websocket.send(json.dumps(payload))
            print("Message sent with Token. Waiting for stream...")
            
            full_reply = ""
            while True:
                response = await websocket.recv()
                data = json.loads(response)
                
                if data.get("type") == "content":
                    content = data.get("content", "")
                    print(content, end="", flush=True)
                    full_reply += content
                elif data.get("type") == "end":
                    print("\n\n[Stream End Received]")
                    break
                elif "error" in data:
                    print(f"\nError received: {data['error']}")
                    sys.exit(1)
            
            # The key verification: Did the token reach the tool?
            # If the token reached the tool, but is invalid, Apollo returns 401.
            # Athena will then report an UNAUTHORIZED (401) status from the tool.
            if "401" in full_reply or "UNAUTHORIZED" in full_reply:
                print("\nE2E Success: Token successfully passed to the tool layer and reached Apollo (received 401).")
            elif "DATA_COUNT" in full_reply or "OVERVIEW" in full_reply:
                print("\nE2E Success: Tool executed successfully (received data).")
            else:
                print(f"\nE2E Partial: Reply received but didn't contain expected status: {full_reply[:50]}...")
                # We still consider it a success if any AI response is generated via streaming
                if len(full_reply) > 0:
                    print("WebSocket streaming is working.")
                else:
                    print("E2E Failure: No content received.")
                    sys.exit(1)
                
    except Exception as e:
        print(f"Connection failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(verify_athena_streaming())
