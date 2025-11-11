"""
Layered Elastic Theory Module

Implements forward calculation of pavement deflections using layered elastic theory.
Based on Boussinesq solutions and Odemark's method of equivalent thicknesses.

References:
- Odemark (1949): Equivalent thickness method
- Burmister (1945): Layered elastic theory
- CIRCLY layered elastic analysis
"""

import numpy as np
from typing import List, Tuple, Optional
from dataclasses import dataclass


@dataclass
class PavementLayer:
    """
    Represents a pavement layer with its properties.

    Attributes:
        thickness: Layer thickness in mm
        elastic_modulus: Elastic modulus in MPa
        poisson_ratio: Poisson's ratio (dimensionless)
        name: Layer identifier (e.g., 'Asphalt', 'Base', 'Subbase', 'Subgrade')
    """
    thickness: float
    elastic_modulus: float
    poisson_ratio: float = 0.35
    name: str = ""

    def __post_init__(self):
        if self.elastic_modulus <= 0:
            raise ValueError("Elastic modulus must be positive")
        if not 0 <= self.poisson_ratio < 0.5:
            raise ValueError("Poisson's ratio must be between 0 and 0.5")
        if self.thickness < 0:
            raise ValueError("Thickness must be non-negative")


class LayeredElasticModel:
    """
    Layered elastic analysis model for pavement structures.

    Implements Odemark's method for calculating surface deflections
    under circular loaded areas.
    """

    def __init__(self, layers: List[PavementLayer]):
        """
        Initialize the layered elastic model.

        Args:
            layers: List of PavementLayer objects from top to bottom.
                    Last layer is assumed to be infinite half-space (subgrade).
        """
        if not layers:
            raise ValueError("At least one layer is required")

        self.layers = layers
        self.n_layers = len(layers)

    def calculate_deflection_basin(
        self,
        load: float,
        radius: float,
        radial_distances: np.ndarray,
        method: str = 'odemark'
    ) -> np.ndarray:
        """
        Calculate surface deflections at specified radial distances.

        Args:
            load: Applied load in kN
            radius: Load plate radius in mm
            radial_distances: Array of radial distances from load center in mm
            method: Calculation method ('odemark', 'boussinesq', or 'burmister')

        Returns:
            Array of surface deflections in microns (µm)
        """
        if method == 'odemark':
            return self._odemark_method(load, radius, radial_distances)
        elif method == 'boussinesq':
            return self._boussinesq_method(load, radius, radial_distances)
        elif method == 'burmister':
            return self._burmister_method(load, radius, radial_distances)
        else:
            raise ValueError(f"Unknown method: {method}")

    def _odemark_method(
        self,
        load: float,
        radius: float,
        radial_distances: np.ndarray
    ) -> np.ndarray:
        """
        Odemark's method of equivalent thicknesses.

        Converts multi-layer system to equivalent single layer on half-space
        using modular ratios and equivalent thickness transformations.
        """
        # Convert load from kN to N and distances to meters for calculations
        P = load * 1000  # N
        a = radius / 1000  # m
        r = radial_distances / 1000  # m

        # Calculate equivalent thickness on subgrade
        E_sub = self.layers[-1].elastic_modulus
        nu_sub = self.layers[-1].poisson_ratio

        H_eq = 0.0
        for i in range(self.n_layers - 1):
            layer = self.layers[i]
            h = layer.thickness / 1000  # m
            E = layer.elastic_modulus
            nu = layer.poisson_ratio

            # Odemark's transformation factor
            f = 0.9 * ((E / E_sub) ** (1/3))
            H_eq += f * h

        # Calculate deflections using simplified Boussinesq on equivalent system
        # Use uniform pressure distribution
        q = P / (np.pi * a**2)  # Pressure in N/m^2 = Pa
        E_sub_Pa = E_sub * 1e6  # Convert MPa to Pa

        deflections = np.zeros_like(r)

        for i, ri in enumerate(r):
            if ri < 1e-6:  # At center
                # Center deflection for uniformly loaded circular area
                w = (q * a * (1 - nu_sub**2) / E_sub_Pa) * 2
            else:
                # Simplified formula for points at distance r
                # Using Boussinesq integration formula
                if ri <= a:
                    # Inside loaded area - approximate formula
                    w = (q * a * (1 - nu_sub**2) / E_sub_Pa) * (
                        2 - (ri/a)**2
                    )
                else:
                    # Outside loaded area - use approximate inverse distance
                    w = (q * a**2 * (1 - nu_sub**2) / E_sub_Pa) * (a / ri)

            deflections[i] = w

        # Convert to microns
        deflections_microns = deflections * 1e6

        return deflections_microns

    def _boussinesq_method(
        self,
        load: float,
        radius: float,
        radial_distances: np.ndarray
    ) -> np.ndarray:
        """
        Simple Boussinesq solution for single elastic half-space.

        Assumes all layers behave as a single homogeneous material.
        Uses an effective modulus based on all layers.
        """
        P = load * 1000  # N
        a = radius / 1000  # m
        r = radial_distances / 1000  # m

        # Use weighted average modulus
        total_thickness = sum(layer.thickness for layer in self.layers[:-1])
        if total_thickness > 0:
            E_eff = 0
            for layer in self.layers[:-1]:
                weight = layer.thickness / total_thickness
                E_eff += weight * layer.elastic_modulus
            # Add subgrade contribution
            E_eff = (E_eff + self.layers[-1].elastic_modulus) / 2
        else:
            E_eff = self.layers[-1].elastic_modulus

        nu = self.layers[0].poisson_ratio
        E_Pa = E_eff * 1e6  # Convert to Pa

        # Uniform pressure
        q = P / (np.pi * a**2)

        deflections = np.zeros_like(r)

        for i, ri in enumerate(r):
            if ri < 1e-6:
                # Deflection at center of uniformly loaded circular area
                w = (q * a * (1 - nu**2) / E_Pa) * 2
            else:
                # Simplified deflection formula
                if ri <= a:
                    w = (q * a * (1 - nu**2) / E_Pa) * (2 - (ri/a)**2)
                else:
                    w = (q * a**2 * (1 - nu**2) / E_Pa) * (a / ri)

            deflections[i] = w

        return deflections * 1e6  # Convert to microns

    def _burmister_method(
        self,
        load: float,
        radius: float,
        radial_distances: np.ndarray
    ) -> np.ndarray:
        """
        Burmister's two-layer solution.

        More accurate for two-layer systems using stress distribution functions.
        """
        # Simplified Burmister approach for demonstration
        # Full implementation would use Burmister's charts or numerical integration

        if self.n_layers < 2:
            return self._boussinesq_method(load, radius, radial_distances)

        # Use equivalent modulus approach
        E1 = self.layers[0].elastic_modulus
        E2 = self.layers[-1].elastic_modulus
        h1 = self.layers[0].thickness / 1000  # m

        # Modular ratio
        modular_ratio = E1 / E2

        # Equivalent modulus (weighted average)
        E_eq = E2 * (1 + 0.5 * (modular_ratio - 1) * np.exp(-radial_distances / (2 * h1 * 1000)))

        # Calculate using equivalent modulus
        P = load * 1000  # N
        a = radius / 1000  # m
        r = radial_distances / 1000  # m
        nu = self.layers[0].poisson_ratio

        deflections = (P * (1 - nu**2)) / (a * np.pi * E_eq) * 2 / np.pi

        return deflections * 1e6  # Convert to microns



def calculate_deflections(
    layer_moduli: List[float],
    layer_thicknesses: List[float],
    poisson_ratios: Optional[List[float]] = None,
    load: float = 40.0,
    radius: float = 150.0,
    sensor_offsets: Optional[np.ndarray] = None
) -> np.ndarray:
    """
    Convenience function to calculate deflection basin.

    Args:
        layer_moduli: List of elastic moduli in MPa
        layer_thicknesses: List of thicknesses in mm (last layer can be 0 for half-space)
        poisson_ratios: List of Poisson's ratios (default 0.35 for all)
        load: Applied load in kN (default 40 kN, typical for FWD)
        radius: Load plate radius in mm (default 150 mm)
        sensor_offsets: Radial distances in mm (default FWD sensors: 0, 200, 300, 450, 600, 900, 1200, 1500)

    Returns:
        Array of deflections in microns
    """
    if sensor_offsets is None:
        # Standard FWD sensor configuration
        sensor_offsets = np.array([0, 200, 300, 450, 600, 900, 1200, 1500])

    if poisson_ratios is None:
        poisson_ratios = [0.35] * len(layer_moduli)

    # Create layers
    layers = []
    for i, (E, h, nu) in enumerate(zip(layer_moduli, layer_thicknesses, poisson_ratios)):
        layer_name = f"Layer_{i+1}"
        if i == len(layer_moduli) - 1:
            layer_name = "Subgrade"
        layers.append(PavementLayer(h, E, nu, layer_name))

    # Calculate deflections
    model = LayeredElasticModel(layers)
    deflections = model.calculate_deflection_basin(load, radius, sensor_offsets, method='odemark')

    return deflections


if __name__ == "__main__":
    # Example usage
    print("Layered Elastic Analysis - Example")
    print("=" * 50)

    # Define a typical flexible pavement structure
    moduli = [3000, 300, 150, 50]  # MPa
    thicknesses = [100, 200, 300, 0]  # mm (0 for infinite subgrade)

    deflections = calculate_deflections(moduli, thicknesses)

    print("\nPavement Structure:")
    print("  Layer 1 (AC):      E = 3000 MPa, h = 100 mm")
    print("  Layer 2 (Base):    E =  300 MPa, h = 200 mm")
    print("  Layer 3 (Subbase): E =  150 MPa, h = 300 mm")
    print("  Layer 4 (Subgrade): E =   50 MPa")

    print("\nCalculated Deflections (µm):")
    sensors = [0, 200, 300, 450, 600, 900, 1200, 1500]
    for offset, deflection in zip(sensors, deflections):
        print(f"  D{offset:4d}: {deflection:7.1f} µm")
