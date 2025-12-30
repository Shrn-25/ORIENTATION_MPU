#!/usr/bin/env python3
"""
Demo script for Fall Detection Pipeline with synthetic data
Useful for testing the pipeline without real dataset
"""

import os
import numpy as np
import pandas as pd
from pathlib import Path
import shutil

def generate_synthetic_imu_data(duration_seconds: float, 
                               sampling_rate: int = 100,
                               fall: bool = False,
                               fall_time: float = None) -> pd.DataFrame:
    """
    Generate synthetic IMU data
    
    Args:
        duration_seconds: Length of data in seconds
        sampling_rate: Samples per second
        fall: If True, simulate a fall event
        fall_time: Time of fall (if None, random)
    """
    n_samples = int(duration_seconds * sampling_rate)
    time = np.linspace(0, duration_seconds, n_samples)
    
    # Base ADL data (normal activity)
    # Simulate walking with periodic motion
    freq = 1.0  # 1 Hz walking
    
    acc_x = 0.1 * np.sin(2 * np.pi * freq * time) + np.random.normal(0, 0.05, n_samples)
    acc_y = 0.08 * np.cos(2 * np.pi * freq * time) + np.random.normal(0, 0.04, n_samples)
    acc_z = 1.0 + 0.15 * np.sin(2 * np.pi * freq * time) + np.random.normal(0, 0.06, n_samples)
    
    gyr_x = 5.0 * np.sin(2 * np.pi * freq * time) + np.random.normal(0, 2, n_samples)
    gyr_y = 4.0 * np.cos(2 * np.pi * freq * time) + np.random.normal(0, 1.5, n_samples)
    gyr_z = 3.0 * np.sin(2 * np.pi * freq * 0.5 * time) + np.random.normal(0, 1, n_samples)
    
    pitch = 5.0 * np.sin(2 * np.pi * freq * time) + np.random.normal(0, 2, n_samples)
    roll = 3.0 * np.cos(2 * np.pi * freq * time) + np.random.normal(0, 1.5, n_samples)
    yaw = 0.5 * time + np.random.normal(0, 1, n_samples)
    
    if fall:
        # Add fall signature
        if fall_time is None:
            fall_time = duration_seconds * 0.7  # Fall at 70% of duration
        
        fall_idx = int(fall_time * sampling_rate)
        
        # Pre-fall window (300ms before impact)
        pre_fall_start = fall_idx - int(0.3 * sampling_rate)
        pre_fall_end = fall_idx
        
        if pre_fall_start >= 0:
            # Stage 1: Free-fall (low vertical acceleration)
            acc_z[pre_fall_start:pre_fall_end] = np.linspace(
                acc_z[pre_fall_start], 0.2, pre_fall_end - pre_fall_start
            ) + np.random.normal(0, 0.05, pre_fall_end - pre_fall_start)
            
            # Stage 2: Velocity increase
            acc_y[pre_fall_start:pre_fall_end] += np.linspace(
                0, -0.5, pre_fall_end - pre_fall_start
            )
            
            # Stage 3: High jerk (rapid acceleration changes)
            jerk_samples = pre_fall_end - pre_fall_start
            acc_x[pre_fall_start:pre_fall_end] += np.random.normal(0, 0.2, jerk_samples)
            
            # Stage 4: Orientation change (tilting)
            pitch[pre_fall_start:pre_fall_end] = np.linspace(
                pitch[pre_fall_start], 60, pre_fall_end - pre_fall_start
            )
            roll[pre_fall_start:pre_fall_end] = np.linspace(
                roll[pre_fall_start], -45, pre_fall_end - pre_fall_start
            )
            
            # High gyro values (rapid rotation)
            gyr_x[pre_fall_start:pre_fall_end] += np.linspace(0, 100, jerk_samples)
            gyr_y[pre_fall_start:pre_fall_end] += np.linspace(0, 80, jerk_samples)
        
        # Impact (high acceleration)
        impact_window = int(0.1 * sampling_rate)  # 100ms impact
        if fall_idx + impact_window < n_samples:
            acc_x[fall_idx:fall_idx+impact_window] += np.random.normal(2, 0.5, impact_window)
            acc_y[fall_idx:fall_idx+impact_window] += np.random.normal(1.5, 0.4, impact_window)
            acc_z[fall_idx:fall_idx+impact_window] += np.random.normal(3, 0.6, impact_window)
    
    # Compute SVM
    svm = np.sqrt(acc_x**2 + acc_y**2 + acc_z**2)
    
    # Magnetometer (mostly constant with noise)
    mag_x = 0.32 + np.random.normal(0, 0.02, n_samples)
    mag_y = -0.15 + np.random.normal(0, 0.02, n_samples)
    mag_z = 0.42 + np.random.normal(0, 0.02, n_samples)
    
    # Create DataFrame
    df = pd.DataFrame({
        'Time(s)': time,
        'acc_x(g)': acc_x,
        'acc_y(g)': acc_y,
        'acc_z(g)': acc_z,
        'gyr_x(°/s)': gyr_x,
        'gyr_y(°/s)': gyr_y,
        'gyr_z(°/s)': gyr_z,
        'mag_x(G)': mag_x,
        'mag_y(G)': mag_y,
        'mag_z(G)': mag_z,
        'SVM(g)': svm,
        'yaw(°)': yaw,
        'pitch(°)': pitch,
        'roll(°)': roll
    })
    
    return df


def create_synthetic_dataset(output_dir: str = 'synthetic_fall_dataset'):
    """Create synthetic dataset for testing"""
    output_path = Path(output_dir)
    
    # Clean up existing directory
    if output_path.exists():
        shutil.rmtree(output_path)
    
    # Create directory structure
    fall_dir = output_path / 'Fall'
    adl_dir = output_path / 'ADL'
    
    fall_types = ['Forward', 'Backward', 'LateralLeft', 'LateralRight']
    adl_types = ['Walking', 'Sitting', 'Standing', 'Bending']
    
    for fall_type in fall_types:
        (fall_dir / fall_type).mkdir(parents=True, exist_ok=True)
    
    for adl_type in adl_types:
        (adl_dir / adl_type).mkdir(parents=True, exist_ok=True)
    
    print("Generating synthetic Fall data...")
    # Generate fall files (10 per type)
    for fall_type in fall_types:
        for i in range(10):
            data = generate_synthetic_imu_data(
                duration_seconds=5.0,
                fall=True,
                fall_time=3.5 + np.random.uniform(-0.5, 0.5)
            )
            
            filepath = fall_dir / fall_type / f'trial_{i+1:03d}.txt'
            data.to_csv(filepath, sep=';', index=False)
    
    print("Generating synthetic ADL data...")
    # Generate ADL files (10 per type)
    for adl_type in adl_types:
        for i in range(10):
            data = generate_synthetic_imu_data(
                duration_seconds=5.0,
                fall=False
            )
            
            filepath = adl_dir / adl_type / f'trial_{i+1:03d}.txt'
            data.to_csv(filepath, sep=';', index=False)
    
    print(f"✅ Synthetic dataset created at: {output_path.absolute()}")
    print(f"   - {len(fall_types) * 10} Fall files")
    print(f"   - {len(adl_types) * 10} ADL files")
    
    return output_path


def create_demo_config(dataset_path: str) -> str:
    """Create demo configuration file"""
    config_content = f"""# Demo Configuration for Fall Detection Pipeline

# Data paths
data:
  root_path: "{dataset_path}/"
  fall_folder: "Fall"
  adl_folder: "ADL"

# Window extraction parameters
window:
  size_seconds: 0.3
  min_samples: 10

# Dataset split
split:
  train_ratio: 0.7
  validation_ratio: 0.3
  random_seed: 42
  stratify: true

# Grid search parameter ranges (reduced for demo)
optimization:
  k_freefall: [2.0, 2.5, 3.0]
  k_velocity: [2.0, 2.5, 3.0]
  jerk_zscore_threshold: [2.5, 3.0, 3.5]
  orientation_angle_threshold: [45, 50, 55]
  svm_magnitude_threshold: [2.0, 2.5, 3.0]
  voting_threshold: [2, 3, 4]
  
  sensitivity_weight: 1.0
  false_positive_penalty: 0.5
  
  top_n_results: 10

# Performance targets
targets:
  min_sensitivity: 0.80
  max_false_positive_rate: 0.05

# Feature extraction
features:
  gravity: 9.81
  freefall_gravity_range: [0.7, 0.9]
  rolling_window_size: 10

# Output paths
output:
  results_dir: "demo_results"
  best_parameters: "best_parameters.json"
  baseline_statistics: "baseline_statistics.json"
  optimization_results: "optimization_results.csv"
  detailed_results: "detailed_results.csv"
  fall_type_analysis: "fall_type_analysis.csv"
  adl_analysis: "adl_analysis.csv"
  debug_log: "debug.log"
  extracted_windows: "extracted_windows"

# Logging
logging:
  level: "INFO"
  console_colors: true
  save_extracted_windows: false
  verbose_grid_search: false
  print_window_analysis: false

# Processing
processing:
  batch_size: 100
  parallel_workers: 4
  show_progress_bars: true
"""
    
    config_path = 'config_demo.yaml'
    with open(config_path, 'w') as f:
        f.write(config_content)
    
    print(f"✅ Demo config created: {config_path}")
    return config_path


def main():
    """Run demo"""
    print("=" * 80)
    print("FALL DETECTION PIPELINE - DEMO MODE")
    print("=" * 80)
    print()
    
    # Create synthetic dataset
    dataset_path = create_synthetic_dataset()
    
    # Create demo config
    config_path = create_demo_config(str(dataset_path.absolute()))
    
    print()
    print("=" * 80)
    print("READY TO RUN DEMO")
    print("=" * 80)
    print()
    print("To run the pipeline with synthetic data:")
    print(f"  python fall_detection_pipeline.py --config {config_path}")
    print()
    print("Note: This demo uses synthetic data for testing.")
    print("      Real dataset will have different characteristics.")
    print()
    
    # Ask if user wants to run now
    try:
        response = input("Run pipeline now? (y/n): ").lower().strip()
        if response == 'y':
            print()
            print("Starting pipeline...")
            print()
            
            # Import and run
            from fall_detection_pipeline import ResearchPipeline
            pipeline = ResearchPipeline(config_path=config_path)
            success = pipeline.run()
            
            if success:
                print()
                print("=" * 80)
                print("✅ DEMO COMPLETED SUCCESSFULLY")
                print("=" * 80)
                print()
                print("Check the 'demo_results/' directory for outputs:")
                print("  - best_parameters.json")
                print("  - optimization_results.csv")
                print("  - detailed_results.csv")
                print("  - fall_type_analysis.csv")
                print("  - adl_analysis.csv")
                print()
            else:
                print()
                print("❌ Demo failed. Check demo_results/debug.log for details.")
        else:
            print("Demo setup complete. Run manually when ready.")
    except KeyboardInterrupt:
        print("\n\nDemo cancelled.")


if __name__ == '__main__':
    main()
