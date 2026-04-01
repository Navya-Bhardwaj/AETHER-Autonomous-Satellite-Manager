import numpy as np
from scipy.spatial import cKDTree
import math

# Earth Radius in km
R_EARTH = 6378.137

def find_conjunctions(satellites: list, debris: list, threshold_km: float = 0.100):
    """
    Finds all debris objects within threshold_km of any satellite.
    Uses SciPy's cKDTree for O(N log N) spatial indexing instead of O(N^2).
    Returns a list of tuples: (satellite_idx, debris_idx, distance_km)
    
    Expected input lists should contain dicts with an 'r' key pointing to an np.array([x,y,z])
    """
    if not satellites or not debris:
        return []
        
    sat_positions = np.array([s['r'] for s in satellites])
    deb_positions = np.array([d['r'] for d in debris])
    
    # Build KD-Tree for spatial indexing the debris field
    deb_tree = cKDTree(deb_positions)
    
    # Query all satellite positions simultaneously against the debris tree within the 100m radius
    indices = deb_tree.query_ball_point(sat_positions, r=threshold_km)
    
    conjunctions = []
    for sat_idx, deb_indices in enumerate(indices):
        for deb_idx in deb_indices:
            dist = np.linalg.norm(sat_positions[sat_idx] - deb_positions[deb_idx])
            conjunctions.append((sat_idx, deb_idx, dist))
            
    return conjunctions

def check_line_of_sight(sat_pos_eci: np.ndarray, gs_pos_eci: np.ndarray, min_elevation_deg: float) -> bool:
    """
    Checks if a satellite has line-of-sight to a ground station over the Earth's curvature.
    Enforces the minimum elevation angle mask of the ground station.
    """
    # r_gs is vector from center of Earth to ground station
    r_gs = gs_pos_eci
    # rho is line of sight vector from ground station to satellite
    rho = sat_pos_eci - gs_pos_eci
    
    r_gs_norm = np.linalg.norm(r_gs)
    rho_norm = np.linalg.norm(rho)
    
    if r_gs_norm == 0 or rho_norm == 0:
        return False
        
    # Dot product for the angle between zenith normal and LOS ray
    cos_theta = np.dot(r_gs, rho) / (r_gs_norm * rho_norm)
    cos_theta = max(-1.0, min(1.0, cos_theta)) # float precision safety
    
    # Elevation is 90 degrees minus the zenith angle
    elevation_rad = (math.pi / 2.0) - math.acos(cos_theta)
    elevation_deg = math.degrees(elevation_rad)
    
    if elevation_deg >= min_elevation_deg:
        return True
    return False

def geodetic_to_ecef(lat_deg: float, lon_deg: float, alt_m: float) -> np.ndarray:
    """ Convert Ground Station Geodetic coordinates to roughly ECEF. """
    lat_rad = math.radians(lat_deg)
    lon_rad = math.radians(lon_deg)
    
    r = R_EARTH + (alt_m / 1000.0)
    x = r * math.cos(lat_rad) * math.cos(lon_rad)
    y = r * math.cos(lat_rad) * math.sin(lon_rad)
    z = r * math.sin(lat_rad)
    
    return np.array([x, y, z])
