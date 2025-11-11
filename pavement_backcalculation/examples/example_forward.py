#!/usr/bin/env python3
"""
Example: Forward Calculation

Demonstrates calculating deflections from known layer moduli.
Useful for:
- Validating backcalculation results
- Sensitivity analysis
- Pavement design
"""

import sys
sys.path.insert(0, '..')

import numpy as np
import matplotlib.pyplot as plt
from pavement_backcalculation import calculate_deflections


def main():
    print("Example: Forward Calculation (Deflection Prediction)")
    print("=" * 60)

    # Define pavement layers
    layer_moduli = [3000, 300, 150, 50]  # MPa
    layer_thicknesses = [100, 200, 300, 0]  # mm
    layer_names = ['Asphalt', 'Base', 'Subbase', 'Subgrade']

    print("\nPavement Structure:")
    for name, E, h in zip(layer_names, layer_moduli, layer_thicknesses):
        if h > 0:
            print(f"  {name:12s}: E = {E:5.0f} MPa, h = {h:3.0f} mm")
        else:
            print(f"  {name:12s}: E = {E:5.0f} MPa (infinite)")

    # Standard FWD configuration
    load = 40.0  # kN
    radius = 150.0  # mm
    sensor_offsets = np.array([0, 200, 300, 450, 600, 900, 1200, 1500])  # mm

    # Calculate deflections
    deflections = calculate_deflections(
        layer_moduli=layer_moduli,
        layer_thicknesses=layer_thicknesses,
        load=load,
        radius=radius,
        sensor_offsets=sensor_offsets
    )

    print(f"\nFWD Configuration:")
    print(f"  Load: {load} kN")
    print(f"  Plate radius: {radius} mm")

    print(f"\nCalculated Deflection Basin:")
    print(f"{'Sensor':>8} {'Offset (mm)':>12} {'Deflection (µm)':>18}")
    print("-" * 45)
    for i, (offset, defl) in enumerate(zip(sensor_offsets, deflections)):
        print(f"  D{i+1:d}     {offset:8.0f}          {defl:10.1f}")

    # Sensitivity analysis: Effect of AC modulus
    print("\n" + "=" * 60)
    print("SENSITIVITY ANALYSIS: Asphalt Modulus")
    print("=" * 60)

    ac_moduli_range = [1000, 2000, 3000, 4000, 5000, 6000]
    print(f"\n{'AC Modulus':>12} {'D0 (µm)':>12} {'SCI (µm)':>12}")
    print("-" * 40)

    for E_ac in ac_moduli_range:
        test_moduli = [E_ac, 300, 150, 50]
        defl = calculate_deflections(test_moduli, layer_thicknesses, load, radius, sensor_offsets)
        sci = defl[0] - defl[2]  # D0 - D300
        print(f"{E_ac:10.0f}    {defl[0]:10.1f}    {sci:10.1f}")

    # Sensitivity analysis: Effect of subgrade modulus
    print("\n" + "=" * 60)
    print("SENSITIVITY ANALYSIS: Subgrade Modulus")
    print("=" * 60)

    sg_moduli_range = [20, 30, 40, 50, 60, 80, 100]
    print(f"\n{'SG Modulus':>12} {'D0 (µm)':>12} {'D1500 (µm)':>12}")
    print("-" * 40)

    for E_sg in sg_moduli_range:
        test_moduli = [3000, 300, 150, E_sg]
        defl = calculate_deflections(test_moduli, layer_thicknesses, load, radius, sensor_offsets)
        print(f"{E_sg:10.0f}    {defl[0]:10.1f}    {defl[-1]:10.1f}")

    # Effect of layer thickness
    print("\n" + "=" * 60)
    print("SENSITIVITY ANALYSIS: Asphalt Thickness")
    print("=" * 60)

    ac_thickness_range = [50, 75, 100, 125, 150, 175, 200]
    print(f"\n{'AC Thick (mm)':>14} {'D0 (µm)':>12} {'SCI (µm)':>12}")
    print("-" * 40)

    for h_ac in ac_thickness_range:
        test_thicknesses = [h_ac, 200, 300, 0]
        defl = calculate_deflections(layer_moduli, test_thicknesses, load, radius, sensor_offsets)
        sci = defl[0] - defl[2]
        print(f"{h_ac:12.0f}      {defl[0]:10.1f}    {sci:10.1f}")

    print("\n" + "=" * 60)
    print("FORWARD CALCULATION COMPLETE")
    print("=" * 60)

    # Optional: Create visualization (requires matplotlib)
    try:
        create_deflection_basin_plot(sensor_offsets, deflections, layer_names, layer_moduli, layer_thicknesses)
    except Exception as e:
        print(f"\nNote: Could not create plot: {e}")


def create_deflection_basin_plot(offsets, deflections, names, moduli, thicknesses):
    """Create deflection basin visualization."""
    plt.figure(figsize=(10, 6))

    plt.subplot(1, 2, 1)
    plt.plot(offsets, deflections, 'bo-', linewidth=2, markersize=8)
    plt.xlabel('Radial Distance (mm)', fontsize=12)
    plt.ylabel('Deflection (µm)', fontsize=12)
    plt.title('Deflection Basin', fontsize=14, fontweight='bold')
    plt.grid(True, alpha=0.3)
    plt.gca().invert_yaxis()  # Invert so deflections go down

    # Add text box with layer info
    text = "Pavement Structure:\n"
    for name, E, h in zip(names, moduli, thicknesses):
        if h > 0:
            text += f"{name}: {E:.0f} MPa, {h:.0f} mm\n"
        else:
            text += f"{name}: {E:.0f} MPa\n"

    plt.subplot(1, 2, 2)
    plt.text(0.1, 0.5, text, fontsize=10, verticalalignment='center',
             bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))
    plt.axis('off')

    plt.tight_layout()
    plt.savefig('deflection_basin.png', dpi=150, bbox_inches='tight')
    print("\nDeflection basin plot saved to: deflection_basin.png")


if __name__ == "__main__":
    main()
