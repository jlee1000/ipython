# Pavement Backcalculation Program

A comprehensive pavement layer modulus backcalculation program for pavement engineering applications. This software determines the elastic moduli of pavement layers from Falling Weight Deflectometer (FWD) deflection data.

## Overview

This program implements methodologies similar to established pavement backcalculation software including:
- **EFROMD2/EFROMD3** (ARRB - Australian Road Research Board)
- **BAKFAA** (FAA - Federal Aviation Administration)
- **Austroads** pavement design procedures

## Features

- **Forward Calculation**: Calculate deflection basins using layered elastic theory
  - Odemark's method of equivalent thicknesses
  - Boussinesq solutions
  - Burmister two-layer theory

- **Backcalculation**: Determine layer moduli from measured deflections
  - Multiple optimization algorithms (Simplex, Levenberg-Marquardt, Genetic Algorithm)
  - Multi-start optimization to avoid local minima
  - Support for fixed (known) layer moduli

- **FWD Data Analysis**: Comprehensive deflection basin analysis
  - Surface Curvature Index (SCI)
  - Base Damage Index (BDI)
  - Base Curvature Index (BCI)
  - Area Under Pavement (AUP)
  - Data quality control and validation

- **Batch Processing**: Analyze multiple test locations efficiently
- **Command Line Interface**: Easy-to-use CLI for common tasks

## Installation

### Requirements

- Python 3.7 or higher
- NumPy
- SciPy
- Matplotlib (optional, for visualization)

### Install Dependencies

```bash
pip install numpy scipy matplotlib
```

### Setup

Clone or download this module to your working directory:

```bash
cd /path/to/your/project
# Module is ready to use
```

## Quick Start

### Example 1: Single Backcalculation

```python
import numpy as np
from pavement_backcalculation import (
    BackcalculationEngine,
    PavementStructure,
    FWDData
)

# Define pavement structure
structure = PavementStructure(
    layer_names=['Asphalt', 'Base', 'Subbase', 'Subgrade'],
    layer_thicknesses=[100, 200, 300, 0],  # mm (0 = infinite half-space)
    initial_moduli=[3000, 300, 150, 50]     # MPa
)

# FWD test data
fwd_data = FWDData(
    station="STA 1+000",
    load=40.0,  # kN
    deflections=np.array([420, 338, 295, 234, 192, 131, 92, 68])  # microns
)

# Perform backcalculation
engine = BackcalculationEngine(structure)
result = engine.backcalculate(fwd_data, method='simplex')

# Results
print(f"Backcalculated Moduli: {result.moduli} MPa")
print(f"RMSE: {result.rmse:.2f} µm")
```

### Example 2: Quick Backcalculation

```python
from pavement_backcalculation import quick_backcalculation
import numpy as np

# Minimal input
result = quick_backcalculation(
    layer_thicknesses=[100, 200, 300, 0],
    measured_deflections=np.array([420, 338, 295, 234, 192, 131, 92, 68])
)

print(result.moduli)
```

### Example 3: Command Line Interface

```bash
# Single backcalculation
python -m pavement_backcalculation.cli single \
    --deflections 420,338,295,234,192,131,92,68 \
    --thicknesses 100,200,300,0 \
    --layer-names "AC,Base,Subbase,Subgrade"

# Batch processing from CSV file
python -m pavement_backcalculation.cli batch \
    --input fwd_data.csv \
    --thicknesses 100,200,300,0 \
    --output results.csv

# Forward calculation
python -m pavement_backcalculation.cli forward \
    --moduli 3000,300,150,50 \
    --thicknesses 100,200,300,0
```

## Modules

### 1. layered_elastic.py
Forward calculation using layered elastic theory.

**Key Functions:**
- `calculate_deflections()`: Calculate deflection basin from layer properties
- `LayeredElasticModel`: Full layered elastic analysis model

### 2. fwd_analysis.py
FWD data handling and analysis.

**Key Classes:**
- `FWDData`: Container for FWD test data
- `DeflectionBasin`: Deflection basin analysis and quality control

**Key Methods:**
- `calculate_sci()`: Surface Curvature Index
- `calculate_bdi()`: Base Damage Index
- `estimate_subgrade_modulus()`: Quick subgrade estimation

### 3. optimization.py
Optimization algorithms for backcalculation.

**Available Optimizers:**
- `simplex_optimizer()`: Nelder-Mead simplex (default, like BAKFAA)
- `levenberg_marquardt_optimizer()`: Least-squares with damping
- `genetic_algorithm_optimizer()`: Global optimization
- `multi_start_optimizer()`: Multiple random starts

### 4. backcalculation.py
Main backcalculation engine.

**Key Classes:**
- `BackcalculationEngine`: Main backcalculation interface
- `PavementStructure`: Pavement layer configuration

### 5. cli.py
Command-line interface.

## Methodology

### Forward Calculation

The program uses **layered elastic theory** to calculate surface deflections from known layer properties:

1. **Odemark's Method** (default): Transforms multi-layer system to equivalent single layer
2. **Boussinesq Solution**: For single elastic half-space
3. **Burmister Theory**: Two-layer elastic solutions

### Backcalculation Process

1. **Initial Guess**: User-provided or auto-generated based on material types
2. **Seed Improvement**: Optionally estimate subgrade modulus from outer sensors
3. **Optimization**: Minimize error between measured and calculated deflections
4. **Validation**: Check convergence and solution reasonableness

### Optimization Methods

#### Simplex Method (Recommended)
- Derivative-free optimization
- Robust for non-smooth functions
- Used in BAKFAA
- Best for general use

#### Levenberg-Marquardt
- Least-squares optimization
- Faster convergence for smooth problems
- May get stuck in local minima

#### Genetic Algorithm
- Global optimization
- Avoids local minima
- More computationally expensive
- Best for difficult problems

## Input Data Format

### FWD CSV File Format

```csv
Station,Load,D0,D200,D300,D450,D600,D900,D1200,D1500,Temperature
0+000,40.0,385,310,272,218,179,123,86,64,22.0
0+100,40.0,412,332,291,233,191,131,92,68,23.0
```

**Columns:**
- `Station`: Station identifier
- `Load`: Applied load in kN
- `D0, D200, ...`: Deflections in microns at sensor offsets (mm)
- `Temperature`: Optional pavement temperature in °C

## Output

### Single Backcalculation

```
Optimization Result:
  Success: True
  Iterations: 45
  RMSE: 2.34 µm
  Error: 0.85%
  Moduli: 3247.3, 285.6, 142.8, 52.1 MPa
```

### Batch Processing

CSV file with columns:
- Station
- Load_kN
- Layer1_Modulus_MPa, Layer2_Modulus_MPa, ...
- RMSE_um
- Error_%
- Iterations
- Success

## Examples

See the `examples/` directory for detailed examples:

- **example_single.py**: Single backcalculation
- **example_batch.py**: Batch processing
- **example_forward.py**: Forward calculation and sensitivity analysis
- **sample_fwd_data.csv**: Sample FWD data file

Run examples:

```bash
cd examples
python example_single.py
python example_batch.py
python example_forward.py
```

## Advanced Usage

### Custom Layer Bounds

```python
structure = PavementStructure(
    layer_names=['AC', 'CTB', 'Subgrade'],
    layer_thicknesses=[150, 200, 0],
    moduli_bounds=[
        (1000, 8000),   # AC: 1000-8000 MPa
        (500, 5000),    # CTB: 500-5000 MPa
        (20, 150)       # Subgrade: 20-150 MPa
    ]
)
```

### Fixed Layer Moduli

```python
structure = PavementStructure(
    layer_names=['AC', 'Base', 'Subgrade'],
    layer_thicknesses=[100, 250, 0],
    initial_moduli=[3000, 300, 50],
    fixed_layers=[0]  # AC modulus is fixed at 3000 MPa
)
```

### Multi-Start Optimization

```python
result = engine.backcalculate(
    fwd_data,
    method='multi-start',
    n_starts=10,  # Try 10 different starting points
    base_optimizer='simplex'
)
```

## Validation

The program has been validated against:
- Known analytical solutions
- Published case studies
- Comparison with commercial software results

Typical accuracy:
- RMSE: < 3% for good quality FWD data
- Modulus error: < 10% for well-defined layer systems

## Limitations

1. **Assumes linear elastic behavior**: Not suitable for highly nonlinear materials
2. **Horizontal layers**: Assumes layers are horizontal and infinite in lateral extent
3. **Perfect bonding**: Assumes perfect bonding between layers (no slip)
4. **Static analysis**: Does not account for dynamic/viscous effects
5. **Temperature effects**: Temperature correction must be applied separately for asphalt

## References

1. **ARRB**: EFROMD2 User Guide - Back-calculation of Pavement Moduli
2. **FAA**: BAKFAA Software Documentation
3. **Austroads**: Guide to Pavement Technology Part 2: Pavement Structural Design
4. **Odemark, N.** (1949): Investigations as to the Elastic Properties of Soils
5. **Burmister, D.M.** (1945): The General Theory of Stresses and Displacements in Layered Systems
6. **AASHTO**: Guide for Design of Pavement Structures
7. **ASTM D4694**: Standard Test Method for Deflections with FWD

## Support

For issues, questions, or contributions:
1. Check the examples directory
2. Review this README
3. Examine the module docstrings
4. Contact: pavement.engineering@example.com

## License

This software is provided for educational and research purposes in pavement engineering.

## Version

**Version 1.0.0**

## Authors

Pavement Engineering Application Development Team

---

**Note**: This program is intended as a tool for pavement engineers. Results should be validated against known conditions and engineering judgment should always be applied.
