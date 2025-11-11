"""
Optimization Algorithms for Backcalculation

Implements various optimization methods used in pavement backcalculation:
- Nelder-Mead Simplex (used in BAKFAA)
- Levenberg-Marquardt
- Genetic Algorithms
- Differential Evolution

References:
- Nelder & Mead (1965): Simplex Method
- BAKFAA: FAA Backcalculation Software
- EFROMD2: ARRB Backcalculation Program
"""

import numpy as np
from typing import Callable, Tuple, Optional, List, Dict
from scipy.optimize import minimize, differential_evolution, least_squares
from dataclasses import dataclass
import warnings


@dataclass
class OptimizationResult:
    """
    Container for optimization results.

    Attributes:
        moduli: Optimized layer moduli in MPa
        success: Whether optimization converged successfully
        iterations: Number of iterations performed
        rmse: Root mean square error between measured and calculated deflections
        error_percent: Percentage error
        message: Optimization status message
    """
    moduli: np.ndarray
    success: bool
    iterations: int
    rmse: float
    error_percent: float
    message: str = ""

    def __str__(self):
        result = f"Optimization Result:\n"
        result += f"  Success: {self.success}\n"
        result += f"  Iterations: {self.iterations}\n"
        result += f"  RMSE: {self.rmse:.2f} µm\n"
        result += f"  Error: {self.error_percent:.2f}%\n"
        result += f"  Moduli: {', '.join([f'{m:.1f}' for m in self.moduli])} MPa\n"
        if self.message:
            result += f"  Message: {self.message}"
        return result


class BackcalculationOptimizer:
    """
    Base class for backcalculation optimization algorithms.
    """

    def __init__(
        self,
        forward_calc_func: Callable,
        measured_deflections: np.ndarray,
        initial_guess: np.ndarray,
        bounds: Optional[List[Tuple[float, float]]] = None,
        weights: Optional[np.ndarray] = None
    ):
        """
        Initialize optimizer.

        Args:
            forward_calc_func: Function that calculates deflections from moduli
                               Signature: func(moduli: np.ndarray) -> np.ndarray
            measured_deflections: Measured FWD deflections in microns
            initial_guess: Initial guess for layer moduli in MPa
            bounds: List of (min, max) bounds for each modulus
            weights: Weights for each deflection sensor (default: equal weights)
        """
        self.forward_calc = forward_calc_func
        self.measured = measured_deflections
        self.initial_guess = np.array(initial_guess)
        self.n_layers = len(initial_guess)

        # Set default bounds if not provided
        if bounds is None:
            bounds = [(10, 50000)] * self.n_layers  # MPa
        self.bounds = bounds

        # Set weights (closer sensors typically weighted more)
        if weights is None:
            # Default: exponentially decreasing weights
            weights = np.exp(-np.arange(len(measured_deflections)) * 0.1)
            weights = weights / np.sum(weights)  # Normalize
        self.weights = weights

        # Track iteration count
        self.iteration_count = 0
        self.best_rmse = np.inf

    def objective_function(self, moduli: np.ndarray) -> float:
        """
        Calculate weighted root mean square error.

        Args:
            moduli: Layer moduli to evaluate

        Returns:
            RMSE value
        """
        self.iteration_count += 1

        try:
            calculated = self.forward_calc(moduli)

            # Calculate weighted residuals
            residuals = (self.measured - calculated) * np.sqrt(self.weights)

            # Root mean square error
            rmse = np.sqrt(np.mean(residuals**2))

            # Track best solution
            if rmse < self.best_rmse:
                self.best_rmse = rmse

            return rmse

        except Exception as e:
            warnings.warn(f"Error in forward calculation: {e}")
            return 1e10  # Large penalty for invalid solutions

    def residual_function(self, moduli: np.ndarray) -> np.ndarray:
        """
        Calculate weighted residuals for least-squares methods.

        Args:
            moduli: Layer moduli to evaluate

        Returns:
            Array of weighted residuals
        """
        try:
            calculated = self.forward_calc(moduli)
            residuals = (self.measured - calculated) * np.sqrt(self.weights)
            return residuals
        except Exception as e:
            return np.ones_like(self.measured) * 1e10


def simplex_optimizer(
    forward_calc_func: Callable,
    measured_deflections: np.ndarray,
    initial_guess: np.ndarray,
    bounds: Optional[List[Tuple[float, float]]] = None,
    max_iterations: int = 1000,
    tolerance: float = 0.01,
    **kwargs
) -> OptimizationResult:
    """
    Nelder-Mead Simplex optimization (used in BAKFAA).

    This is a derivative-free optimization method that is robust
    for non-smooth objective functions.

    Args:
        forward_calc_func: Forward calculation function
        measured_deflections: Measured deflections in microns
        initial_guess: Initial moduli guess in MPa
        bounds: Bounds for each modulus
        max_iterations: Maximum iterations
        tolerance: Convergence tolerance
        **kwargs: Additional arguments

    Returns:
        OptimizationResult object
    """
    optimizer = BackcalculationOptimizer(
        forward_calc_func,
        measured_deflections,
        initial_guess,
        bounds
    )

    # Nelder-Mead with bounds enforcement
    result = minimize(
        optimizer.objective_function,
        initial_guess,
        method='Nelder-Mead',
        options={
            'maxiter': max_iterations,
            'xatol': tolerance,
            'fatol': tolerance,
            'adaptive': True
        }
    )

    # Enforce bounds on final solution
    moduli = np.clip(result.x, [b[0] for b in optimizer.bounds], [b[1] for b in optimizer.bounds])

    # Calculate final error
    final_deflections = forward_calc_func(moduli)
    rmse = np.sqrt(np.mean((measured_deflections - final_deflections)**2))
    error_percent = 100 * rmse / np.mean(measured_deflections)

    return OptimizationResult(
        moduli=moduli,
        success=result.success,
        iterations=optimizer.iteration_count,
        rmse=rmse,
        error_percent=error_percent,
        message=result.message
    )


def levenberg_marquardt_optimizer(
    forward_calc_func: Callable,
    measured_deflections: np.ndarray,
    initial_guess: np.ndarray,
    bounds: Optional[List[Tuple[float, float]]] = None,
    max_iterations: int = 100,
    **kwargs
) -> OptimizationResult:
    """
    Levenberg-Marquardt optimization (least-squares with damping).

    Efficient for problems where Jacobian can be approximated.
    Good for well-behaved problems.

    Args:
        forward_calc_func: Forward calculation function
        measured_deflections: Measured deflections in microns
        initial_guess: Initial moduli guess in MPa
        bounds: Bounds for each modulus
        max_iterations: Maximum iterations
        **kwargs: Additional arguments

    Returns:
        OptimizationResult object
    """
    optimizer = BackcalculationOptimizer(
        forward_calc_func,
        measured_deflections,
        initial_guess,
        bounds
    )

    # Prepare bounds for least_squares
    lb = [b[0] for b in optimizer.bounds]
    ub = [b[1] for b in optimizer.bounds]

    result = least_squares(
        optimizer.residual_function,
        initial_guess,
        bounds=(lb, ub),
        method='trf',  # Trust Region Reflective
        max_nfev=max_iterations * len(initial_guess),
        ftol=1e-6,
        xtol=1e-6
    )

    moduli = result.x

    # Calculate final error
    final_deflections = forward_calc_func(moduli)
    rmse = np.sqrt(np.mean((measured_deflections - final_deflections)**2))
    error_percent = 100 * rmse / np.mean(measured_deflections)

    return OptimizationResult(
        moduli=moduli,
        success=result.success,
        iterations=result.nfev,
        rmse=rmse,
        error_percent=error_percent,
        message=result.message
    )


def genetic_algorithm_optimizer(
    forward_calc_func: Callable,
    measured_deflections: np.ndarray,
    initial_guess: np.ndarray,
    bounds: Optional[List[Tuple[float, float]]] = None,
    max_iterations: int = 100,
    population_size: int = 50,
    **kwargs
) -> OptimizationResult:
    """
    Genetic Algorithm optimization using differential evolution.

    Global optimization method, good for avoiding local minima.
    More computationally expensive but more robust.

    Args:
        forward_calc_func: Forward calculation function
        measured_deflections: Measured deflections in microns
        initial_guess: Initial moduli guess in MPa
        bounds: Bounds for each modulus
        max_iterations: Maximum iterations (generations)
        population_size: Population size per parameter
        **kwargs: Additional arguments

    Returns:
        OptimizationResult object
    """
    optimizer = BackcalculationOptimizer(
        forward_calc_func,
        measured_deflections,
        initial_guess,
        bounds
    )

    # Differential Evolution
    result = differential_evolution(
        optimizer.objective_function,
        optimizer.bounds,
        strategy='best1bin',
        maxiter=max_iterations,
        popsize=population_size,
        tol=0.01,
        mutation=(0.5, 1.5),
        recombination=0.7,
        seed=42,
        polish=True  # Use L-BFGS-B to polish final result
    )

    moduli = result.x

    # Calculate final error
    final_deflections = forward_calc_func(moduli)
    rmse = np.sqrt(np.mean((measured_deflections - final_deflections)**2))
    error_percent = 100 * rmse / np.mean(measured_deflections)

    return OptimizationResult(
        moduli=moduli,
        success=result.success,
        iterations=optimizer.iteration_count,
        rmse=rmse,
        error_percent=error_percent,
        message=result.message
    )


def multi_start_optimizer(
    forward_calc_func: Callable,
    measured_deflections: np.ndarray,
    initial_guess: np.ndarray,
    bounds: Optional[List[Tuple[float, float]]] = None,
    n_starts: int = 5,
    base_optimizer: str = 'simplex',
    **kwargs
) -> OptimizationResult:
    """
    Multi-start optimization to avoid local minima.

    Runs optimization from multiple random starting points and
    returns the best solution.

    Args:
        forward_calc_func: Forward calculation function
        measured_deflections: Measured deflections in microns
        initial_guess: Initial moduli guess in MPa
        bounds: Bounds for each modulus
        n_starts: Number of random starts
        base_optimizer: Base optimization method ('simplex', 'lm', or 'ga')
        **kwargs: Additional arguments

    Returns:
        OptimizationResult object (best solution)
    """
    if bounds is None:
        bounds = [(10, 50000)] * len(initial_guess)

    # Select optimizer
    if base_optimizer == 'simplex':
        opt_func = simplex_optimizer
    elif base_optimizer == 'lm':
        opt_func = levenberg_marquardt_optimizer
    elif base_optimizer == 'ga':
        opt_func = genetic_algorithm_optimizer
    else:
        raise ValueError(f"Unknown optimizer: {base_optimizer}")

    best_result = None
    best_rmse = np.inf

    # First try with provided initial guess
    results = []
    result = opt_func(forward_calc_func, measured_deflections, initial_guess, bounds, **kwargs)
    results.append(result)

    if result.rmse < best_rmse:
        best_rmse = result.rmse
        best_result = result

    # Try additional random starts
    for i in range(n_starts - 1):
        # Generate random initial guess within bounds
        random_guess = np.array([
            np.random.uniform(b[0], b[1]) for b in bounds
        ])

        result = opt_func(forward_calc_func, measured_deflections, random_guess, bounds, **kwargs)
        results.append(result)

        if result.rmse < best_rmse:
            best_rmse = result.rmse
            best_result = result

    return best_result


if __name__ == "__main__":
    # Example usage
    print("Optimization Algorithms - Example")
    print("=" * 50)

    # Create a simple forward calculation function
    def simple_forward(moduli):
        """Simplified forward calculation for testing."""
        # This would normally call the layered elastic model
        # For demo, use a simple empirical relationship
        return np.array([
            1000 / moduli[0]**0.5,
            800 / moduli[1]**0.3,
            600 / moduli[2]**0.2,
            400 / moduli[3]**0.1
        ]) * 100

    # "Measured" deflections (synthetic)
    true_moduli = np.array([3000, 300, 150, 50])
    measured = simple_forward(true_moduli) + np.random.normal(0, 2, 4)

    # Initial guess (deliberately poor)
    initial_guess = np.array([2000, 200, 100, 40])

    print("\nTrue moduli:", true_moduli, "MPa")
    print("Initial guess:", initial_guess, "MPa")
    print("Measured deflections:", measured, "µm")

    # Test different optimizers
    print("\n" + "=" * 50)
    print("Simplex Optimization:")
    result = simplex_optimizer(simple_forward, measured, initial_guess)
    print(result)

    print("\n" + "=" * 50)
    print("Levenberg-Marquardt Optimization:")
    result = levenberg_marquardt_optimizer(simple_forward, measured, initial_guess)
    print(result)
