#!/usr/bin/env python3
"""
Command Line Interface for Pavement Backcalculation

Provides easy-to-use CLI for backcalculating pavement layer moduli.

Usage:
    python cli.py --help
    python cli.py single --deflections 400,320,280,220,180,120,80,60 --thicknesses 100,200,300,0
    python cli.py batch --input fwd_data.csv --output results.csv
"""

import argparse
import sys
import numpy as np
import csv
from typing import List
import json

from .backcalculation import (
    BackcalculationEngine,
    PavementStructure,
    quick_backcalculation
)
from .fwd_analysis import FWDData, load_fwd_csv
from .layered_elastic import calculate_deflections


def parse_float_list(s: str) -> List[float]:
    """Parse comma-separated float string."""
    return [float(x.strip()) for x in s.split(',')]


def parse_string_list(s: str) -> List[str]:
    """Parse comma-separated string."""
    return [x.strip() for x in s.split(',')]


def single_backcalculation(args):
    """Perform single backcalculation."""
    print("Pavement Backcalculation - Single Analysis")
    print("=" * 60)

    # Parse inputs
    deflections = np.array(parse_float_list(args.deflections))
    thicknesses = parse_float_list(args.thicknesses)

    layer_names = None
    if args.layer_names:
        layer_names = parse_string_list(args.layer_names)

    # Perform backcalculation
    result = quick_backcalculation(
        layer_thicknesses=thicknesses,
        measured_deflections=deflections,
        layer_names=layer_names,
        load=args.load,
        method=args.method
    )

    # Print results
    print(f"\n{result}")

    # Save to file if requested
    if args.output:
        save_single_result(args.output, result, thicknesses, layer_names)
        print(f"\nResults saved to: {args.output}")


def batch_backcalculation(args):
    """Perform batch backcalculation from CSV file."""
    print("Pavement Backcalculation - Batch Analysis")
    print("=" * 60)

    # Load FWD data
    print(f"\nLoading FWD data from: {args.input}")
    fwd_data_list = load_fwd_csv(args.input)
    print(f"Loaded {len(fwd_data_list)} test stations")

    # Parse layer configuration
    thicknesses = parse_float_list(args.thicknesses)
    layer_names = parse_string_list(args.layer_names) if args.layer_names else None

    if layer_names and len(layer_names) != len(thicknesses):
        print("Error: Number of layer names must match number of thicknesses")
        sys.exit(1)

    if not layer_names:
        layer_names = [f"Layer_{i+1}" for i in range(len(thicknesses)-1)] + ['Subgrade']

    # Create pavement structure
    structure = PavementStructure(
        layer_names=layer_names,
        layer_thicknesses=thicknesses
    )

    # Backcalculate
    engine = BackcalculationEngine(structure, verbose=args.verbose)
    results = engine.batch_backcalculate(fwd_data_list, method=args.method)

    # Save results
    if args.output:
        save_batch_results(args.output, results, fwd_data_list, structure)
        print(f"\nResults saved to: {args.output}")


def forward_calculation(args):
    """Perform forward calculation."""
    print("Pavement Forward Calculation")
    print("=" * 60)

    # Parse inputs
    moduli = parse_float_list(args.moduli)
    thicknesses = parse_float_list(args.thicknesses)

    if len(moduli) != len(thicknesses):
        print("Error: Number of moduli must match number of thicknesses")
        sys.exit(1)

    # Parse sensor offsets if provided
    if args.sensors:
        sensors = np.array(parse_float_list(args.sensors))
    else:
        sensors = np.array([0, 200, 300, 450, 600, 900, 1200, 1500])

    # Calculate deflections
    deflections = calculate_deflections(
        layer_moduli=moduli,
        layer_thicknesses=thicknesses,
        load=args.load,
        radius=args.radius,
        sensor_offsets=sensors
    )

    # Print results
    print(f"\nLayer Moduli: {moduli} MPa")
    print(f"Layer Thicknesses: {thicknesses} mm")
    print(f"Load: {args.load} kN")
    print(f"Plate Radius: {args.radius} mm")

    print(f"\nCalculated Deflections:")
    print(f"{'Sensor':>8} {'Deflection':>12}")
    print("-" * 25)
    for offset, deflection in zip(sensors, deflections):
        print(f"D{offset:>4.0f}    {deflection:>10.1f} µm")

    # Save to file if requested
    if args.output:
        with open(args.output, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['Sensor_Offset_mm', 'Deflection_um'])
            for offset, deflection in zip(sensors, deflections):
                writer.writerow([offset, deflection])
        print(f"\nResults saved to: {args.output}")


def save_single_result(filename: str, result, thicknesses, layer_names):
    """Save single backcalculation result to file."""
    if filename.endswith('.json'):
        data = {
            'layer_thicknesses_mm': thicknesses,
            'layer_names': layer_names,
            'backcalculated_moduli_MPa': result.moduli.tolist(),
            'rmse_um': result.rmse,
            'error_percent': result.error_percent,
            'iterations': result.iterations,
            'success': result.success
        }
        with open(filename, 'w') as f:
            json.dump(data, f, indent=2)
    else:
        # CSV format
        with open(filename, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['Layer', 'Thickness_mm', 'Modulus_MPa'])
            names = layer_names if layer_names else [f'Layer_{i+1}' for i in range(len(thicknesses))]
            for name, thickness, modulus in zip(names, thicknesses, result.moduli):
                writer.writerow([name, thickness, modulus])
            writer.writerow([])
            writer.writerow(['RMSE_um', result.rmse])
            writer.writerow(['Error_%', result.error_percent])
            writer.writerow(['Iterations', result.iterations])


def save_batch_results(filename: str, results, fwd_data_list, structure):
    """Save batch backcalculation results to CSV."""
    with open(filename, 'w', newline='') as f:
        writer = csv.writer(f)

        # Header
        header = ['Station', 'Load_kN']
        for name in structure.layer_names:
            header.append(f'{name}_Modulus_MPa')
        header.extend(['RMSE_um', 'Error_%', 'Iterations', 'Success'])

        writer.writerow(header)

        # Data rows
        for fwd_data, result in zip(fwd_data_list, results):
            row = [fwd_data.station, fwd_data.load]
            row.extend(result.moduli.tolist())
            row.extend([result.rmse, result.error_percent, result.iterations, result.success])
            writer.writerow(row)


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description='Pavement Layer Modulus Backcalculation Program',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  Single backcalculation:
    %(prog)s single -d 400,320,280,220,180,120,80,60 -t 100,200,300,0

  Batch backcalculation:
    %(prog)s batch -i fwd_data.csv -t 100,200,300,0 -o results.csv

  Forward calculation:
    %(prog)s forward -m 3000,300,150,50 -t 100,200,300,0
        """
    )

    subparsers = parser.add_subparsers(dest='command', help='Command to execute')

    # Single backcalculation
    single_parser = subparsers.add_parser('single', help='Single backcalculation')
    single_parser.add_argument('-d', '--deflections', required=True,
                              help='Comma-separated deflections in microns')
    single_parser.add_argument('-t', '--thicknesses', required=True,
                              help='Comma-separated layer thicknesses in mm (0 for half-space)')
    single_parser.add_argument('-n', '--layer-names',
                              help='Comma-separated layer names')
    single_parser.add_argument('-l', '--load', type=float, default=40.0,
                              help='Applied load in kN (default: 40)')
    single_parser.add_argument('-m', '--method', default='simplex',
                              choices=['simplex', 'lm', 'ga', 'multi-start'],
                              help='Optimization method (default: simplex)')
    single_parser.add_argument('-o', '--output',
                              help='Output file (CSV or JSON)')

    # Batch backcalculation
    batch_parser = subparsers.add_parser('batch', help='Batch backcalculation')
    batch_parser.add_argument('-i', '--input', required=True,
                             help='Input CSV file with FWD data')
    batch_parser.add_argument('-t', '--thicknesses', required=True,
                             help='Comma-separated layer thicknesses in mm')
    batch_parser.add_argument('-n', '--layer-names',
                             help='Comma-separated layer names')
    batch_parser.add_argument('-m', '--method', default='simplex',
                             choices=['simplex', 'lm', 'ga', 'multi-start'],
                             help='Optimization method (default: simplex)')
    batch_parser.add_argument('-o', '--output',
                             help='Output CSV file')
    batch_parser.add_argument('-v', '--verbose', action='store_true',
                             help='Verbose output')

    # Forward calculation
    forward_parser = subparsers.add_parser('forward', help='Forward calculation')
    forward_parser.add_argument('-m', '--moduli', required=True,
                               help='Comma-separated layer moduli in MPa')
    forward_parser.add_argument('-t', '--thicknesses', required=True,
                               help='Comma-separated layer thicknesses in mm')
    forward_parser.add_argument('-l', '--load', type=float, default=40.0,
                               help='Applied load in kN (default: 40)')
    forward_parser.add_argument('-r', '--radius', type=float, default=150.0,
                               help='Load plate radius in mm (default: 150)')
    forward_parser.add_argument('-s', '--sensors',
                               help='Comma-separated sensor offsets in mm')
    forward_parser.add_argument('-o', '--output',
                               help='Output CSV file')

    # Parse arguments
    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(1)

    # Execute command
    if args.command == 'single':
        single_backcalculation(args)
    elif args.command == 'batch':
        batch_backcalculation(args)
    elif args.command == 'forward':
        forward_calculation(args)


if __name__ == '__main__':
    main()
