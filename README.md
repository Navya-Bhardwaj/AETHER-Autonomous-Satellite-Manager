# AETHER: Autonomous Constellation Manager

A High-Performance Space Situational Awareness and Collision Avoidance Engine designed for Low Earth Orbit. Features a Python 4th-order Runge-Kutta numerical physics engine, Kd-Tree proximity assessment, and a React & WebGL (Deck.gl) live visualizer.

## Prerequisites
- **Python 3.10+** (for the physical engine and APIs)
- **Node.js 18+** (for the WebGL visualizer)

---

## 🚀 How to Run the Project Locally

To run the full simulation and visualizations, you must launch three separate processes (two backend, one frontend). Open three different terminal windows in the project root directory.

### Step 1: Start the Physics API Server (Terminal 1)
This initializes the FastAPI backend and memory banks.
```bash
cd backend

# Setup the virtual environment (if you haven't already):
python -m venv venv
.\venv\Scripts\activate   # (On Mac/Linux use: source venv/bin/activate)

# Install requirements
pip install -r requirements.txt

# Start the uvicorn API
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

### Step 2: Start the Simulation Driver (Terminal 2)
This script pushes live telemetry state to the server every second for the numerical solver to compute the RK4 integration.
```bash
cd backend
.\venv\Scripts\activate   # Ensure you are still in the venv

# Run the simulation driver
python driver.py
```

### Step 3: Start the React Visualizer (Terminal 3)
This boots the WebGL frontend to pull streams from the Physics API.
```bash
cd frontend

# Install Node dependencies (if you haven't already)
npm install

# Start Vite
npm run dev
```

### Step 4: View the Dashboard!
Open your browser (Edge, Firefox, Chrome, etc.) and navigate to:
**`http://localhost:5173`**

Click the **🔥 STORY MODE** button in the dashboard header to watch the engine formulate a Transverse evasion burn using the Tsiolkovsky equation limits!
