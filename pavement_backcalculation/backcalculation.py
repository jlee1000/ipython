"""
Pavement Backcalculation Engine

Main module for backcalculating pavement layer moduli from FWD deflection data.
Integrates layered elastic theory with optimization algorithms.

Based on methodologies from:
- EFROMD2/3 (ARRB)
- BAKFAA (FAA)
- Austroads pavement design guides

Author: Pavement Engineering Application
"""

import numpy as np
from typing import List, Tuple, Optional, Dict, Callable
from dataclasses import dataclass
import warnings

from .layered_elastic import LayeredElasticModel, PavementLayer, calculate_deflections
from .fwd_analysis import FWDData, DeflectionBasin
from .optimization import (
    simplex_optimizer,
    levenberg_marquardt_optimizer,
    genetic_algorithm_optimizer,
    multi_start_optimizer,
    OptimizationResult
)


@dataclass
class PavementStructure:
    """
    Defines the pavement structure for backcalculation.

    Attributes:
        layer_names: Names of each layer (e.g., ['AC', 'Base', 'Subbase', 'Subgrade'])
        layer_thicknesses: Thickness of each layer in mm (0 for infinite half-space)
        poisson_ratios: Poisson's ratio for each layer
        initial_moduli: Initial guess for moduli in MPa
        moduli_bounds: (min, max) bounds for each layer modulus
        fixed_layers: Indices of layers with fixed (known) moduli
    """
    layer_names: List[str]
    layer_thicknesses: List[float]
    poisson_ratios: Optional[List[float]] = None
    initial_moduli: Optional[List[float]] = None
    moduli_bounds: Optional[List[Tuple[float, float]]] = None
    fixed_layers: Optional[List[int]] = None

    def __post_init__(self):
        """Set defaults and validate structure."""
        n_layers = len(self.layer_names)

        if self.poisson_ratios is None:
            # Default Poisson's ratios
            # AC: 0.35, Granular: 0.35, Subgrade: 0.40
            self.poisson_ratios = [0.35] * (n_layers - 1) + [0.40]

        if self.initial_moduli is None:
            # Default initial guesses based on typical values
            defaults = {
                'AC': 3000, 'Asphalt': 3000, 'HMA': 3000,
                'Base': 300, 'CTB': 2000, 'Cement': 2000,
                'Subbase': 150, 'Granular': 200,
                'Subgrade': 50, 'Formation': 40
            }

            self.initial_moduli = []
            for name in self.layer_names:
                # Match layer name to defaults
                modulus = 200  # Default fallback
                for key, val in defaults.items():
                    if key.lower() in name.lower():
                        modulus = val
                        break
                self.initial_moduli.append(modulus)

        if self.moduli_bounds is None:
            # Default bounds based on material types
            self.moduli_bounds = []
            for name in self.layer_names:
                if any(x in name.upper() for x in ['AC', 'ASPHALT', 'HMA']):
                    bounds = (500, 15000)
                elif any(x in name.upper() for x in ['CTB', 'CEMENT', 'STABILIZED']):
                    bounds = (500, 10000)
                elif any(x in name.upper() for x in ['BASE', 'GRANULAR']):
                    bounds = (50, 1000)
                elif any(x in name.upper() for x in ['SUBBASE']):
                    bounds = (30, 500)
                else:  # Subgrade
                    bounds = (10, 200)
                self.moduli_bounds.append(bounds)

        if self.fixed_layers is None:
            self.fixed_layers = []

        # Validate
        if len(self.layer_thicknesses) != n_layers:
            raise ValueError("Number of thicknesses must match number of layers")
        if len(self.poisson_ratios) != n_layers:
            raise ValueError("Number of Poisson's ratios must match number of layers")


class BackcalculationEngine:
    """
    Main engine for pavement layer modulus backcalculation.

    Example:
        >>> # Define pavement structure
        >>> structure = PavementStructure(
        ...     layer_names=['AC', 'Base', 'Subbase', 'Subgrade'],
        ...     layer_thicknesses=[100, 200, 300, 0]
        ... )
        >>>
        >>> # Create FWD data
        >>> fwd_data = FWDData(
        ...     station='Test',
        ...     load=40.0,
        ...     deflections=np.array([400, 320, 280, 220, 180, 120, 80, 60])
        ... )
        >>>
        >>> # Perform backcalculation
        >>> engine = BackcalculationEngine(structure)
        >>> result = engine.backcalculate(fwd_data)
        >>> print(result.moduli)
    """

    def __init__(
        self,
        pavement_structure: PavementStructure,
        forward_method: str = 'odemark',
        verbose: bool = True
    ):
        """
        Initialize backcalculation engine.

        Args:
            pavement_structure: PavementStructure defining the pavement
            forward_method: Forward calculation method ('odemark', 'boussinesq', 'burmister')
            verbose: Print progress messages
        """
        self.structure = pavement_structure
        self.forward_method = forward_method
        self.verbose = verbose

    def backcalculate(
        self,
        fwd_data: FWDData,
        method: str = 'simplex',
        seed_method: str = 'auto',
        **kwargs
    ) -> OptimizationResult:
        """
        Backcalculate layer moduli from FWD deflection data.

        Args:
            fwd_data: FWD deflection data
            method: Optimization method ('simplex', 'lm', 'ga', 'multi-start')
            seed_method: Method to improve initial guess ('auto', 'subgrade', 'none')
            **kwargs: Additional arguments passed to optimizer

        Returns:
            OptimizationResult with backcalculated moduli
        """
        # Validate input data
        is_valid, violations = DeflectionBasin.check_monotonic(fwd_data)
        if not is_valid:
            warnings.warn(f"Deflection basin not monotonic at sensors: {violations}")

        # Improve initial guess if requested
        initial_guess = np.array(self.structure.initial_moduli)

        if seed_method == 'auto' or seed_method == 'subgrade':
            # Estimate subgrade modulus from outer sensors
            E_sub_est = DeflectionBasin.estimate_subgrade_modulus(fwd_data)
            initial_guess[-1] = E_sub_est

            if self.verbose:
                print(f"Estimated subgrade modulus: {E_sub_est:.1f} MPa")

        # Create forward calculation function
        def forward_calc(moduli: np.ndarray) -> np.ndarray:
            """Forward calculation wrapper."""
            # Handle fixed layers
            full_moduli = moduli.copy() if len(moduli) == len(self.structure.layer_names) else self._insert_fixed_moduli(moduli)

            # Calculate deflections
            deflections = calculate_deflections(
                layer_moduli=full_moduli.tolist(),
                layer_thicknesses=self.structure.layer_thicknesses,
                poisson_ratios=self.structure.poisson_ratios,
                load=fwd_data.load,
                radius=fwd_data.plate_radius,
                sensor_offsets=fwd_data.sensor_offsets
            )

            return deflections

        # Prepare for optimization (handle fixed layers)
        opt_initial_guess, opt_bounds = self._prepare_optimization_params(initial_guess)

        if self.verbose:
            print(f"\nStarting backcalculation using {method} method...")
            print(f"Initial guess: {initial_guess}")

        # Select and run optimizer
        if method == 'simplex':
            result = simplex_optimizer(
                forward_calc,
                fwd_data.deflections,
                opt_initial_guess,
                opt_bounds,
                **kwargs
            )
        elif method == 'lm':
            result = levenberg_marquardt_optimizer(
                forward_calc,
                fwd_data.deflections,
                opt_initial_guess,
                opt_bounds,
                **kwargs
            )
        elif method == 'ga':
            result = genetic_algorithm_optimizer(
                forward_calc,
                fwd_data.deflections,
                opt_initial_guess,
                opt_bounds,
                **kwargs
            )
        elif method == 'multi-start':
            result = multi_start_optimizer(
                forward_calc,
                fwd_data.deflections,
                opt_initial_guess,
                opt_bounds,
                **kwargs
            )
        else:
            raise ValueError(f"Unknown optimization method: {method}")

        # Insert fixed moduli back into result
        if self.structure.fixed_layers:
            full_moduli = self._insert_fixed_moduli(result.moduli)
            result.moduli = full_moduli

        if self.verbose:
            print(f"\n{result}")
            self._print_comparison(fwd_data, result)

        return result

    def batch_backcalculate(
        self,
        fwd_data_list: List[FWDData],
        method: str = 'simplex',
        **kwargs
    ) -> List[OptimizationResult]:
        """
        Backcalculate multiple FWD test locations.

        Args:
            fwd_data_list: List of FWD data
            method: Optimization method
            **kwargs: Additional arguments

        Returns:
            List of OptimizationResult objects
        """
        results = []

        for i, fwd_data in enumerate(fwd_data_list):
            if self.verbose:
                print(f"\n{'='*60}")
                print(f"Processing Station {i+1}/{len(fwd_data_list)}: {fwd_data.station}")
                print(f"{'='*60}")

            result = self.backcalculate(fwd_data, method=method, **kwargs)
            results.append(result)

        # Summary statistics
        if self.verbose and len(results) > 1:
            self._print_batch_summary(results, fwd_data_list)

        return results

    def _prepare_optimization_params(
        self,
        initial_guess: np.ndarray
    ) -> Tuple[np.ndarray, List[Tuple[float, float]]]:
        """Prepare parameters for optimization, excluding fixed layers."""
        if not self.structure.fixed_layers:
            return initial_guess, self.structure.moduli_bounds

        # Remove fixed layers
        opt_guess = []
        opt_bounds = []

        for i, (guess, bounds) in enumerate(zip(initial_guess, self.structure.moduli_bounds)):
            if i not in self.structure.fixed_layers:
                opt_guess.append(guess)
                opt_bounds.append(bounds)

        return np.array(opt_guess), opt_bounds

    def _insert_fixed_moduli(self, optimized_moduli: np.ndarray) -> np.ndarray:
        """Insert fixed moduli back into the full moduli array."""
        if not self.structure.fixed_layers:
            return optimized_moduli

        full_moduli = np.zeros(len(self.structure.layer_names))
        opt_idx = 0

        for i in range(len(full_moduli)):
            if i in self.structure.fixed_layers:
                full_moduli[i] = self.structure.initial_moduli[i]
            else:
                full_moduli[i] = optimized_moduli[opt_idx]
                opt_idx += 1

        return full_moduli

    def _print_comparison(self, fwd_data: FWDData, result: OptimizationResult):
        """Print comparison of measured vs calculated deflections."""
        # Calculate final deflections
        calculated = calculate_deflections(
            layer_moduli=result.moduli.tolist(),
            layer_thicknesses=self.structure.layer_thicknesses,
            poisson_ratios=self.structure.poisson_ratios,
            load=fwd_data.load,
            radius=fwd_data.plate_radius,
            sensor_offsets=fwd_data.sensor_offsets
        )

        print("\nDeflection Comparison:")
        print(f"{'Sensor':>8} {'Measured':>12} {'Calculated':>12} {'Error':>12} {'% Error':>10}")
        print("-" * 60)

        for i, offset in enumerate(fwd_data.sensor_offsets):
            measured = fwd_data.deflections[i]
            calc = calculated[i]
            error = measured - calc
            pct_error = 100 * error / measured if measured > 0 else 0

            print(f"D{offset:>4.0f}    {measured:>10.1f}    {calc:>10.1f}    {error:>10.1f}    {pct_error:>9.1f}%")

    def _print_batch_summary(self, results: List[OptimizationResult], fwd_data_list: List[FWDData]):
        """Print summary statistics for batch backcalculation."""
        print("\n" + "="*60)
        print("BATCH BACKCALCULATION SUMMARY")
        print("="*60)

        # Extract moduli for each layer
        moduli_array = np.array([r.moduli for r in results])
        rmse_array = np.array([r.rmse for r in results])

        print(f"\nNumber of stations: {len(results)}")
        print(f"Average RMSE: {np.mean(rmse_array):.2f} µm")
        print(f"Std Dev RMSE: {np.std(rmse_array):.2f} µm")

        print(f"\nLayer Moduli Statistics (MPa):")
        print(f"{'Layer':20} {'Mean':>10} {'Std Dev':>10} {'Min':>10} {'Max':>10}")
        print("-" * 60)

        for i, name in enumerate(self.structure.layer_names):
            layer_moduli = moduli_array[:, i]
            print(f"{name:20} {np.mean(layer_moduli):10.1f} {np.std(layer_moduli):10.1f} "
                  f"{np.min(layer_moduli):10.1f} {np.max(layer_moduli):10.1f}")


def quick_backcalculation(
    layer_thicknesses: List[float],
    measured_deflections: np.ndarray,
    layer_names: Optional[List[str]] = None,
    load: float = 40.0,
    method: str = 'simplex'
) -> OptimizationResult:
    """
    Quick backcalculation with minimal setup.

    Args:
        layer_thicknesses: Thicknesses in mm (last layer 0 for half-space)
        measured_deflections: Measured deflections in microns
        layer_names: Optional layer names
        load: Applied load in kN
        method: Optimization method

    Returns:
        OptimizationResult
    """
    n_layers = len(layer_thicknesses)

    if layer_names is None:
        layer_names = [f"Layer_{i+1}" for i in range(n_layers-1)] + ['Subgrade']

    # Create structure
    structure = PavementStructure(
        layer_names=layer_names,
        layer_thicknesses=layer_thicknesses
    )

    # Create FWD data
    fwd_data = FWDData(
        station="Quick",
        load=load,
        deflections=measured_deflections
    )

    # Backcalculate
    engine = BackcalculationEngine(structure, verbose=False)
    result = engine.backcalculate(fwd_data, method=method)

    return result


if __name__ == "__main__":
    # Example usage
    print("Pavement Backcalculation Engine - Example")
    print("=" * 60)

    # Define pavement structure
    structure = PavementStructure(
        layer_names=['Asphalt', 'Base', 'Subbase', 'Subgrade'],
        layer_thicknesses=[100, 200, 300, 0],  # mm
        initial_moduli=[3000, 300, 150, 50]  # MPa
    )

    # Create synthetic FWD data
    # (In practice, this would be measured data)
    true_moduli = [3500, 280, 140, 55]
    sensor_offsets = np.array([0, 200, 300, 450, 600, 900, 1200, 1500])

    # Generate "measured" deflections
    measured = calculate_deflections(
        true_moduli,
        structure.layer_thicknesses,
        load=40.0,
        sensor_offsets=sensor_offsets
    )
    # Add some measurement noise
    measured = measured + np.random.normal(0, 2, len(measured))

    fwd_data = FWDData(
        station="Test Section 1+000",
        load=40.0,
        sensor_offsets=sensor_offsets,
        deflections=measured
    )

    print(f"\nTrue moduli: {true_moduli} MPa")
    print(f"Measured deflections: {measured}")

    # Perform backcalculation
    engine = BackcalculationEngine(structure)
    result = engine.backcalculate(fwd_data, method='simplex')

    print(f"\nBackcalculated moduli: {result.moduli}")
    print(f"True moduli:          {true_moduli}")
    print(f"Error:                {np.abs(result.moduli - true_moduli)}")
