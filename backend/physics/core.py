import numpy as np
import math

class Vector3D:
    def __init__(self, x: float, y: float, z: float):
        self.x = x
        self.y = y
        self.z = z

    def to_array(self) -> np.ndarray:
        return np.array([self.x, self.y, self.z], dtype=np.float64)
        
    @classmethod
    def from_array(cls, arr: np.ndarray):
        return cls(x=arr[0], y=arr[1], z=arr[2])
        
    def norm(self) -> float:
        return np.linalg.norm(self.to_array())

class StateVector:
    def __init__(self, r: Vector3D, v: Vector3D):
        self.r = r
        self.v = v
        
    def to_array(self) -> np.ndarray:
        return np.concatenate((self.r.to_array(), self.v.to_array()))
        
    @classmethod
    def from_array(cls, arr: np.ndarray):
        return cls(r=Vector3D.from_array(arr[0:3]), v=Vector3D.from_array(arr[3:6]))

# Orbital Constants
MU_EARTH = 398600.4418 # km^3 / s^2
R_EARTH = 6378.137 # km
J2 = 1.08263e-3

def compute_j2_acceleration(r_vec: np.ndarray) -> np.ndarray:
    """ Computes the J2 perturbation acceleration given position vector `r_vec` in ECI (km) """
    r_norm = np.linalg.norm(r_vec)
    if r_norm == 0:
        return np.zeros(3)
        
    x, y, z = r_vec
    
    # Equation defined in Hackathon Requirements Section 3.2
    factor = (3 * J2 * MU_EARTH * (R_EARTH**2)) / (2 * (r_norm**5))
    
    a_j2 = np.array([
        factor * x * (5 * (z/r_norm)**2 - 1),
        factor * y * (5 * (z/r_norm)**2 - 1),
        factor * z * (5 * (z/r_norm)**2 - 3)
    ])
    
    return a_j2

def equations_of_motion(t: float, state: np.ndarray) -> np.ndarray:
    """ Returns the derivative of the state vector: [v, a] """
    r_vec = state[0:3]
    v_vec = state[3:6]
    
    r_norm = np.linalg.norm(r_vec)
    if r_norm == 0:
        return np.zeros(6)
        
    # Point mass gravity
    a_point_mass = -(MU_EARTH / (r_norm**3)) * r_vec
    
    # J2 Perturbation
    a_j2 = compute_j2_acceleration(r_vec)
    
    # Total acceleration
    a_total = a_point_mass + a_j2
    
    # return [dx/dt, dy/dt, dz/dt, dvx/dt, dvy/dt, dvz/dt]
    return np.concatenate((v_vec, a_total))

def propagate_rk4(state: np.ndarray, dt_seconds: float) -> np.ndarray:
    """ Performs one step of 4th-order Runge-Kutta numerical integration using dt (seconds) """
    max_step = 10.0 # 10 seconds max per sub-step
    steps = int(np.ceil(dt_seconds / max_step))
    if steps == 0:
        return state
    sub_dt = dt_seconds / steps
    
    current_state = np.copy(state)
    for _ in range(steps):
        k1 = equations_of_motion(0, current_state)
        k2 = equations_of_motion(0, current_state + 0.5 * sub_dt * k1)
        k3 = equations_of_motion(0, current_state + 0.5 * sub_dt * k2)
        k4 = equations_of_motion(0, current_state + sub_dt * k3)
        current_state = current_state + (sub_dt / 6.0) * (k1 + 2 * k2 + 2 * k3 + k4)
        
    return current_state
