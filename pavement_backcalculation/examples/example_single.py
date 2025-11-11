#!/usr/bin/env python3
"""
Example: Single Backcalculation

Demonstrates backcalculating layer moduli from a single FWD test.
"""

import sys
sys.path.insert(0, '..')

import numpy as np
from pavement_backcalculation import (
    BackcalculationEngine,
    PavementStructure,
    FWDData
)


def main():
    print("Example: Single FWD Backcalculation")
    print("=" * 60)

    # Define pavement structure
    # Typical flexible pavement: Asphalt / Base / Subbase / Subgrade
    structure = PavementStructure(
        layer_names=['Asphalt', 'Crushed Stone Base', 'Granular Subbase', 'Subgrade'],
        layer_thicknesses=[100, 200, 300, 0],  # mm (0 = infinite half-space)
        initial_moduli=[3000, 300, 150, 50]     # MPa (initial guess)
    )

    print("\nPavement Structure:")
    for i, (name, thickness) in enumerate(zip(structure.layer_names, structure.layer_thicknesses)):
        if thickness > 0:
            print(f"  {name}: {thickness} mm")
        else:
            print(f"  {name}: infinite half-space")

    # FWD test data
    # This represents a typical FWD measurement
    fwd_data = FWDData(
        station="STA 1+250",
        load=40.0,  # kN
        plate_radius=150.0,  # mm
        sensor_offsets=np.array([0, 200, 300, 450, 600, 900, 1200, 1500]),  # mm
        deflections=np.array([420, 338, 295, 234, 192, 131, 92, 68]),  # microns
        temperature=25.0  # °C
    )

    print(f"\nFWD Test Data:")
    print(f"  Station: {fwd_data.station}")
    print(f"  Load: {fwd_data.load} kN")
    print(f"  Temperature: {fwd_data.temperature}°C")
    print(f"  Deflections: {fwd_data.deflections} µm")

    # Calculate deflection basin indices
    print(f"\nDeflection Basin Indices:")
    print(f"  SCI (Surface Curvature Index): {fwd_data.calculate_sci():.1f} µm")
    print(f"  BDI (Base Damage Index):       {fwd_data.calculate_bdi():.1f} µm")
    print(f"  BCI (Base Curvature Index):    {fwd_data.calculate_bci():.1f} µm")

    # Perform backcalculation
    print(f"\n" + "=" * 60)
    print("BACKCALCULATION")
    print("=" * 60)

    engine = BackcalculationEngine(structure, verbose=True)

    # Try different optimization methods
    methods = ['simplex', 'lm']

    for method in methods:
        print(f"\n{'='*60}")
        print(f"Method: {method.upper()}")
        print(f"{'='*60}")

        result = engine.backcalculate(fwd_data, method=method)

        print(f"\nBackcalculated Layer Moduli:")
        for i, (name, modulus) in enumerate(zip(structure.layer_names, result.moduli)):
            print(f"  {name:25s}: {modulus:8.1f} MPa")

    print(f"\n" + "=" * 60)
    print("ANALYSIS COMPLETE")
    print("=" * 60)


if __name__ == "__main__":
    main()
