"""
Pavement Backcalculation Module

A comprehensive pavement layer modulus backcalculation program based on
methodologies from EFROMD2/3, BAKFAA, and Austroads.

This module provides:
- Forward calculation using layered elastic theory
- Backcalculation of layer moduli from FWD deflection data
- Multiple optimization algorithms
- Support for stress-dependent materials

Author: Pavement Engineering Application
Version: 1.0.0
"""

from .layered_elastic import LayeredElasticModel, calculate_deflections, PavementLayer
from .backcalculation import BackcalculationEngine, PavementStructure
from .fwd_analysis import FWDData, DeflectionBasin
from .optimization import simplex_optimizer, genetic_algorithm_optimizer

__version__ = '1.0.0'
__all__ = [
    'LayeredElasticModel',
    'PavementLayer',
    'BackcalculationEngine',
    'PavementStructure',
    'FWDData',
    'DeflectionBasin',
    'calculate_deflections',
    'simplex_optimizer',
    'genetic_algorithm_optimizer'
]
