"""
FWD Data Analysis Module

Handles Falling Weight Deflectometer (FWD) data processing and analysis.
Includes deflection basin analysis, quality control, and data validation.

References:
- ASTM D4694: Standard Test Method for Deflections with a Falling-Weight-Type Impulse Load Device
- AASHTO R 32: Standard Practice for Geotechnical Investigation and Sampling by Test Pit
"""

import numpy as np
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass, field
import warnings


@dataclass
class FWDData:
    """
    Represents FWD test data from a single test location.

    Attributes:
        station: Station/location identifier
        load: Applied load in kN
        plate_radius: Load plate radius in mm
        sensor_offsets: Radial distances of deflection sensors in mm
        deflections: Measured deflections in microns (µm)
        temperature: Pavement surface temperature in °C (optional)
        date: Test date
        comments: Additional notes
    """
    station: str
    load: float
    plate_radius: float = 150.0
    sensor_offsets: np.ndarray = field(default_factory=lambda: np.array([0, 200, 300, 450, 600, 900, 1200, 1500]))
    deflections: np.ndarray = field(default_factory=lambda: np.array([]))
    temperature: Optional[float] = None
    date: Optional[str] = None
    comments: str = ""

    def __post_init__(self):
        """Validate FWD data after initialization."""
        if self.load <= 0:
            raise ValueError("Load must be positive")

        if len(self.deflections) > 0 and len(self.deflections) != len(self.sensor_offsets):
            raise ValueError("Number of deflections must match number of sensor offsets")

        # Check for reasonable deflection values
        if len(self.deflections) > 0:
            if np.any(self.deflections < 0):
                raise ValueError("Deflections cannot be negative")

            if np.any(self.deflections > 10000):
                warnings.warn(f"Station {self.station}: Very large deflections detected (> 10000 µm)")

    def normalize_load(self, target_load: float = 40.0) -> np.ndarray:
        """
        Normalize deflections to a target load level.

        Assumes linear elastic behavior: deflection proportional to load.

        Args:
            target_load: Target load in kN

        Returns:
            Normalized deflections in microns
        """
        return self.deflections * (target_load / self.load)

    def calculate_area(self, max_offset: Optional[float] = None) -> float:
        """
        Calculate Area Under the Pavement (AUP) parameter.

        AUP is the area under the deflection basin curve, used as a
        structural capacity indicator.

        Args:
            max_offset: Maximum radial distance to include (mm)

        Returns:
            Area in mm·µm
        """
        if max_offset is None:
            r = self.sensor_offsets
            d = self.deflections
        else:
            mask = self.sensor_offsets <= max_offset
            r = self.sensor_offsets[mask]
            d = self.deflections[mask]

        # Trapezoidal integration
        area = np.trapz(d, r)
        return area

    def calculate_sci(self) -> float:
        """
        Calculate Surface Curvature Index (SCI).

        SCI = D0 - D300 (or D0 - D12 in inches)
        Indicates upper layer condition.

        Returns:
            SCI value in microns
        """
        if len(self.deflections) < 3:
            raise ValueError("Need at least 3 deflection sensors for SCI")

        # Find deflection at 0 mm and ~300 mm
        d0 = self.deflections[0]

        # Find closest to 300 mm
        idx_300 = np.argmin(np.abs(self.sensor_offsets - 300))
        d300 = self.deflections[idx_300]

        return d0 - d300

    def calculate_bdi(self) -> float:
        """
        Calculate Base Damage Index (BDI).

        BDI = D300 - D600 (or D12 - D24 in inches)
        Indicates base layer condition.

        Returns:
            BDI value in microns
        """
        if len(self.deflections) < 5:
            raise ValueError("Need at least 5 deflection sensors for BDI")

        # Find deflections at ~300 mm and ~600 mm
        idx_300 = np.argmin(np.abs(self.sensor_offsets - 300))
        idx_600 = np.argmin(np.abs(self.sensor_offsets - 600))

        d300 = self.deflections[idx_300]
        d600 = self.deflections[idx_600]

        return d300 - d600

    def calculate_bci(self) -> float:
        """
        Calculate Base Curvature Index (BCI).

        BCI = D600 - D900
        Alternative indicator of base/subbase condition.

        Returns:
            BCI value in microns
        """
        if len(self.deflections) < 6:
            raise ValueError("Need at least 6 deflection sensors for BCI")

        idx_600 = np.argmin(np.abs(self.sensor_offsets - 600))
        idx_900 = np.argmin(np.abs(self.sensor_offsets - 900))

        d600 = self.deflections[idx_600]
        d900 = self.deflections[idx_900]

        return d600 - d900


@dataclass
class DeflectionBasin:
    """
    Analysis and quality control for deflection basin data.
    """

    @staticmethod
    def check_monotonic(fwd_data: FWDData, tolerance: float = 0.05) -> Tuple[bool, List[int]]:
        """
        Check if deflection basin is monotonically decreasing.

        Args:
            fwd_data: FWD data to check
            tolerance: Relative tolerance for violations (5% default)

        Returns:
            Tuple of (is_valid, list of violating indices)
        """
        violations = []

        for i in range(len(fwd_data.deflections) - 1):
            d_current = fwd_data.deflections[i]
            d_next = fwd_data.deflections[i + 1]

            # Check if next deflection is larger than current
            if d_next > d_current * (1 + tolerance):
                violations.append(i + 1)

        is_valid = len(violations) == 0
        return is_valid, violations

    @staticmethod
    def fit_polynomial(
        fwd_data: FWDData,
        degree: int = 3
    ) -> Tuple[np.ndarray, float]:
        """
        Fit polynomial to deflection basin for smoothing/interpolation.

        Args:
            fwd_data: FWD data
            degree: Polynomial degree

        Returns:
            Tuple of (polynomial coefficients, R-squared value)
        """
        # Fit in log space for better behavior
        log_r = np.log10(fwd_data.sensor_offsets + 1)
        log_d = np.log10(fwd_data.deflections + 1)

        coeffs = np.polyfit(log_r, log_d, degree)
        fitted = np.polyval(coeffs, log_r)

        # Calculate R-squared
        ss_res = np.sum((log_d - fitted) ** 2)
        ss_tot = np.sum((log_d - np.mean(log_d)) ** 2)
        r_squared = 1 - (ss_res / ss_tot)

        return coeffs, r_squared

    @staticmethod
    def detect_outliers(
        fwd_data_list: List[FWDData],
        threshold: float = 2.0
    ) -> List[int]:
        """
        Detect outlier deflection basins using z-score method.

        Args:
            fwd_data_list: List of FWD data from multiple stations
            threshold: Z-score threshold for outlier detection

        Returns:
            List of indices of outlier data
        """
        if len(fwd_data_list) < 3:
            return []

        # Use center deflection as primary indicator
        d0_values = np.array([fwd.deflections[0] for fwd in fwd_data_list])

        # Calculate z-scores
        mean_d0 = np.mean(d0_values)
        std_d0 = np.std(d0_values)

        if std_d0 == 0:
            return []

        z_scores = np.abs((d0_values - mean_d0) / std_d0)

        # Find outliers
        outliers = np.where(z_scores > threshold)[0].tolist()

        return outliers

    @staticmethod
    def estimate_subgrade_modulus(fwd_data: FWDData) -> float:
        """
        Estimate subgrade modulus using simplified method.

        Uses outer deflection sensors and assumes Boussinesq solution.

        Args:
            fwd_data: FWD data

        Returns:
            Estimated subgrade modulus in MPa
        """
        # Use farthest sensor (typically 1200 or 1500 mm)
        r_outer = fwd_data.sensor_offsets[-1] / 1000  # Convert to m
        d_outer = fwd_data.deflections[-1] / 1e6  # Convert to m
        P = fwd_data.load * 1000  # Convert to N
        nu = 0.35  # Assumed Poisson's ratio

        # Boussinesq solution: w = (P * (1-nu^2)) / (pi * E * r)
        E_sub = (P * (1 - nu**2)) / (np.pi * r_outer * d_outer)

        # Convert to MPa
        E_sub_MPa = E_sub / 1e6

        return E_sub_MPa


def load_fwd_csv(filename: str) -> List[FWDData]:
    """
    Load FWD data from CSV file.

    Expected format:
    Station,Load,D0,D200,D300,D450,D600,D900,D1200,D1500,Temperature

    Args:
        filename: Path to CSV file

    Returns:
        List of FWDData objects
    """
    import csv

    fwd_data_list = []

    with open(filename, 'r') as f:
        reader = csv.DictReader(f)

        for row in reader:
            station = row['Station']
            load = float(row['Load'])

            # Extract deflections
            deflections = []
            sensor_offsets = []

            for key in row.keys():
                if key.startswith('D') and key[1:].isdigit():
                    offset = int(key[1:])
                    deflection = float(row[key])
                    sensor_offsets.append(offset)
                    deflections.append(deflection)

            # Get temperature if available
            temperature = float(row['Temperature']) if 'Temperature' in row and row['Temperature'] else None

            fwd_data = FWDData(
                station=station,
                load=load,
                sensor_offsets=np.array(sensor_offsets),
                deflections=np.array(deflections),
                temperature=temperature
            )

            fwd_data_list.append(fwd_data)

    return fwd_data_list


if __name__ == "__main__":
    # Example usage
    print("FWD Data Analysis - Example")
    print("=" * 50)

    # Create sample FWD data
    fwd = FWDData(
        station="STA 1+000",
        load=40.0,
        deflections=np.array([400, 320, 280, 220, 180, 120, 80, 60])
    )

    print(f"\nStation: {fwd.station}")
    print(f"Load: {fwd.load} kN")
    print(f"Center Deflection: {fwd.deflections[0]:.1f} µm")

    # Calculate indices
    print(f"\nDeflection Basin Indices:")
    print(f"  SCI (Surface Curvature Index): {fwd.calculate_sci():.1f} µm")
    print(f"  BDI (Base Damage Index):       {fwd.calculate_bdi():.1f} µm")
    print(f"  BCI (Base Curvature Index):    {fwd.calculate_bci():.1f} µm")
    print(f"  AUP (Area Under Pavement):     {fwd.calculate_area():.0f} mm·µm")

    # Estimate subgrade modulus
    E_sub = DeflectionBasin.estimate_subgrade_modulus(fwd)
    print(f"\nEstimated Subgrade Modulus: {E_sub:.1f} MPa")

    # Check monotonic
    is_valid, violations = DeflectionBasin.check_monotonic(fwd)
    print(f"\nDeflection Basin Valid: {is_valid}")
