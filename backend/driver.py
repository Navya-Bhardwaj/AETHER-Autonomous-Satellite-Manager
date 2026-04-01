import requests
import json
import time
import os

API_URL = "http://localhost:8000/api"

def run_driver():
    print("Waiting for API to boot...")
    time.sleep(2)
    
    # Load mock initial state
    data_path = os.path.join(os.path.dirname(__file__), "data", "initial_state.json")
    try:
        with open(data_path, "r") as f:
            payload = json.load(f)
            
        print(f"Sending initial telemetry: {len(payload['objects'])} objects")
        res = requests.post(f"{API_URL}/telemetry", json=payload)
        print("Telemetry Response:", res.json())
        
    except Exception as e:
        print("Failed to load or send initial telemetry:", e)
        return
        
    print("\nStarting Simulation Loop (1-hour steps)...")
    try:
        while True:
            # Step the engine by 3600 seconds (1 hour) per tick
            res = requests.post(f"{API_URL}/simulate/step", json={"step_seconds": 3600})
            if res.status_code == 200:
                data = res.json()
                print(f"[{data['new_timestamp']}] STEP COMPLETE | Collisions: {data['collisions_detected']}")
            else:
                print("Error stepping simulation:", res.text)
                
            time.sleep(1) # Wait 1 second of real time before next tick
            
    except KeyboardInterrupt:
        print("Simulation Driver Stopped.")

if __name__ == "__main__":
    run_driver()
