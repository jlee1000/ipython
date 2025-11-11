#!/usr/bin/env python3
"""
Example: Batch Backcalculation

Demonstrates backcalculating multiple FWD test locations.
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
    print("Example: Batch FWD Backcalculation")
    print("=" * 60)

    # Define pavement structure (same for all test locations)
    structure = PavementStructure(
        layer_names=['AC Surface', 'Base Course', 'Subbase', 'Subgrade'],
        layer_thicknesses=[125, 250, 350, 0],  # mm
        initial_moduli=[3500, 350, 180, 60]    # MPa
    )

    print("\nPavement Structure:")
    for name, thickness in zip(structure.layer_names, structure.layer_thicknesses):
        if thickness > 0:
            print(f"  {name}: {thickness} mm")
        else:
            print(f"  {name}: infinite")

    # Create multiple FWD test data
    # Simulating tests along a pavement section
    fwd_data_list = [
        FWDData(
            station="0+000",
            load=40.0,
            deflections=np.array([385, 310, 272, 218, 179, 123, 86, 64]),
            temperature=22.0
        ),
        FWDData(
            station="0+100",
            load=40.0,
            deflections=np.array([412, 332, 291, 233, 191, 131, 92, 68]),
            temperature=23.0
        ),
        FWDData(
            station="0+200",
            load=40.0,
            deflections=np.array([395, 318, 279, 223, 183, 126, 88, 65]),
            temperature=23.5
        ),
        FWDData(
            station="0+300",
            load=40.0,
            deflections=np.array([445, 358, 314, 251, 206, 142, 99, 73]),
            temperature=24.0
        ),
        FWDData(
            station="0+400",
            load=40.0,
            deflections=np.array([402, 324, 284, 227, 186, 128, 89, 66]),
            temperature=24.5
        ),
    ]

    print(f"\nNumber of test stations: {len(fwd_data_list)}")

    # Perform batch backcalculation
    engine = BackcalculationEngine(structure, verbose=True)
    results = engine.batch_backcalculate(fwd_data_list, method='simplex')

    # Additional analysis: identify weak sections
    print("\n" + "=" * 60)
    print("PAVEMENT CONDITION ANALYSIS")
    print("=" * 60)

    # Extract moduli for each layer
    ac_moduli = [r.moduli[0] for r in results]
    base_moduli = [r.moduli[1] for r in results]
    subbase_moduli = [r.moduli[2] for r in results]
    subgrade_moduli = [r.moduli[3] for r in results]

    # Identify weak sections (below average modulus)
    avg_subgrade = np.mean(subgrade_moduli)
    print(f"\nAverage Subgrade Modulus: {avg_subgrade:.1f} MPa")

    print(f"\nWeak Sections (Subgrade < {avg_subgrade:.1f} MPa):")
    for i, (fwd, sg_mod) in enumerate(zip(fwd_data_list, subgrade_moduli)):
        if sg_mod < avg_subgrade:
            print(f"  {fwd.station}: {sg_mod:.1f} MPa (Center deflection: {fwd.deflections[0]:.0f} µm)")

    # Check for sections needing attention
    print(f"\nSections Requiring Attention:")
    for i, (fwd, result) in enumerate(zip(fwd_data_list, results)):
        if result.error_percent > 5.0:
            print(f"  {fwd.station}: High fit error ({result.error_percent:.1f}%)")
        if fwd.deflections[0] > 450:
            print(f"  {fwd.station}: High center deflection ({fwd.deflections[0]:.0f} µm)")
        if result.moduli[0] < 2000:
            print(f"  {fwd.station}: Low AC modulus ({result.moduli[0]:.0f} MPa)")

    print("\n" + "=" * 60)
    print("BATCH ANALYSIS COMPLETE")
    print("=" * 60)


if __name__ == "__main__":
    main()
