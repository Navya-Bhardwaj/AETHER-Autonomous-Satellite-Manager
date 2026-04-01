import React from 'react';
import DeckGL from '@deck.gl/react';
import { ScatterplotLayer, LineLayer, GeoJsonLayer } from '@deck.gl/layers';

// Fallback plain dark map since we don't have mapbox tokens available for the hackathon
const INITIAL_VIEW_STATE = {
  longitude: 0,
  latitude: 0,
  zoom: 1,
  pitch: 0,
  bearing: 0
};

export default function DeckMap({ satellites, debris, onSatelliteClick }) {
  
  // Extract danger tracking logic for story mode
  const dangerSats = satellites.filter(s => s.status === 'DANGER');
  const doomDebris = debris.find(d => d[0] === 'DEB-DOOM');
  const dangerLines = [];
  const evasionLines = [];
  
  // Render Laser Lines to threats
  if (dangerSats.length > 0 && doomDebris) {
     dangerSats.forEach(s => {
        dangerLines.push({
          source: [s.lon, s.lat],
          target: [doomDebris[2], doomDebris[1]] // lon, lat
        });
        // Render intended evasion pathway mathematically roughly +10 deg ahead of vector 
        evasionLines.push({
           source: [s.lon, s.lat],
           target: [s.lon + 5.0, s.lat - 2.0]
        });
     });
  }

  const layers = [
    // Renders the World Map Landmasses
    new GeoJsonLayer({
      id: 'base-map',
      data: 'https://d2ad6b4ur7yvpq.cloudfront.net/naturalearth-3.3.0/ne_50m_land.geojson',
      filled: true,
      getFillColor: [15, 15, 15, 255],
      stroked: true,
      getLineColor: [35, 35, 35, 255],
      lineWidthMinPixels: 1,
      wrapLongitude: true
    }),

    // Renders the danger connecting laser
    new LineLayer({
      id: 'danger-lines',
      data: dangerLines,
      getSourcePosition: d => d.source,
      getTargetPosition: d => d.target,
      getColor: [255, 0, 0, 255],
      getWidth: 4,
      widthUnits: 'pixels',
      wrapLongitude: true
    }),
    
    // Renders the predicted green evasion line ("Before Vs After" path)
    new LineLayer({
       id: 'evasion-lines',
       data: evasionLines,
       getSourcePosition: d => d.source,
       getTargetPosition: d => d.target,
       getColor: [92, 255, 0, 255], // Parrot Green
       getWidth: 3,
       widthUnits: 'pixels',
       wrapLongitude: true
    }),
    
    // Renders the debris cloud
    new ScatterplotLayer({
      id: 'debris-layer',
      data: debris,
      getPosition: d => [d[2], d[1]],   // [lon, lat] from the tuple payload
      getFillColor: [100, 100, 100, 150],
      getRadius: 10000, // 10km visual radius
      radiusMinPixels: 1.5,
      radiusMaxPixels: 10,
      pickable: true,
      autoHighlight: true,
      wrapLongitude: true
    }),
    
    // Renders the satellites
    new ScatterplotLayer({
      id: 'satellite-layer',
      data: satellites,
      getPosition: d => [d.lon, d.lat],
      getFillColor: d => d.status === 'DANGER' ? [255, 0, 0, 255] : d.status === 'NOMINAL' ? [0, 255, 204, 255] : [255, 255, 0, 255],
      getRadius: 50000, // 50km visual radius
      radiusMinPixels: 3.5,
      radiusMaxPixels: 20,
      pickable: true,
      autoHighlight: true,
      wrapLongitude: true,
      onClick: (info) => {
        if (info.object && !Array.isArray(info.object)) {
          onSatelliteClick(info.object.id);
        }
      }
    })
  ];

  return (
    <div style={{width: '100%', height: '100%', position: 'relative', backgroundColor: '#0a0a0a', backgroundImage: 'radial-gradient(#222 1px, transparent 1px)', backgroundSize: '20px 20px'}}>
        <DeckGL
          initialViewState={INITIAL_VIEW_STATE}
          controller={true}
          layers={layers}
          getTooltip={({object}) => object && (
            Array.isArray(object) ? `Debris ID: ${object[0]} \nAlt: ${object[3].toFixed(2)}km` : 
            `Sat ID: ${object.id} \nFuel: ${object.fuel_kg.toFixed(2)}kg`
          )}
        />
    </div>
  );
}
