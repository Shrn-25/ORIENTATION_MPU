#!/usr/bin/env python3
"""
Early Fall Detection Research Pipeline
Automated system for fall detection using waist-mounted IMU sensor data
"""

import os
import sys
import json
import yaml
import logging
import numpy as np
import pandas as pd
from pathlib import Path
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass, asdict
from collections import defaultdict
import warnings
warnings.filterwarnings('ignore')

# Try to import tqdm for progress bars
try:
    from tqdm import tqdm
    TQDM_AVAILABLE = True
except ImportError:
    TQDM_AVAILABLE = False
    print("Install tqdm for progress bars: pip install tqdm")


# ============================================================================
# Configuration and Logging
# ============================================================================

class ColoredFormatter(logging.Formatter):
    """Colored log formatter for console output"""
    
    COLORS = {
        'DEBUG': '\033[36m',    # Cyan
        'INFO': '\033[32m',     # Green
        'WARNING': '\033[33m',  # Yellow
        'ERROR': '\033[31m',    # Red
        'CRITICAL': '\033[35m', # Magenta
        'RESET': '\033[0m'
    }
    
    def format(self, record):
        if hasattr(self, 'use_colors') and self.use_colors:
            levelname = record.levelname
            if levelname in self.COLORS:
                record.levelname = f"{self.COLORS[levelname]}{levelname}{self.COLORS['RESET']}"
        return super().format(record)


def setup_logging(config: dict) -> logging.Logger:
    """Setup logging configuration"""
    log_level = getattr(logging, config['logging']['level'])
    logger = logging.getLogger('FallDetection')
    logger.setLevel(log_level)
    
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(log_level)
    
    formatter = ColoredFormatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    formatter.use_colors = config['logging']['console_colors']
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    # File handler
    output_dir = Path(config['output']['results_dir'])
    output_dir.mkdir(exist_ok=True)
    
    file_handler = logging.FileHandler(
        output_dir / config['output']['debug_log'],
        mode='w'
    )
    file_handler.setLevel(logging.DEBUG)
    file_formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    file_handler.setFormatter(file_formatter)
    logger.addHandler(file_handler)
    
    return logger


def load_config(config_path: str = 'config.yaml') -> dict:
    """Load configuration from YAML file"""
    with open(config_path, 'r') as f:
        return yaml.safe_load(f)


# ============================================================================
# Data Structures
# ============================================================================

@dataclass
class IMUWindow:
    """Represents a 300ms window of IMU data"""
    file_path: str
    file_type: str  # 'Fall' or 'ADL'
    fall_type: Optional[str]  # e.g., 'LateralLeft', 'Forward', etc.
    adl_type: Optional[str]   # ADL activity type
    impact_time: float
    window_start: float
    window_end: float
    data: pd.DataFrame
    is_training: bool
    
    def __post_init__(self):
        """Validate window data"""
        if len(self.data) == 0:
            raise ValueError("Window data is empty")


@dataclass
class DetectionFeatures:
    """Features extracted from an IMU window"""
    # Stage 1: Free-fall
    vertical_accel_mean: float
    vertical_accel_min: float
    vertical_accel_std: float
    freefall_duration: float
    
    # Stage 2: Velocity spike
    vertical_velocity_max: float
    vertical_velocity_delta: float
    velocity_spike_rate: float
    
    # Stage 3: Jerk
    jerk_mean: float
    jerk_std: float
    jerk_max: float
    jerk_zscore_max: float
    
    # Stage 4: Orientation
    pitch_max: float
    roll_max: float
    pitch_delta: float
    roll_delta: float
    gyro_magnitude_max: float
    
    # Stage 5: SVM
    svm_mean: float
    svm_max: float
    svm_std: float
    
    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class BaselineStatistics:
    """ADL baseline statistics for adaptive thresholds"""
    vertical_accel_mean: float
    vertical_accel_std: float
    vertical_velocity_mean: float
    vertical_velocity_std: float
    jerk_mean: float
    jerk_std: float
    pitch_mean: float
    pitch_std: float
    roll_mean: float
    roll_std: float
    svm_mean: float
    svm_std: float
    
    def to_dict(self) -> dict:
        return asdict(self)
    
    @classmethod
    def from_dict(cls, d: dict):
        return cls(**d)


@dataclass
class DetectionResult:
    """Result of fall detection on a window"""
    window_id: str
    true_label: str  # 'Fall' or 'ADL'
    predicted_label: str
    confidence_scores: List[float]  # [stage1, stage2, stage3, stage4, stage5]
    stage_triggers: List[bool]      # Which stages triggered
    voting_result: bool             # Final voting decision
    features: DetectionFeatures
    
    @property
    def is_correct(self) -> bool:
        return self.true_label == self.predicted_label
    
    @property
    def is_true_positive(self) -> bool:
        return self.true_label == 'Fall' and self.predicted_label == 'Fall'
    
    @property
    def is_false_positive(self) -> bool:
        return self.true_label == 'ADL' and self.predicted_label == 'Fall'
    
    @property
    def is_true_negative(self) -> bool:
        return self.true_label == 'ADL' and self.predicted_label == 'ADL'
    
    @property
    def is_false_negative(self) -> bool:
        return self.true_label == 'Fall' and self.predicted_label == 'ADL'


@dataclass
class PerformanceMetrics:
    """Performance metrics for fall detection"""
    true_positives: int
    false_positives: int
    true_negatives: int
    false_negatives: int
    
    @property
    def sensitivity(self) -> float:
        """Recall: TP / (TP + FN)"""
        total = self.true_positives + self.false_negatives
        return self.true_positives / total if total > 0 else 0.0
    
    @property
    def specificity(self) -> float:
        """TN / (TN + FP)"""
        total = self.true_negatives + self.false_positives
        return self.true_negatives / total if total > 0 else 0.0
    
    @property
    def precision(self) -> float:
        """TP / (TP + FP)"""
        total = self.true_positives + self.false_positives
        return self.true_positives / total if total > 0 else 0.0
    
    @property
    def false_positive_rate(self) -> float:
        """FP / (FP + TN)"""
        total = self.false_positives + self.true_negatives
        return self.false_positives / total if total > 0 else 0.0
    
    @property
    def accuracy(self) -> float:
        """(TP + TN) / Total"""
        total = self.true_positives + self.false_positives + \
                self.true_negatives + self.false_negatives
        return (self.true_positives + self.true_negatives) / total if total > 0 else 0.0
    
    @property
    def f1_score(self) -> float:
        """Harmonic mean of precision and recall"""
        if self.precision + self.sensitivity == 0:
            return 0.0
        return 2 * (self.precision * self.sensitivity) / (self.precision + self.sensitivity)
    
    def to_dict(self) -> dict:
        return {
            'true_positives': self.true_positives,
            'false_positives': self.false_positives,
            'true_negatives': self.true_negatives,
            'false_negatives': self.false_negatives,
            'sensitivity': self.sensitivity,
            'specificity': self.specificity,
            'precision': self.precision,
            'false_positive_rate': self.false_positive_rate,
            'accuracy': self.accuracy,
            'f1_score': self.f1_score
        }


# ============================================================================
# Data Loader
# ============================================================================

class DataLoader:
    """Loads and parses IMU data files from directory structure"""
    
    def __init__(self, config: dict, logger: logging.Logger):
        self.config = config
        self.logger = logger
        self.root_path = Path(config['data']['root_path'])
        self.fall_files: List[Path] = []
        self.adl_files: List[Path] = []
        
    def load_from_directory(self) -> Tuple[List[Path], List[Path]]:
        """Load all Fall and ADL files from directory structure"""
        self.logger.info(f"Loading data from: {self.root_path}")
        
        # Load Fall files
        fall_dir = self.root_path / self.config['data']['fall_folder']
        if fall_dir.exists():
            self.fall_files = list(fall_dir.rglob('*.txt'))
            self.logger.info(f"Found {len(self.fall_files)} Fall files")
        else:
            self.logger.warning(f"Fall directory not found: {fall_dir}")
        
        # Load ADL files
        adl_dir = self.root_path / self.config['data']['adl_folder']
        if adl_dir.exists():
            self.adl_files = list(adl_dir.rglob('*.txt'))
            self.logger.info(f"Found {len(self.adl_files)} ADL files")
        else:
            self.logger.warning(f"ADL directory not found: {adl_dir}")
        
        return self.fall_files, self.adl_files
    
    def parse_txt_file(self, filepath: Path) -> Optional[pd.DataFrame]:
        """Parse semicolon-delimited TXT file with IMU data"""
        try:
            # Read with semicolon delimiter
            df = pd.read_csv(filepath, sep=';', skipinitialspace=True)
            
            # Expected columns
            expected_cols = [
                'Time(s)', 'acc_x(g)', 'acc_y(g)', 'acc_z(g)',
                'gyr_x(°/s)', 'gyr_y(°/s)', 'gyr_z(°/s)',
                'mag_x(G)', 'mag_y(G)', 'mag_z(G)',
                'SVM(g)', 'yaw(°)', 'pitch(°)', 'roll(°)'
            ]
            
            # Check if all expected columns exist
            missing_cols = set(expected_cols) - set(df.columns)
            if missing_cols:
                self.logger.warning(f"Missing columns in {filepath.name}: {missing_cols}")
                return None
            
            # Convert to numeric, handling any errors
            for col in expected_cols:
                df[col] = pd.to_numeric(df[col], errors='coerce')
            
            # Drop rows with NaN values
            df = df.dropna()
            
            if len(df) == 0:
                self.logger.warning(f"No valid data in {filepath.name}")
                return None
            
            return df
            
        except Exception as e:
            self.logger.error(f"Error parsing {filepath.name}: {e}")
            return None
    
    def get_fall_type(self, filepath: Path) -> str:
        """Extract fall type from file path or name"""
        # Common fall types in datasets
        fall_types = ['Forward', 'Backward', 'LateralLeft', 'LateralRight', 
                      'Lateral', 'Frontal', 'Back', 'Left', 'Right']
        
        path_str = str(filepath)
        for fall_type in fall_types:
            if fall_type.lower() in path_str.lower():
                return fall_type
        
        # Default to parent directory name
        return filepath.parent.name
    
    def get_adl_type(self, filepath: Path) -> str:
        """Extract ADL type from file path or name"""
        return filepath.parent.name


# ============================================================================
# Impact Detector
# ============================================================================

class ImpactDetector:
    """Detects impact points and extracts pre-impact windows"""
    
    def __init__(self, config: dict, logger: logging.Logger):
        self.config = config
        self.logger = logger
        self.window_size = config['window']['size_seconds']
        self.min_samples = config['window']['min_samples']
    
    def detect_impact(self, data: pd.DataFrame) -> Tuple[float, float]:
        """Find maximum SVM value (impact point)"""
        if 'SVM(g)' not in data.columns:
            raise ValueError("SVM(g) column not found")
        
        max_idx = data['SVM(g)'].idxmax()
        impact_time = data.loc[max_idx, 'Time(s)']
        svm_value = data.loc[max_idx, 'SVM(g)']
        
        return impact_time, svm_value
    
    def extract_window(self, data: pd.DataFrame, impact_time: float) -> Optional[pd.DataFrame]:
        """Extract 300ms window BEFORE impact"""
        window_start = impact_time - self.window_size
        window_end = impact_time
        
        # Extract window data
        window_data = data[
            (data['Time(s)'] >= window_start) & 
            (data['Time(s)'] < window_end)
        ].copy()
        
        if len(window_data) < self.min_samples:
            self.logger.debug(
                f"Window too short: {len(window_data)} samples "
                f"(min: {self.min_samples})"
            )
            return None
        
        return window_data
    
    def extract_random_window(self, data: pd.DataFrame) -> Optional[pd.DataFrame]:
        """Extract random 300ms window for ADL files"""
        time_col = data['Time(s)']
        min_time = time_col.min()
        max_time = time_col.max()
        
        # Ensure we have enough time for a full window
        if max_time - min_time < self.window_size:
            return None
        
        # Random start time
        max_start = max_time - self.window_size
        window_start = np.random.uniform(min_time, max_start)
        window_end = window_start + self.window_size
        
        window_data = data[
            (data['Time(s)'] >= window_start) & 
            (data['Time(s)'] < window_end)
        ].copy()
        
        if len(window_data) < self.min_samples:
            return None
        
        return window_data
    
    def validate_window(self, window: pd.DataFrame) -> bool:
        """Validate window integrity"""
        if window is None or len(window) < self.min_samples:
            return False
        
        # Check for required columns
        required_cols = ['acc_x(g)', 'acc_y(g)', 'acc_z(g)', 
                        'gyr_x(°/s)', 'gyr_y(°/s)', 'gyr_z(°/s)',
                        'pitch(°)', 'roll(°)', 'SVM(g)']
        
        if not all(col in window.columns for col in required_cols):
            return False
        
        # Check for NaN values
        if window[required_cols].isnull().any().any():
            return False
        
        return True


# ============================================================================
# Feature Extractor
# ============================================================================

class FeatureExtractor:
    """Extracts features from IMU windows for fall detection stages"""
    
    def __init__(self, config: dict, logger: logging.Logger):
        self.config = config
        self.logger = logger
        self.gravity = config['features']['gravity']
    
    def compute_vertical_acceleration(self, window: pd.DataFrame) -> np.ndarray:
        """
        Transform acceleration to body frame using pitch/roll
        Extract vertical (z-axis in body frame) acceleration
        """
        acc_x = window['acc_x(g)'].values
        acc_y = window['acc_y(g)'].values
        acc_z = window['acc_z(g)'].values
        pitch = np.radians(window['pitch(°)'].values)
        roll = np.radians(window['roll(°)'].values)
        
        # Transform to body frame
        # Simplified rotation: vertical ≈ -acc_z * cos(pitch) * cos(roll)
        vertical_accel = -acc_z * np.cos(pitch) * np.cos(roll)
        
        return vertical_accel
    
    def compute_velocity(self, accel_signal: np.ndarray, time_values: np.ndarray) -> np.ndarray:
        """Integrate acceleration to get velocity"""
        dt = np.diff(time_values)
        dt = np.append(dt, dt[-1])  # Pad to match length
        velocity = np.cumsum(accel_signal * dt)
        return velocity
    
    def compute_jerk(self, accel_signal: np.ndarray, time_values: np.ndarray) -> np.ndarray:
        """Compute jerk (rate of change of acceleration)"""
        dt = np.diff(time_values)
        jerk = np.diff(accel_signal) / dt
        jerk = np.append(jerk, jerk[-1])  # Pad to match length
        return jerk
    
    def compute_gyro_magnitude(self, window: pd.DataFrame) -> np.ndarray:
        """Compute gyroscope magnitude (rate of rotation)"""
        gyr_x = window['gyr_x(°/s)'].values
        gyr_y = window['gyr_y(°/s)'].values
        gyr_z = window['gyr_z(°/s)'].values
        
        magnitude = np.sqrt(gyr_x**2 + gyr_y**2 + gyr_z**2)
        return magnitude
    
    def extract_all_features(self, window: pd.DataFrame) -> DetectionFeatures:
        """Extract all features needed for 5-stage detection"""
        time_values = window['Time(s)'].values
        
        # Stage 1: Free-fall features
        vertical_accel = self.compute_vertical_acceleration(window)
        vertical_accel_mean = np.mean(vertical_accel)
        vertical_accel_min = np.min(vertical_accel)
        vertical_accel_std = np.std(vertical_accel)
        
        # Count how long acceleration stays in freefall range
        freefall_range = self.config['features']['freefall_gravity_range']
        in_freefall = (np.abs(vertical_accel) >= freefall_range[0]) & \
                      (np.abs(vertical_accel) <= freefall_range[1])
        freefall_duration = np.sum(in_freefall) / len(vertical_accel)
        
        # Stage 2: Velocity features
        vertical_velocity = self.compute_velocity(vertical_accel, time_values)
        vertical_velocity_max = np.max(np.abs(vertical_velocity))
        vertical_velocity_delta = vertical_velocity[-1] - vertical_velocity[0]
        velocity_spike_rate = np.max(np.abs(np.diff(vertical_velocity)))
        
        # Stage 3: Jerk features
        jerk = self.compute_jerk(vertical_accel, time_values)
        jerk_mean = np.mean(np.abs(jerk))
        jerk_std = np.std(jerk)
        jerk_max = np.max(np.abs(jerk))
        
        # Z-score for jerk
        if jerk_std > 0:
            jerk_zscores = (np.abs(jerk) - jerk_mean) / jerk_std
            jerk_zscore_max = np.max(jerk_zscores)
        else:
            jerk_zscore_max = 0.0
        
        # Stage 4: Orientation features
        pitch = window['pitch(°)'].values
        roll = window['roll(°)'].values
        pitch_max = np.max(np.abs(pitch))
        roll_max = np.max(np.abs(roll))
        pitch_delta = np.max(pitch) - np.min(pitch)
        roll_delta = np.max(roll) - np.min(roll)
        
        gyro_magnitude = self.compute_gyro_magnitude(window)
        gyro_magnitude_max = np.max(gyro_magnitude)
        
        # Stage 5: SVM features
        svm = window['SVM(g)'].values
        svm_mean = np.mean(svm)
        svm_max = np.max(svm)
        svm_std = np.std(svm)
        
        return DetectionFeatures(
            vertical_accel_mean=vertical_accel_mean,
            vertical_accel_min=vertical_accel_min,
            vertical_accel_std=vertical_accel_std,
            freefall_duration=freefall_duration,
            vertical_velocity_max=vertical_velocity_max,
            vertical_velocity_delta=vertical_velocity_delta,
            velocity_spike_rate=velocity_spike_rate,
            jerk_mean=jerk_mean,
            jerk_std=jerk_std,
            jerk_max=jerk_max,
            jerk_zscore_max=jerk_zscore_max,
            pitch_max=pitch_max,
            roll_max=roll_max,
            pitch_delta=pitch_delta,
            roll_delta=roll_delta,
            gyro_magnitude_max=gyro_magnitude_max,
            svm_mean=svm_mean,
            svm_max=svm_max,
            svm_std=svm_std
        )


# ============================================================================
# Baseline Calculator
# ============================================================================

class BaselineCalculator:
    """Learns baseline statistics from ADL windows"""
    
    def __init__(self, config: dict, logger: logging.Logger):
        self.config = config
        self.logger = logger
        self.baseline: Optional[BaselineStatistics] = None
    
    def learn_from_adl_windows(self, windows: List[IMUWindow], 
                               feature_extractor: FeatureExtractor) -> BaselineStatistics:
        """Learn ADL baseline from training ADL windows"""
        self.logger.info(f"Learning baseline from {len(windows)} ADL windows")
        
        all_features = []
        for window in windows:
            try:
                features = feature_extractor.extract_all_features(window.data)
                all_features.append(features)
            except Exception as e:
                self.logger.warning(f"Error extracting features: {e}")
                continue
        
        if not all_features:
            raise ValueError("No valid features extracted for baseline calculation")
        
        # Compute statistics
        vertical_accels = [f.vertical_accel_mean for f in all_features]
        vertical_velocities = [f.vertical_velocity_max for f in all_features]
        jerks = [f.jerk_mean for f in all_features]
        pitches = [f.pitch_max for f in all_features]
        rolls = [f.roll_max for f in all_features]
        svms = [f.svm_mean for f in all_features]
        
        self.baseline = BaselineStatistics(
            vertical_accel_mean=np.mean(vertical_accels),
            vertical_accel_std=np.std(vertical_accels),
            vertical_velocity_mean=np.mean(vertical_velocities),
            vertical_velocity_std=np.std(vertical_velocities),
            jerk_mean=np.mean(jerks),
            jerk_std=np.std(jerks),
            pitch_mean=np.mean(pitches),
            pitch_std=np.std(pitches),
            roll_mean=np.mean(rolls),
            roll_std=np.std(rolls),
            svm_mean=np.mean(svms),
            svm_std=np.std(svms)
        )
        
        self.logger.info("Baseline statistics computed successfully")
        return self.baseline


# ============================================================================
# Fall Detector (5 Stages)
# ============================================================================

class FallDetector:
    """Multi-stage fall detection with adaptive thresholds"""
    
    def __init__(self, config: dict, logger: logging.Logger, 
                 baseline: BaselineStatistics):
        self.config = config
        self.logger = logger
        self.baseline = baseline
    
    def stage_freefall(self, features: DetectionFeatures, k: float) -> Tuple[bool, float]:
        """
        Stage 1: Free-fall detection
        Returns (triggered, confidence_score)
        """
        threshold = self.baseline.vertical_accel_mean + \
                   (k * self.baseline.vertical_accel_std)
        
        # Check if vertical acceleration is low (approaching freefall)
        triggered = (abs(features.vertical_accel_mean) < threshold and 
                    features.freefall_duration > 0.3)
        
        # Confidence: how much below threshold
        if triggered:
            confidence = 1.0 - (abs(features.vertical_accel_mean) / threshold)
        else:
            confidence = 0.0
        
        return triggered, confidence
    
    def stage_velocity(self, features: DetectionFeatures, k: float) -> Tuple[bool, float]:
        """
        Stage 2: Velocity spike detection
        Returns (triggered, confidence_score)
        """
        threshold = self.baseline.vertical_velocity_mean + \
                   (k * self.baseline.vertical_velocity_std)
        
        triggered = features.vertical_velocity_max > threshold
        
        # Confidence: how much above threshold
        if triggered:
            confidence = min((features.vertical_velocity_max - threshold) / threshold, 1.0)
        else:
            confidence = 0.0
        
        return triggered, confidence
    
    def stage_jerk(self, features: DetectionFeatures, 
                  zscore_threshold: float) -> Tuple[bool, float]:
        """
        Stage 3: Jerk analysis
        Returns (triggered, confidence_score)
        """
        triggered = features.jerk_zscore_max > zscore_threshold
        
        # Confidence: normalized z-score
        if triggered:
            confidence = min(features.jerk_zscore_max / (zscore_threshold * 2), 1.0)
        else:
            confidence = 0.0
        
        return triggered, confidence
    
    def stage_orientation(self, features: DetectionFeatures, 
                         angle_threshold: float) -> Tuple[bool, float]:
        """
        Stage 4: Body orientation abnormality
        Returns (triggered, confidence_score)
        """
        # Check extreme angles
        max_angle = max(features.pitch_max, features.roll_max)
        angle_triggered = max_angle > angle_threshold
        
        # Check rapid rotation
        gyro_threshold = self.baseline.pitch_std * 3  # 3 sigma
        gyro_triggered = features.gyro_magnitude_max > gyro_threshold
        
        triggered = angle_triggered or gyro_triggered
        
        # Confidence: combination of angle and gyro
        angle_conf = min(max_angle / angle_threshold, 1.0) if angle_triggered else 0.0
        gyro_conf = min(features.gyro_magnitude_max / gyro_threshold, 1.0) if gyro_triggered else 0.0
        confidence = max(angle_conf, gyro_conf)
        
        return triggered, confidence
    
    def stage_svm(self, features: DetectionFeatures, 
                 magnitude_threshold: float) -> Tuple[bool, float]:
        """
        Stage 5: Acceleration magnitude anomaly
        Returns (triggered, confidence_score)
        """
        threshold = self.baseline.svm_mean + \
                   (magnitude_threshold * self.baseline.svm_std)
        
        triggered = features.svm_max > threshold
        
        # Confidence: how much above threshold
        if triggered:
            confidence = min((features.svm_max - threshold) / threshold, 1.0)
        else:
            confidence = 0.0
        
        return triggered, confidence
    
    def detect_with_params(self, window: IMUWindow, 
                          feature_extractor: FeatureExtractor,
                          params: dict) -> DetectionResult:
        """
        Detect fall using specified parameters
        Returns DetectionResult with all stage information
        """
        # Extract features
        features = feature_extractor.extract_all_features(window.data)
        
        # Run all 5 stages
        stage1_trigger, stage1_conf = self.stage_freefall(
            features, params['k_freefall']
        )
        stage2_trigger, stage2_conf = self.stage_velocity(
            features, params['k_velocity']
        )
        stage3_trigger, stage3_conf = self.stage_jerk(
            features, params['jerk_zscore_threshold']
        )
        stage4_trigger, stage4_conf = self.stage_orientation(
            features, params['orientation_angle_threshold']
        )
        stage5_trigger, stage5_conf = self.stage_svm(
            features, params['svm_magnitude_threshold']
        )
        
        stage_triggers = [stage1_trigger, stage2_trigger, stage3_trigger,
                         stage4_trigger, stage5_trigger]
        confidence_scores = [stage1_conf, stage2_conf, stage3_conf,
                            stage4_conf, stage5_conf]
        
        # Voting mechanism
        num_triggered = sum(stage_triggers)
        voting_result = num_triggered >= params['voting_threshold']
        
        # Create result
        predicted_label = 'Fall' if voting_result else 'ADL'
        window_id = f"{Path(window.file_path).stem}_{window.window_start:.3f}"
        
        return DetectionResult(
            window_id=window_id,
            true_label=window.file_type,
            predicted_label=predicted_label,
            confidence_scores=confidence_scores,
            stage_triggers=stage_triggers,
            voting_result=voting_result,
            features=features
        )


# ============================================================================
# Threshold Optimizer
# ============================================================================

class ThresholdOptimizer:
    """Grid search optimization for threshold parameters"""
    
    def __init__(self, config: dict, logger: logging.Logger,
                 baseline: BaselineStatistics):
        self.config = config
        self.logger = logger
        self.baseline = baseline
        self.best_params: Optional[dict] = None
        self.optimization_results: List[dict] = []
    
    def generate_parameter_combinations(self) -> List[dict]:
        """Generate all parameter combinations for grid search"""
        opt_config = self.config['optimization']
        
        combinations = []
        for k_ff in opt_config['k_freefall']:
            for k_vel in opt_config['k_velocity']:
                for jerk_z in opt_config['jerk_zscore_threshold']:
                    for orient in opt_config['orientation_angle_threshold']:
                        for svm_mag in opt_config['svm_magnitude_threshold']:
                            for vote in opt_config['voting_threshold']:
                                combinations.append({
                                    'k_freefall': k_ff,
                                    'k_velocity': k_vel,
                                    'jerk_zscore_threshold': jerk_z,
                                    'orientation_angle_threshold': orient,
                                    'svm_magnitude_threshold': svm_mag,
                                    'voting_threshold': vote
                                })
        
        return combinations
    
    def evaluate_params(self, params: dict, windows: List[IMUWindow],
                       detector: FallDetector, 
                       feature_extractor: FeatureExtractor) -> PerformanceMetrics:
        """Evaluate a parameter set on a list of windows"""
        results = []
        
        for window in windows:
            try:
                result = detector.detect_with_params(window, feature_extractor, params)
                results.append(result)
            except Exception as e:
                self.logger.warning(f"Error detecting in window: {e}")
                continue
        
        # Calculate metrics
        tp = sum(1 for r in results if r.is_true_positive)
        fp = sum(1 for r in results if r.is_false_positive)
        tn = sum(1 for r in results if r.is_true_negative)
        fn = sum(1 for r in results if r.is_false_negative)
        
        return PerformanceMetrics(tp, fp, tn, fn)
    
    def compute_optimization_score(self, metrics: PerformanceMetrics) -> float:
        """
        Compute optimization score
        Score = Sensitivity - (penalty × FalsePositiveRate)
        """
        sensitivity_weight = self.config['optimization']['sensitivity_weight']
        fp_penalty = self.config['optimization']['false_positive_penalty']
        
        score = (sensitivity_weight * metrics.sensitivity) - \
                (fp_penalty * metrics.false_positive_rate)
        
        return score
    
    def grid_search(self, train_windows: List[IMUWindow],
                   val_windows: List[IMUWindow],
                   feature_extractor: FeatureExtractor) -> dict:
        """
        Perform grid search to find optimal parameters
        Returns best parameters
        """
        self.logger.info("Starting grid search optimization")
        
        detector = FallDetector(self.config, self.logger, self.baseline)
        param_combinations = self.generate_parameter_combinations()
        
        self.logger.info(f"Testing {len(param_combinations)} parameter combinations")
        
        results = []
        
        iterator = tqdm(param_combinations, desc="Grid Search") if TQDM_AVAILABLE else param_combinations
        
        for params in iterator:
            # Evaluate on training set
            train_metrics = self.evaluate_params(
                params, train_windows, detector, feature_extractor
            )
            
            # Evaluate on validation set
            val_metrics = self.evaluate_params(
                params, val_windows, detector, feature_extractor
            )
            
            # Compute scores
            train_score = self.compute_optimization_score(train_metrics)
            val_score = self.compute_optimization_score(val_metrics)
            
            result = {
                'params': params,
                'train_metrics': train_metrics.to_dict(),
                'val_metrics': val_metrics.to_dict(),
                'train_score': train_score,
                'val_score': val_score
            }
            
            results.append(result)
            
            if self.config['logging']['verbose_grid_search']:
                self.logger.debug(
                    f"Params: {params} | "
                    f"Train: Sens={train_metrics.sensitivity:.3f}, "
                    f"FPR={train_metrics.false_positive_rate:.3f} | "
                    f"Val: Sens={val_metrics.sensitivity:.3f}, "
                    f"FPR={val_metrics.false_positive_rate:.3f}"
                )
        
        # Sort by validation score
        results.sort(key=lambda x: x['val_score'], reverse=True)
        self.optimization_results = results
        
        # Get best parameters
        self.best_params = results[0]['params']
        
        self.logger.info(f"Best parameters found: {self.best_params}")
        self.logger.info(
            f"Best validation metrics: "
            f"Sensitivity={results[0]['val_metrics']['sensitivity']:.3f}, "
            f"FPR={results[0]['val_metrics']['false_positive_rate']:.3f}, "
            f"F1={results[0]['val_metrics']['f1_score']:.3f}"
        )
        
        return self.best_params
    
    def get_top_n_results(self, n: int = 10) -> List[dict]:
        """Get top N parameter sets"""
        return self.optimization_results[:n]


# ============================================================================
# Research Pipeline
# ============================================================================

class ResearchPipeline:
    """Main coordinator for the fall detection research pipeline"""
    
    def __init__(self, config_path: str = 'config.yaml'):
        self.config = load_config(config_path)
        self.logger = setup_logging(self.config)
        
        # Components
        self.data_loader = DataLoader(self.config, self.logger)
        self.impact_detector = ImpactDetector(self.config, self.logger)
        self.feature_extractor = FeatureExtractor(self.config, self.logger)
        self.baseline_calculator = BaselineCalculator(self.config, self.logger)
        
        # Data storage
        self.fall_files: List[Path] = []
        self.adl_files: List[Path] = []
        self.train_windows: List[IMUWindow] = []
        self.val_windows: List[IMUWindow] = []
        self.baseline: Optional[BaselineStatistics] = None
        self.best_params: Optional[dict] = None
        
        # Results
        self.output_dir = Path(self.config['output']['results_dir'])
        self.output_dir.mkdir(exist_ok=True)
    
    def load_all_data(self):
        """Load all Fall and ADL files"""
        self.logger.info("=" * 80)
        self.logger.info("STEP 1: Loading Data")
        self.logger.info("=" * 80)
        
        self.fall_files, self.adl_files = self.data_loader.load_from_directory()
        
        if not self.fall_files:
            self.logger.error("No Fall files found!")
            return False
        
        if not self.adl_files:
            self.logger.error("No ADL files found!")
            return False
        
        return True
    
    def extract_windows(self) -> Tuple[List[IMUWindow], List[IMUWindow]]:
        """Extract all windows and split into train/validation"""
        self.logger.info("=" * 80)
        self.logger.info("STEP 2: Extracting Windows")
        self.logger.info("=" * 80)
        
        np.random.seed(self.config['split']['random_seed'])
        
        # Split files into train/val
        train_ratio = self.config['split']['train_ratio']
        
        # Shuffle and split fall files
        fall_files = list(self.fall_files)
        np.random.shuffle(fall_files)
        n_train_fall = int(len(fall_files) * train_ratio)
        train_fall_files = fall_files[:n_train_fall]
        val_fall_files = fall_files[n_train_fall:]
        
        # Shuffle and split ADL files
        adl_files = list(self.adl_files)
        np.random.shuffle(adl_files)
        n_train_adl = int(len(adl_files) * train_ratio)
        train_adl_files = adl_files[:n_train_adl]
        val_adl_files = adl_files[n_train_adl:]
        
        self.logger.info(
            f"Split: {len(train_fall_files)} train Fall, "
            f"{len(val_fall_files)} val Fall, "
            f"{len(train_adl_files)} train ADL, "
            f"{len(val_adl_files)} val ADL"
        )
        
        # Extract windows
        train_windows = []
        val_windows = []
        
        # Process training Fall files
        self.logger.info("Extracting training Fall windows...")
        for filepath in (tqdm(train_fall_files, desc="Train Fall") if TQDM_AVAILABLE else train_fall_files):
            windows = self._extract_fall_windows(filepath, is_training=True)
            train_windows.extend(windows)
        
        # Process validation Fall files
        self.logger.info("Extracting validation Fall windows...")
        for filepath in (tqdm(val_fall_files, desc="Val Fall") if TQDM_AVAILABLE else val_fall_files):
            windows = self._extract_fall_windows(filepath, is_training=False)
            val_windows.extend(windows)
        
        # Process training ADL files (match number of Fall windows)
        self.logger.info("Extracting training ADL windows...")
        n_fall_train = len([w for w in train_windows if w.file_type == 'Fall'])
        train_adl_windows = self._extract_adl_windows(
            train_adl_files, n_fall_train, is_training=True
        )
        train_windows.extend(train_adl_windows)
        
        # Process validation ADL files (match number of Fall windows)
        self.logger.info("Extracting validation ADL windows...")
        n_fall_val = len([w for w in val_windows if w.file_type == 'Fall'])
        val_adl_windows = self._extract_adl_windows(
            val_adl_files, n_fall_val, is_training=False
        )
        val_windows.extend(val_adl_windows)
        
        self.logger.info(
            f"Extracted {len(train_windows)} training windows "
            f"({n_fall_train} Fall, {len(train_adl_windows)} ADL)"
        )
        self.logger.info(
            f"Extracted {len(val_windows)} validation windows "
            f"({n_fall_val} Fall, {len(val_adl_windows)} ADL)"
        )
        
        self.train_windows = train_windows
        self.val_windows = val_windows
        
        return train_windows, val_windows
    
    def _extract_fall_windows(self, filepath: Path, 
                             is_training: bool) -> List[IMUWindow]:
        """Extract pre-impact windows from a Fall file"""
        windows = []
        
        try:
            data = self.data_loader.parse_txt_file(filepath)
            if data is None:
                return windows
            
            # Detect impact
            impact_time, svm_value = self.impact_detector.detect_impact(data)
            
            # Extract pre-impact window
            window_data = self.impact_detector.extract_window(data, impact_time)
            
            if window_data is not None and self.impact_detector.validate_window(window_data):
                fall_type = self.data_loader.get_fall_type(filepath)
                
                window = IMUWindow(
                    file_path=str(filepath),
                    file_type='Fall',
                    fall_type=fall_type,
                    adl_type=None,
                    impact_time=impact_time,
                    window_start=window_data['Time(s)'].min(),
                    window_end=window_data['Time(s)'].max(),
                    data=window_data,
                    is_training=is_training
                )
                windows.append(window)
                
        except Exception as e:
            self.logger.warning(f"Error processing {filepath.name}: {e}")
        
        return windows
    
    def _extract_adl_windows(self, filepaths: List[Path], 
                            target_count: int,
                            is_training: bool) -> List[IMUWindow]:
        """Extract random windows from ADL files"""
        windows = []
        
        # Determine how many windows per file
        windows_per_file = max(1, target_count // len(filepaths))
        
        for filepath in filepaths:
            try:
                data = self.data_loader.parse_txt_file(filepath)
                if data is None:
                    continue
                
                adl_type = self.data_loader.get_adl_type(filepath)
                
                # Extract multiple random windows from each file
                for _ in range(windows_per_file):
                    window_data = self.impact_detector.extract_random_window(data)
                    
                    if window_data is not None and \
                       self.impact_detector.validate_window(window_data):
                        window = IMUWindow(
                            file_path=str(filepath),
                            file_type='ADL',
                            fall_type=None,
                            adl_type=adl_type,
                            impact_time=0.0,
                            window_start=window_data['Time(s)'].min(),
                            window_end=window_data['Time(s)'].max(),
                            data=window_data,
                            is_training=is_training
                        )
                        windows.append(window)
                    
                    if len(windows) >= target_count:
                        break
                
            except Exception as e:
                self.logger.warning(f"Error processing {filepath.name}: {e}")
            
            if len(windows) >= target_count:
                break
        
        return windows[:target_count]
    
    def learn_baseline(self):
        """Learn ADL baseline from training data"""
        self.logger.info("=" * 80)
        self.logger.info("STEP 3: Learning ADL Baseline")
        self.logger.info("=" * 80)
        
        # Get training ADL windows
        train_adl_windows = [w for w in self.train_windows if w.file_type == 'ADL']
        
        self.baseline = self.baseline_calculator.learn_from_adl_windows(
            train_adl_windows, self.feature_extractor
        )
        
        # Save baseline
        baseline_path = self.output_dir / self.config['output']['baseline_statistics']
        with open(baseline_path, 'w') as f:
            json.dump(self.baseline.to_dict(), f, indent=2)
        
        self.logger.info(f"Baseline saved to {baseline_path}")
    
    def optimize_thresholds(self):
        """Run grid search optimization"""
        self.logger.info("=" * 80)
        self.logger.info("STEP 4: Threshold Optimization (Grid Search)")
        self.logger.info("=" * 80)
        
        optimizer = ThresholdOptimizer(self.config, self.logger, self.baseline)
        
        self.best_params = optimizer.grid_search(
            self.train_windows,
            self.val_windows,
            self.feature_extractor
        )
        
        # Save best parameters
        params_path = self.output_dir / self.config['output']['best_parameters']
        with open(params_path, 'w') as f:
            json.dump(self.best_params, f, indent=2)
        
        self.logger.info(f"Best parameters saved to {params_path}")
        
        # Save optimization results (top N)
        top_n = self.config['optimization']['top_n_results']
        top_results = optimizer.get_top_n_results(top_n)
        
        opt_results_path = self.output_dir / self.config['output']['optimization_results']
        self._save_optimization_results(top_results, opt_results_path)
        
        self.logger.info(f"Top {top_n} results saved to {opt_results_path}")
    
    def _save_optimization_results(self, results: List[dict], filepath: Path):
        """Save optimization results to CSV"""
        rows = []
        for i, result in enumerate(results, 1):
            params = result['params']
            train_m = result['train_metrics']
            val_m = result['val_metrics']
            
            row = {
                'rank': i,
                'train_score': result['train_score'],
                'val_score': result['val_score'],
                **{f'param_{k}': v for k, v in params.items()},
                **{f'train_{k}': v for k, v in train_m.items()},
                **{f'val_{k}': v for k, v in val_m.items()}
            }
            rows.append(row)
        
        df = pd.DataFrame(rows)
        df.to_csv(filepath, index=False)
    
    def validate_and_analyze(self):
        """Validate best parameters and generate detailed analysis"""
        self.logger.info("=" * 80)
        self.logger.info("STEP 5: Validation and Analysis")
        self.logger.info("=" * 80)
        
        detector = FallDetector(self.config, self.logger, self.baseline)
        
        # Run detection on all validation windows
        all_results = []
        
        self.logger.info("Running detection on validation set...")
        for window in (tqdm(self.val_windows, desc="Validation") if TQDM_AVAILABLE else self.val_windows):
            try:
                result = detector.detect_with_params(
                    window, self.feature_extractor, self.best_params
                )
                all_results.append(result)
            except Exception as e:
                self.logger.warning(f"Error in validation: {e}")
        
        # Save detailed results
        detailed_path = self.output_dir / self.config['output']['detailed_results']
        self._save_detailed_results(all_results, detailed_path)
        
        # Per-fall-type analysis
        fall_analysis_path = self.output_dir / self.config['output']['fall_type_analysis']
        self._save_fall_type_analysis(all_results, fall_analysis_path)
        
        # Per-ADL-type analysis
        adl_analysis_path = self.output_dir / self.config['output']['adl_analysis']
        self._save_adl_analysis(all_results, adl_analysis_path)
        
        # Print summary
        self._print_summary(all_results)
    
    def _save_detailed_results(self, results: List[DetectionResult], filepath: Path):
        """Save detailed per-window results"""
        rows = []
        for result in results:
            row = {
                'window_id': result.window_id,
                'true_label': result.true_label,
                'predicted_label': result.predicted_label,
                'is_correct': result.is_correct,
                'stage1_confidence': result.confidence_scores[0],
                'stage2_confidence': result.confidence_scores[1],
                'stage3_confidence': result.confidence_scores[2],
                'stage4_confidence': result.confidence_scores[3],
                'stage5_confidence': result.confidence_scores[4],
                'stage1_triggered': result.stage_triggers[0],
                'stage2_triggered': result.stage_triggers[1],
                'stage3_triggered': result.stage_triggers[2],
                'stage4_triggered': result.stage_triggers[3],
                'stage5_triggered': result.stage_triggers[4],
                'num_stages_triggered': sum(result.stage_triggers),
                **{f'feature_{k}': v for k, v in result.features.to_dict().items()}
            }
            rows.append(row)
        
        df = pd.DataFrame(rows)
        df.to_csv(filepath, index=False)
        self.logger.info(f"Detailed results saved to {filepath}")
    
    def _save_fall_type_analysis(self, results: List[DetectionResult], filepath: Path):
        """Analyze performance per fall type"""
        # Get fall results with window objects
        fall_results = [r for r in results if r.true_label == 'Fall']
        
        # Group by fall type
        fall_types = defaultdict(list)
        for window in self.val_windows:
            if window.file_type == 'Fall':
                window_id = f"{Path(window.file_path).stem}_{window.window_start:.3f}"
                # Find matching result
                matching_result = next((r for r in fall_results if r.window_id == window_id), None)
                if matching_result:
                    fall_types[window.fall_type].append(matching_result)
        
        rows = []
        for fall_type, type_results in fall_types.items():
            tp = sum(1 for r in type_results if r.is_true_positive)
            fn = sum(1 for r in type_results if r.is_false_negative)
            total = len(type_results)
            sensitivity = tp / total if total > 0 else 0.0
            
            rows.append({
                'fall_type': fall_type,
                'total_windows': total,
                'true_positives': tp,
                'false_negatives': fn,
                'sensitivity': sensitivity
            })
        
        df = pd.DataFrame(rows)
        df = df.sort_values('sensitivity', ascending=False)
        df.to_csv(filepath, index=False)
        self.logger.info(f"Fall type analysis saved to {filepath}")
    
    def _save_adl_analysis(self, results: List[DetectionResult], filepath: Path):
        """Analyze false positives per ADL type"""
        # Get ADL results with window objects
        adl_results = [r for r in results if r.true_label == 'ADL']
        
        # Group by ADL type
        adl_types = defaultdict(list)
        for window in self.val_windows:
            if window.file_type == 'ADL':
                window_id = f"{Path(window.file_path).stem}_{window.window_start:.3f}"
                matching_result = next((r for r in adl_results if r.window_id == window_id), None)
                if matching_result:
                    adl_types[window.adl_type].append(matching_result)
        
        rows = []
        for adl_type, type_results in adl_types.items():
            tn = sum(1 for r in type_results if r.is_true_negative)
            fp = sum(1 for r in type_results if r.is_false_positive)
            total = len(type_results)
            fpr = fp / total if total > 0 else 0.0
            
            rows.append({
                'adl_type': adl_type,
                'total_windows': total,
                'true_negatives': tn,
                'false_positives': fp,
                'false_positive_rate': fpr
            })
        
        df = pd.DataFrame(rows)
        df = df.sort_values('false_positive_rate', ascending=False)
        df.to_csv(filepath, index=False)
        self.logger.info(f"ADL analysis saved to {filepath}")
    
    def _print_summary(self, results: List[DetectionResult]):
        """Print final summary"""
        tp = sum(1 for r in results if r.is_true_positive)
        fp = sum(1 for r in results if r.is_false_positive)
        tn = sum(1 for r in results if r.is_true_negative)
        fn = sum(1 for r in results if r.is_false_negative)
        
        metrics = PerformanceMetrics(tp, fp, tn, fn)
        
        self.logger.info("=" * 80)
        self.logger.info("FINAL RESULTS")
        self.logger.info("=" * 80)
        self.logger.info(f"Sensitivity (Recall): {metrics.sensitivity:.2%}")
        self.logger.info(f"Specificity: {metrics.specificity:.2%}")
        self.logger.info(f"Precision: {metrics.precision:.2%}")
        self.logger.info(f"False Positive Rate: {metrics.false_positive_rate:.2%}")
        self.logger.info(f"F1-Score: {metrics.f1_score:.3f}")
        self.logger.info(f"Accuracy: {metrics.accuracy:.2%}")
        self.logger.info("=" * 80)
        
        # Check if targets are met
        target_sens = self.config['targets']['min_sensitivity']
        target_fpr = self.config['targets']['max_false_positive_rate']
        
        if metrics.sensitivity >= target_sens and \
           metrics.false_positive_rate <= target_fpr:
            self.logger.info("✅ TARGETS MET!")
        else:
            self.logger.warning("⚠️  Targets not met")
            if metrics.sensitivity < target_sens:
                self.logger.warning(
                    f"   Sensitivity {metrics.sensitivity:.2%} < "
                    f"target {target_sens:.2%}"
                )
            if metrics.false_positive_rate > target_fpr:
                self.logger.warning(
                    f"   FPR {metrics.false_positive_rate:.2%} > "
                    f"target {target_fpr:.2%}"
                )
    
    def run(self):
        """Run complete pipeline"""
        self.logger.info("=" * 80)
        self.logger.info("EARLY FALL DETECTION RESEARCH PIPELINE")
        self.logger.info("=" * 80)
        
        try:
            # Step 1: Load data
            if not self.load_all_data():
                self.logger.error("Failed to load data. Exiting.")
                return False
            
            # Step 2: Extract windows
            self.extract_windows()
            
            # Step 3: Learn baseline
            self.learn_baseline()
            
            # Step 4: Optimize thresholds
            self.optimize_thresholds()
            
            # Step 5: Validate and analyze
            self.validate_and_analyze()
            
            self.logger.info("=" * 80)
            self.logger.info("PIPELINE COMPLETED SUCCESSFULLY")
            self.logger.info("=" * 80)
            
            return True
            
        except Exception as e:
            self.logger.error(f"Pipeline failed: {e}", exc_info=True)
            return False


# ============================================================================
# Main Entry Point
# ============================================================================

def main():
    """Main entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description='Early Fall Detection Research Pipeline'
    )
    parser.add_argument(
        '--config',
        type=str,
        default='config.yaml',
        help='Path to configuration file'
    )
    
    args = parser.parse_args()
    
    # Run pipeline
    pipeline = ResearchPipeline(config_path=args.config)
    success = pipeline.run()
    
    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()
