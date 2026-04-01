from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import List, Dict, Any
import numpy as np
import datetime

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from physics.core import propagate_rk4
from logic.spatial import find_conjunctions
from physics.maneuvers import tsiolkovsky_mass_depleted
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="Autonomous Constellation Manager API", version="1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-Memory State
SIM_STATE = {
    "timestamp": None,
    "satellites": {}, # key: id, val: dict with r, v, fuel_kg, status
    "debris": {},     # key: id, val: dict with r, v
    "maneuvers": {},  # key: sat_id, val: list of scheduled maneuvers
    "logs": []        # array of dicts: {"time": str, "msg": str}
}

# --- Pydantic Models --- #
class Vector3DModel(BaseModel):
    x: float
    y: float
    z: float

class TelemetryObject(BaseModel):
    id: str
    type: str
    r: Vector3DModel
    v: Vector3DModel
    fuel_kg: float = 50.0

class TelemetryRequest(BaseModel):
    timestamp: str
    objects: List[TelemetryObject]

class ManeuverDetails(BaseModel):
    burn_id: str
    burnTime: str
    deltaV_vector: Vector3DModel

class ManeuverScheduleRequest(BaseModel):
    satelliteId: str
    maneuver_sequence: List[ManeuverDetails]

class SimulateStepRequest(BaseModel):
    step_seconds: int

class DemoScenarioRequest(BaseModel):
    satelliteId: str

# --- API Endpoints --- #

@app.post("/api/telemetry")
async def ingest_telemetry(payload: TelemetryRequest):
    SIM_STATE["timestamp"] = payload.timestamp
    
    processed_count = 0
    sat_list = []
    deb_list = []
    
    for obj in payload.objects:
        state_dict = {
            "r": np.array([obj.r.x, obj.r.y, obj.r.z]),
            "v": np.array([obj.v.x, obj.v.y, obj.v.z]),
        }
        if obj.type == "SATELLITE":
            state_dict["fuel_kg"] = obj.fuel_kg
            state_dict["status"] = "NOMINAL"
            SIM_STATE["satellites"][obj.id] = state_dict
            sat_list.append({"id": obj.id, "r": state_dict["r"]})
        else:
            SIM_STATE["debris"][obj.id] = state_dict
            deb_list.append({"id": obj.id, "r": state_dict["r"]})
            
        processed_count += 1
        
    # Quick sweep for existing CDMs just for the ack response
    conjunctions = find_conjunctions(sat_list, deb_list, threshold_km=5.0) # Using 5km as warning threshold
    
    return {
        "status": "ACK",
        "processed_count": processed_count,
        "active_cdm_warnings": len(conjunctions)
    }

@app.post("/api/maneuver/schedule")
async def schedule_maneuver(payload: ManeuverScheduleRequest):
    if payload.satelliteId not in SIM_STATE["satellites"]:
        raise HTTPException(status_code=404, detail="Satellite not found")
        
    SIM_STATE["maneuvers"][payload.satelliteId] = payload.maneuver_sequence
    
    return {
        "status": "SCHEDULED",
        "validation": {
            "ground_station_los": True, # Mocked validation for now
            "sufficient_fuel": True,
            "projected_mass_remaining_kg": SIM_STATE["satellites"][payload.satelliteId]["fuel_kg"]
        }
    }

@app.post("/api/demo/scenario")
def trigger_demo_scenario(payload: DemoScenarioRequest):
    if payload.satelliteId not in SIM_STATE["satellites"]:
        return {"status": "error"}
    sat_data = SIM_STATE["satellites"][payload.satelliteId]
    
    # Spawn a massive debris cluster purely for demo directly ahead of its velocity vector
    v_norm = np.linalg.norm(sat_data["v"])
    v_unit = sat_data["v"] / v_norm if v_norm > 0 else np.array([1,0,0])
    
    # Place it 20km ahead
    deb_r = sat_data["r"] + (v_unit * 20.0) 
    deb_v = sat_data["v"] * 0.95 # slightly slower so we crash into it shortly
    
    # Inject deterministic debris object
    SIM_STATE["debris"]["DEB-DOOM"] = {
        "r": deb_r,
        "v": deb_v
    }
    
    sat_data["status"] = "DANGER"
    sat_data["danger_target"] = "DEB-DOOM"
    
    # Schedule an automated panic evasion burn 2 seconds into the future
    current_time = datetime.datetime.fromisoformat(SIM_STATE["timestamp"].replace("Z", "+00:00"))
    burn_time = current_time + datetime.timedelta(seconds=2)
    
    # Transverse Vector calculation for prograde evasion
    h = np.cross(sat_data["r"], sat_data["v"])
    t_vec = np.cross(h, sat_data["r"])
    t_unit = t_vec / np.linalg.norm(t_vec) if np.linalg.norm(t_vec) > 0 else v_unit
    
    # Powerful 2.5 km/s prograde burn
    dv_model = Vector3DModel(x=(t_unit[0] * 2.5), y=(t_unit[1] * 2.5), z=(t_unit[2] * 2.5))
    maneuver = ManeuverDetails(burn_id="EVASION-ALPHA", burnTime=burn_time.isoformat(), deltaV_vector=dv_model)
    
    SIM_STATE["maneuvers"][payload.satelliteId] = [maneuver]
    
    log_msg = f"[CRITICAL TRJ] DANGER LOC: {payload.satelliteId[-2:]}. Evasion MVR scheduled via Transverse."
    SIM_STATE["logs"].insert(0, {"time": current_time.strftime("%H:%M:%S"), "msg": log_msg})
    
    return {"status": "forced_collision", "target": payload.satelliteId}

@app.post("/api/simulate/step")
def simulate_step(payload: SimulateStepRequest):
    dt = payload.step_seconds
    
    # Track executed maneuvers
    executed = 0
    maneuvers_to_remove = []
    
    current_time = datetime.datetime.fromisoformat(SIM_STATE["timestamp"].replace("Z", "+00:00"))
    new_time = current_time + datetime.timedelta(seconds=dt)

    # 1. Execute any maneuvers scheduled in this window
    for sat_id, sequence in list(SIM_STATE["maneuvers"].items()):
        if sat_id not in SIM_STATE["satellites"]:
            continue
            
        sat_data = SIM_STATE["satellites"][sat_id]
        new_sequence = []
        
        for m in sequence:
            burn_time = datetime.datetime.fromisoformat(m.burnTime.replace("Z", "+00:00"))
            
            if current_time <= burn_time < new_time:
                # Execute burn
                dv = np.array([m.deltaV_vector.x, m.deltaV_vector.y, m.deltaV_vector.z])
                dv_norm = np.linalg.norm(dv)
                
                # Apply velocity change
                sat_data["v"] += dv
                
                # Apply mass depletion (Tsiolkovsky)
                consumed_mass = tsiolkovsky_mass_depleted(sat_data["fuel_kg"] + 500.0, dv_norm)
                sat_data["fuel_kg"] = max(0.0, sat_data["fuel_kg"] - consumed_mass)
                
                # Orbit clear! Transition back to nominal operations
                sat_data["status"] = "NOMINAL"
                SIM_STATE["logs"].insert(0, {
                   "time": current_time.strftime("%H:%M:%S"), 
                   "msg": f"[MVR] Executed +2.5km/s Transverse Burn. TCA cleared."
                })
                
                executed += 1
            elif burn_time >= new_time:
                new_sequence.append(m)
                
        if not new_sequence:
            del SIM_STATE["maneuvers"][sat_id]
        else:
            SIM_STATE["maneuvers"][sat_id] = new_sequence

    # 2. Integrate Physics
    for sat_id, sat_data in SIM_STATE["satellites"].items():
        state_arr = np.concatenate((sat_data["r"], sat_data["v"]))
        new_state = propagate_rk4(state_arr, dt)
        sat_data["r"] = new_state[0:3]
        sat_data["v"] = new_state[3:6]
        
    for deb_id, deb_data in SIM_STATE["debris"].items():
        state_arr = np.concatenate((deb_data["r"], deb_data["v"]))
        new_state = propagate_rk4(state_arr, dt)
        deb_data["r"] = new_state[0:3]
        deb_data["v"] = new_state[3:6]
        
    SIM_STATE["timestamp"] = new_time.isoformat()
    
    # 3. Assess autonomous conjunctions (Autonomous Constellation Manager Logic)
    sat_list = [{"id": k, "r": v["r"]} for k,v in SIM_STATE["satellites"].items()]
    deb_list = [{"id": k, "r": v["r"]} for k,v in SIM_STATE["debris"].items()]
    
    collisions = find_conjunctions(sat_list, deb_list, threshold_km=0.100)
    warnings = find_conjunctions(sat_list, deb_list, threshold_km=5.0)
    
    # Basic autonomous scheduler stub (if a warning pops up, schedule evasion)
    # Will expand this logic to use RTN frame vectors
    for sat_idx, deb_idx, dist in warnings:
        sat_id = sat_list[sat_idx]["id"]
        # Basic avoidance logic triggers here
        sat_data = SIM_STATE["satellites"][sat_id]
        sat_data["status"] = "EVADING"
        
    return {
        "status": "STEP_COMPLETE",
        "new_timestamp": SIM_STATE["timestamp"],
        "collisions_detected": len(collisions),
        "maneuvers_executed": executed
    }

@app.get("/api/visualization/snapshot")
async def get_visualization_snapshot():
    satellites = []
    for sat_id, data in SIM_STATE["satellites"].items():
        # Quick ECI to LLH approximation for visualizer (assuming altitude doesn't matter for the map right now)
        r = data["r"]
        lat = np.degrees(np.arcsin(r[2] / np.linalg.norm(r)))
        lon = np.degrees(np.arctan2(r[1], r[0]))
        
        satellites.append({
            "id": sat_id,
            "lat": float(lat),
            "lon": float(lon),
            "fuel_kg": float(data.get("fuel_kg", 50.0)),
            "status": data.get("status", "NOMINAL")
        })
        
    debris_cloud = []
    for deb_id, data in SIM_STATE["debris"].items():
        r = data["r"]
        lat = np.degrees(np.arcsin(r[2] / np.linalg.norm(r)))
        lon = np.degrees(np.arctan2(r[1], r[0]))
        alt = np.linalg.norm(r) - 6378.137
        # Tuple-based to save network bandwidth per requirement
        debris_cloud.append([deb_id, float(lat), float(lon), float(alt)])
        
    return {
        "timestamp": SIM_STATE["timestamp"],
        "satellites": satellites,
        "debris_cloud": debris_cloud,
        "logs": SIM_STATE["logs"][:30] # Limit to 30 logs for memory footprint
    }

# --- Serve Frontend (SPA) --- #
frontend_build_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "frontend", "dist"))

# Only mount if the directory exists (e.g. built in Docker or after npm run build)
if os.path.isdir(frontend_build_dir):
    # Mount assets folder explicitly
    assets_dir = os.path.join(frontend_build_dir, "assets")
    if os.path.isdir(assets_dir):
        app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")
        
    # Catch-all route to serve files (like vite.svg) or index.html for SPA routing
    @app.get("/{full_path:path}")
    async def serve_spa_app(full_path: str):
        file_path = os.path.join(frontend_build_dir, full_path)
        if full_path and os.path.isfile(file_path):
            return FileResponse(file_path)
        return FileResponse(os.path.join(frontend_build_dir, "index.html"))
