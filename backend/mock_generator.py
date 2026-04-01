import json
import random
from datetime import datetime, timezone
import os

def generate_mock_data():
    timestamp = datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')
    objects = []
    
    # Generate 50 satellites in LEO approximations
    # Earth radius ~ 6371km, LEO out to ~ 8000km total radius
    for i in range(1, 51):
        objects.append({
            "id": f"SAT-Alpha-{i:02d}",
            "type": "SATELLITE",
            "fuel_kg": 50.0,
            "r": {
                "x": random.uniform(-7000, 7000), 
                "y": random.uniform(-7000, 7000), 
                "z": random.uniform(-3000, 3000)
            },
            "v": {
                "x": random.uniform(-8, 8), 
                "y": random.uniform(-8, 8), 
                "z": random.uniform(-3, 3)
            }
        })
        
    # Generate 5,000 debris objects
    for i in range(1, 5001):
        objects.append({
            "id": f"DEB-{90000+i}",
            "type": "DEBRIS",
            "r": {
                "x": random.uniform(-8000, 8000), 
                "y": random.uniform(-8000, 8000), 
                "z": random.uniform(-8000, 8000)
            },
            "v": {
                "x": random.uniform(-10, 10), 
                "y": random.uniform(-10, 10), 
                "z": random.uniform(-10, 10)
            }
        })
        
    data = {"timestamp": timestamp, "objects": objects}
    
    os.makedirs(os.path.dirname(__file__) + "/data", exist_ok=True)
    out_path = os.path.join(os.path.dirname(__file__), "data/initial_state.json")
    
    with open(out_path, "w") as f:
        json.dump(data, f, indent=2)

if __name__ == "__main__":
    generate_mock_data()
    print("Mock data generated at data/initial_state.json")
