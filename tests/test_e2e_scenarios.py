import requests
import json
import time

ATHENA_URL = "http://localhost:8001/chat"
APOLLO_URL = "http://localhost:8000/auth/login"

def get_token():
    """Get a real token from Apollo for authenticated tests."""
    try:
        r = requests.post(APOLLO_URL, data={"username": "lisugar@gmail.com", "password": "Embe1mpls!"})
        return r.json().get("access_token")
    except Exception as e:
        print(f"⚠️ Could not get token from Apollo: {e}")
        return None

def run_scenario(name, message, token=None, expected_lang="cn"):
    print(f"\n🚀 Running Scenario: {name}")
    print(f"💬 Message: '{message}'")
    
    payload = {
        "message": message,
        "session_id": f"test-session-{int(time.time())}",
        "token": token
    }
    
    try:
        start_time = time.time()
        response = requests.post(ATHENA_URL, json=payload, timeout=60)
        duration = time.time() - start_time
        
        if response.status_code != 200:
            print(f"❌ FAILED: Status {response.status_code}")
            print(response.text)
            return False
            
        reply = response.json().get("reply", "")
        print(f"⏱️ Duration: {duration:.2f}s")
        print(f"📝 Reply: {reply[:150]}...")
        
        # Validation Logic
        if "<eos>" in reply:
            print("❌ FAILED: Found <eos> in reply")
            return False
        
        # 1. GRAMMAR GUARD: Check for valid markdown links
        import re
        LINK_REGEX = re.compile(r"\[.*\]\(\/(garage|admin\/models)\/[a-z0-9\-]+\)")
        
        # Scenario-specific strict checks
        if "Card Layout List" in name:
            if not LINK_REGEX.search(reply):
                print("❌ FAILED: Card Layout List MUST contain valid Markdown links.")
                print(f"DEBUG_REPLY: {reply}")
                return False
            print("✅ Grammar Guard: Valid links detected in list.")
        elif any(keyword in reply for keyword in ["/garage/", "/admin/models/", "LinkID"]):
            if not LINK_REGEX.search(reply):
                print("❌ FAILED: Broken Markdown link detected in contextual response.")
                print(f"DEBUG_REPLY: {reply}")
                return False

        if not reply.strip():
            print("❌ FAILED: Empty reply")
            return False
            
        # Simple language check (crude but effective for this test)
        has_chinese = any('\u4e00' <= char <= '\u9fff' for char in reply)
        if expected_lang == "cn" and not has_chinese:
            print("❌ FAILED: Expected Chinese response but got English/Other")
            return False
        if expected_lang == "en" and has_chinese:
            print("❌ FAILED: Expected English response but got Chinese")
            return False
            
        print(f"✅ PASSED")
        return True
    except Exception as e:
        print(f"💥 ERROR: {e}")
        return False

if __name__ == "__main__":
    print("🧪 Starting End-to-End Multi-Scenario Audit...")
    token = get_token()
    
    results = []
    # 1. Chinese Totals (Private Garage)
    results.append(run_scenario("Chinese Garage Count", "我有多少台奔驰 (Benz)？", token=token, expected_lang="cn"))
    
    # 2. English Totals (Global Catalog)
    results.append(run_scenario("English Global Count", "How many Mustangs are in the global catalog?", expected_lang="en"))
    
    # 3. Card Formatting Check
    results.append(run_scenario("Card Layout List", "列出我车库里的所有奔驰（必须包含跳转链接）", token=token, expected_lang="cn"))
    
    if all(results):
        print("\n✨ E2E AUDIT SUCCESSFUL! The system behaves correctly across all scenarios.")
    else:
        print("\n🚨 E2E AUDIT FAILED. Check the logs above.")
