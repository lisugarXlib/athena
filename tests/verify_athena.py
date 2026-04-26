import requests
import json
import sys

URL = "http://localhost:8001/chat"
SESSION_ID = "automated-verification-session"

def test_query(message):
    print(f"\n💬 Testing query: '{message}'")
    try:
        payload = {"message": message, "session_id": SESSION_ID}
        response = requests.post(URL, json=payload, timeout=60)
        
        if response.status_code != 200:
            print(f"❌ FAILED: Status code {response.status_code}")
            print(f"Response: {response.text}")
            return False
        
        data = response.json()
        reply = data.get("reply", "")
        
        # 1. Check for <eos>
        if "<eos>" in reply:
            print(f"❌ FAILED: Response contains <eos> token.")
            print(f"Raw reply: {reply}")
            return False
            
        # 2. Check for empty response
        if not reply.strip():
            print(f"❌ FAILED: Response is empty.")
            return False
            
        # 3. Success check
        print(f"✅ SUCCESS! Clean reply received:")
        print(f"--- REPLY START ---\n{reply}\n--- REPLY END ---")
        return True

    except Exception as e:
        print(f"💥 ERROR: {str(e)}")
        return False

if __name__ == "__main__":
    print("🛡️  Starting Athena Service Integrity Audit...")
    
    # Test 1: Simple greeting
    s1 = test_query("Hello! Who are you and what can you do?")
    
    # Test 2: Tool calling (requires Apollo running)
    s2 = test_query("Search the global catalog for 1968 Mustang models")
    
    if s1 and s2:
        print("\n✨ ALL TESTS PASSED. The service is delivering clean, validated output.")
        sys.exit(0)
    else:
        print("\n🚨 AUDIT FAILED. One or more tests did not meet quality standards.")
        sys.exit(1)
