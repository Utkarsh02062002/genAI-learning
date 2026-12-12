import time
import requests

BASE_URL = "http://127.0.0.1:8000"


requests.post(f"{BASE_URL}/users",json = {"username":"eval_user","token_limit":10000})
start_tokens = requests.get(f"{BASE_URL}/users/eval_user").json()["token_limit"]


time.perf_counter()

TEST_CASES = [
    "prod database is returning 504 gateway timeouts since deploy, checkout is completely broken!", 
    "Can you please add a dark mode toggle to the user settings screen next quarter?", 
    "We noticed an unexpected $120 charge on our credit card statement from last Tuesday.", 
    "Clicking the download invoice button on Firefox does nothing at all.", 
    "Complete cluster outage in us-east-1, all incoming traffic is dropping with 502s.", 
    "Would love an export to CSV feature on the analytics dashboard when possible.", 
    "Our billing address changed, how do we update our VAT tax registration ID?", 
    "Login form throws an unexpected validation error when entering an email with a '+' tag.", 
    "urgent: search API latency spiked to 8000ms across all regional endpoints", 
    "Just wanted to say the new UI looks really great, thank you team!", 
    ]

passed = 0
latencies = []
REQUIRED_KEYS = {"category", "urgency", "action_item"}
for text in TEST_CASES:
    t0 = time.perf_counter()
    resp = requests.post(f"{BASE_URL}/extract",json = {"username":"eval_user","raw_text": text})
    latencies.append((time.perf_counter()-t0)*1000)

    if resp.status_code == 200 :
        data = resp.json()

        if all(key in data for key in REQUIRED_KEYS):
            passed+=1
        else:
            print(f"Missing keys in response: {data}")
    else:
        print(f"Failed with status code: {resp.status_code}: {resp.text} ")

end_resp = requests.get(f"{BASE_URL}/users/eval_user")
end_tokens = end_resp.json()["token_limit"]  # Replace "tokens" with your endpoint's exact key name if different

print(f"{passed}/10 passed")
print(f"Avg latency: {sum(latencies) / len(latencies):.1f} ms")
print(f"Total tokens used: {start_tokens - end_tokens}")