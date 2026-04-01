import numpy as np
import math

I_SP = 300.0 # seconds
G0 = 9.80665 # m/s^2 (standard gravity)

def tsiolkovsky_mass_depleted(m_current_kg: float, delta_v_mag_km_s: float) -> float:
    """ 
    Calculates fuel consumed (delta m) in kg for a given maneuver.
    delta_v is passed in km/s and converted to m/s internally.
    Equation: delta_m = m_current * (1 - e^(-|dv| / (I_sp * g0)))
    """
    dv_m_s = delta_v_mag_km_s * 1000.0
    exponent = -dv_m_s / (I_SP * G0)
    delta_m = m_current_kg * (1 - math.exp(exponent))
    return delta_m

def rtn_to_eci_rotation_matrix(r_eci: np.ndarray, v_eci: np.ndarray) -> np.ndarray:
    """
    Calculates the 3x3 rotation matrix from the local RTN frame to the global ECI frame.
    R (Radial)     : unit vector in direction of position r
    N (Normal)     : unit vector in direction of angular momentum (r x v)
    T (Transverse) : unit vector in direction of (N x R)
    """
    r_norm = np.linalg.norm(r_eci)
    if r_norm == 0:
        return np.eye(3)
        
    u_R = r_eci / r_norm
    
    h_vec = np.cross(r_eci, v_eci)
    h_norm = np.linalg.norm(h_vec)
    if h_norm == 0:
        # Singular edge case (straight line fall)
        return np.eye(3)
        
    u_N = h_vec / h_norm
    u_T = np.cross(u_N, u_R)
    
    # Rotation matrix where columns are the basis vectors of RTN expressed in ECI coordinates.
    # [u_R | u_T | u_N]
    rotation_matrix = np.column_stack((u_R, u_T, u_N))
    
    return rotation_matrix

def delta_v_rtn_to_eci(dv_rtn: np.ndarray, r_eci: np.ndarray, v_eci: np.ndarray) -> np.ndarray:
    """ Converts a Delta-V vector from RTN frame to ECI frame """
    rot_matrix = rtn_to_eci_rotation_matrix(r_eci, v_eci)
    dv_eci = rot_matrix @ dv_rtn
    return dv_eci
