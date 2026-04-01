import React, { useState, useEffect, Component } from 'react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';
import { Activity, Disc, Clock, Maximize, AlertCircle } from 'lucide-react';
import DeckMap from './components/DeckMap';
import './App.css';

class ErrorBoundary extends Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false, error: null, info: null };
  }
  static getDerivedStateFromError(error) {
    return { hasError: true, error };
  }
  componentDidCatch(error, info) {
    this.setState({ info });
  }
  render() {
    if (this.state.hasError) {
      return (
        <div style={{ color: 'white', background: 'rgba(255,0,0,0.8)', margin: '2rem', padding: '2rem', zIndex: 9999, position: 'relative', borderRadius: '8px', border: '2px solid red' }}>
          <h2>React Dashboard Crashed</h2>
          <p>{this.state.error?.toString()}</p>
          <pre style={{ fontSize: '10px', marginTop: '1rem', whiteSpace: 'pre-wrap' }}>{this.state.info?.componentStack}</pre>
        </div>
      );
    }
    return this.props.children;
  }
}

function App() {
  const [telemetry, setTelemetry] = useState({
    satellites: [],
    debris_cloud: [],
    logs: [],
    timestamp: "2026-03-12T08:00:00Z"
  });
  
  const [fuelHistory, setFuelHistory] = useState([]);
  const [selectedSatellite, setSelectedSatellite] = useState("SAT-Alpha-02");

  // Triggers the Backend API deterministic collision
  const triggerDemoScenario = async () => {
     if (!selectedSatellite) {
        alert("Select a satellite payload on the map first to trigger the Story Mode threat!");
        return;
     }
     try {
       await fetch('http://localhost:8000/api/demo/scenario', { 
           method: 'POST',
           headers: { 'Content-Type': 'application/json' },
           body: JSON.stringify({ satelliteId: selectedSatellite })
       });
     } catch (err) {
       console.error("Failed to trigger demo mode", err);
     }
  };

  // Calculate relative positions of nearest 15 debris items to the selected payload
  const getRadarData = () => {
    if (!selectedSatellite) return [];
    const sat = telemetry.satellites.find(s => s.id === selectedSatellite);
    if (!sat) return [];
    
    return (telemetry.debris_cloud || []).map(d => {
      const dLon = d[2] - sat.lon;
      const dLat = d[1] - sat.lat;
      const dist = Math.sqrt(dLon*dLon + dLat*dLat);
      return { id: d[0], dx: dLon, dy: dLat, dist };
    })
    .sort((a,b) => a.dist - b.dist)
    .slice(0, 15);
  };

  const radarData = getRadarData();

  // Fetch telemetry every 1 second
  useEffect(() => {
    const fetchSnapshot = async () => {
      try {
        const res = await fetch('http://localhost:8000/api/visualization/snapshot');
        const data = await res.json();
        setTelemetry(data);
        
        // Sum the live fleet fuel levels and append to historical chart data
        if (data.satellites && data.satellites.length > 0) {
            const totalFuel = data.satellites.reduce((sum, s) => sum + s.fuel_kg, 0);
            setFuelHistory(prev => {
               // Bulletproof time formatting
               const timeStr = String(data.timestamp || "");
               const timeLabel = timeStr.includes('T') ? timeStr.split('T')[1].substring(0,8) : (timeStr.substring(0,8) || "00:00:00");
               
               // Simple de-dupe for concurrent ticks
               if (prev.length > 0 && prev[prev.length-1].time === timeLabel) return prev;
               return [...prev, { time: timeLabel, fuel: Math.round(totalFuel) }].slice(-30);
            });
        }
      } catch (err) {
        console.error("Simulation endpoint unavailable or parsing failed:", err);
      }
    };
    
    // Initial fetch
    fetchSnapshot();
    const interval = setInterval(fetchSnapshot, 1000);
    return () => clearInterval(interval);
  }, []);

  return (
    <ErrorBoundary>
      <div className="dashboard">
        <header className="dashboard-header">
          <div className="logo-container">
            <Disc className="logo-icon" size={28} />
            <h1>AETHER || Constellation Manager</h1>
          </div>
          <div className="status-indicators">
            <button className="demo-btn" onClick={triggerDemoScenario}>🔥 STORY MODE</button>
            <div className="status-badge pulse">SIMULATION ACTIVE</div>
            <div className="status-time">T+ {telemetry.timestamp ? String(telemetry.timestamp).split('T')[1]?.replace('Z','') || String(telemetry.timestamp) : 'WAITING...'}</div>
          </div>
        </header>
      
      <main className="dashboard-grid">
        {/* Module 1: Ground Track Map */}
        <section className="panel map-panel">
          <div className="panel-header">
            <Activity size={18} />
            <h2>Live Ground Track</h2>
          </div>
          <div className="map-container">
            <DeckMap 
               satellites={telemetry.satellites || []} 
               debris={telemetry.debris_cloud || []} 
               onSatelliteClick={(id) => setSelectedSatellite(id)} 
            />
          </div>
        </section>

        {/* Module 2: Conjunction Bullseye Plot */}
        <section className="panel bullseye-panel">
           <div className="panel-header">
            <AlertCircle size={18} />
            <h2>Conjunction Radar</h2>
          </div>
          <div className="placeholder-content" style={{paddingTop: '1rem'}}>
            {!selectedSatellite && <p className="subtext">Select payload on map to view relative TCA</p>}
            {selectedSatellite && <p className="subtext" style={{color: '#fff', fontWeight: 'bold'}}>Tracking: {selectedSatellite.split('-').pop()}</p>}
            <div className="bullseye-circles">
              <div className="circle outer"></div>
              <div className="circle middle"></div>
              <div className="circle inner"></div>
              <div className="crosshair-x"></div>
              <div className="crosshair-y"></div>
              
              {/* Render closest debris as dots on radar */}
              {radarData.map(d => {
                 // Scale: +/- 3 degrees represents 100px
                 const scale = 33; 
                 const left = 100 + (d.dx * scale);
                 const top = 100 - (d.dy * scale); // Invert y for CSS top
                 
                 // If outside the 200x200 radar box, don't render
                 if (left < 0 || left > 200 || top < 0 || top > 200) return null;
                 
                 // Color by proximity severity
                 const color = d.dist < 0.5 ? '#ff4d4d' : d.dist < 1.0 ? '#ffcc00' : '#888';
                 
                 return (
                   <div key={d.id} title={`Dist: ${d.dist.toFixed(2)} deg`} style={{
                     position: 'absolute', left: `${left}px`, top: `${top}px`,
                     width: '6px', height: '6px', backgroundColor: color, borderRadius: '50%',
                     transform: 'translate(-50%, -50%)', zIndex: 20,
                     boxShadow: `0 0 8px ${color}`
                   }}></div>
                 );
              })}
            </div>
          </div>
        </section>

        {/* Module 3: Telemetry Heatmap */}
        <section className="panel telemetry-panel">
          <div className="panel-header">
            <Activity size={18} />
            <h2>Fleet Resource Expenditure</h2>
          </div>
          <div className="chart-container">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={fuelHistory}>
                 <CartesianGrid strokeDasharray="3 3" stroke="#333" />
                 <XAxis dataKey="time" stroke="#888" fontSize={10} />
                 <YAxis stroke="#888" domain={['auto', 'auto']} fontSize={10} />
                 <Tooltip contentStyle={{backgroundColor: '#111', border: '1px solid #333', color: '#fff'}} />
                 <Line type="monotone" dataKey="fuel" stroke="#00ffcc" strokeWidth={2} dot={false} isAnimationActive={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </section>

        {/* Module 4: Live Event Feed Matrix */}
        <section className="panel maneuvers-panel">
          <div className="panel-header">
            <Clock size={18} />
            <h2>Live Event Feed</h2>
          </div>
          <div className="gantt-container" style={{padding: '1rem', fontFamily: 'monospace', fontSize: '0.8rem', overflowY: 'auto', backgroundColor: '#0a0a0a'}}>
            {(!telemetry.logs || telemetry.logs.length === 0) ? (
                <div className="placeholder-content">
                  <p className="subtext">Awaiting streaming telemetry events...</p>
                </div>
            ) : (
                telemetry.logs.map((log, i) => (
                  <div key={i} style={{marginBottom:'0.75rem', borderBottom:'1px solid #222', paddingBottom:'0.5rem', display: 'flex'}}>
                    <span style={{color:'#666', marginRight:'0.75rem', whiteSpace: 'nowrap'}}>{log.time}</span>
                    <span style={{color: log.msg.includes('CRITICAL') ? '#ff4d4d' : '#00ffcc'}}>{log.msg}</span>
                  </div>
                ))
            )}
          </div>
        </section>

      </main>
    </div>
    </ErrorBoundary>
  );
}

export default App;
