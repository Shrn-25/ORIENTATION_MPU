# Early Fall Detection Research Pipeline

🚨 Complete automated research system for early fall detection using waist-mounted IMU sensor data with multi-stage detection algorithm and automated threshold optimization.

## 🎯 Overview

This pipeline implements a sophisticated 5-stage fall detection algorithm designed to detect falls during the **pre-impact phase** (300ms before impact). The system automatically:

- Loads and parses IMU sensor data from large datasets
- Detects impact points and extracts pre-impact windows
- Extracts features using 5 complementary detection stages
- Learns baseline statistics from Activities of Daily Living (ADL) data
- Performs grid search optimization to find optimal thresholds
- Generates comprehensive performance reports and analytics

## 📊 Dataset Format

### Directory Structure
```
E:/early_fall/dataset_drive/Data/
├── Fall/
│   ├── LateralLeft/
│   │   ├── trial001.txt
│   │   ├── trial002.txt
│   │   └── ...
│   ├── Forward/
│   ├── Backward/
│   └── ...
└── ADL/
    ├── Walking/
    ├── Sitting/
    ├── Standing/
    └── ...
```

### File Format
Semicolon-delimited TXT files with the following columns:

```
Time(s);acc_x(g);acc_y(g);acc_z(g);gyr_x(°/s);gyr_y(°/s);gyr_z(°/s);mag_x(G);mag_y(G);mag_z(G);SVM(g);yaw(°);pitch(°);roll(°)
0.000;0.12;-0.05;0.98;2.3;-1.1;0.5;0.32;-0.15;0.42;1.02;0;5;-2
0.010;0.13;-0.04;0.99;2.5;-1.2;0.6;0.33;-0.16;0.41;1.03;1;5;-2
...
```

**Columns:**
- `Time(s)`: Timestamp in seconds
- `acc_x(g)`, `acc_y(g)`, `acc_z(g)`: Acceleration in g-forces
- `gyr_x(°/s)`, `gyr_y(°/s)`, `gyr_z(°/s)`: Angular velocity in degrees/second
- `mag_x(G)`, `mag_y(G)`, `mag_z(G)`: Magnetometer readings in Gauss
- `SVM(g)`: Signal Vector Magnitude (√(acc_x² + acc_y² + acc_z²))
- `yaw(°)`, `pitch(°)`, `roll(°)`: Orientation angles in degrees

## 🧠 5-Stage Detection Algorithm

### Stage 1: Free-Fall Detection
- **Principle**: During a fall, vertical acceleration approaches gravitational acceleration (0.7-0.9g)
- **Features**:
  - Vertical acceleration in body frame
  - Free-fall duration percentage
  - Adaptive threshold: `baseline_mean + (k_freefall × baseline_std)`

### Stage 2: Velocity Spike Detection
- **Principle**: Falls involve rapid downward velocity increases
- **Features**:
  - Cumulative vertical acceleration (velocity)
  - Maximum velocity magnitude
  - Velocity spike rate
  - Adaptive threshold: `baseline_velocity + (k_velocity × velocity_std)`

### Stage 3: Jerk Analysis
- **Principle**: Uncontrolled falls produce high jerk (rate of change of acceleration)
- **Features**:
  - Jerk statistics (mean, std, max)
  - Z-score normalized jerk peaks
  - Threshold: `jerk_zscore_threshold` standard deviations

### Stage 4: Body Orientation Abnormality
- **Principle**: Falls involve extreme body angles and rapid rotation
- **Features**:
  - Maximum pitch and roll angles
  - Angle change deltas
  - Gyroscope magnitude (rotation rate)
  - Threshold: angles > `orientation_angle_threshold` degrees

### Stage 5: Acceleration Magnitude Anomaly
- **Principle**: Impact creates sustained high acceleration
- **Features**:
  - SVM statistics (mean, max, std)
  - Comparison to ADL baseline
  - Threshold: `mean_SVM + (svm_magnitude_threshold × baseline_std)`

### Voting Mechanism
- Each stage produces a binary trigger (yes/no) and confidence score (0-1)
- Final decision: Fall detected if ≥ `voting_threshold` stages trigger
- Typically `voting_threshold = 3` (3 out of 5 stages must agree)

## 🔧 Installation

### Requirements
```bash
pip install numpy pandas pyyaml tqdm
```

### Optional (for visualization - not included in this pipeline)
```bash
pip install matplotlib seaborn scikit-learn
```

## ⚙️ Configuration

Edit `config.yaml` to customize the pipeline:

### Key Configuration Options

```yaml
# Data paths
data:
  root_path: "E:/early_fall/dataset_drive/Data/"

# Window extraction
window:
  size_seconds: 0.3  # 300ms pre-impact window

# Dataset split
split:
  train_ratio: 0.7
  validation_ratio: 0.3
  random_seed: 42

# Grid search ranges
optimization:
  k_freefall: [1.5, 2.0, 2.5, 3.0, 3.5]
  k_velocity: [1.5, 2.0, 2.5, 3.0, 3.5]
  jerk_zscore_threshold: [2.0, 2.5, 3.0, 3.5, 4.0]
  orientation_angle_threshold: [40, 45, 50, 55, 60]
  svm_magnitude_threshold: [1.5, 2.0, 2.5, 3.0]
  voting_threshold: [2, 3, 4, 5]

# Performance targets
targets:
  min_sensitivity: 0.80  # 80%
  max_false_positive_rate: 0.05  # 5%

# Logging
logging:
  level: "INFO"
  console_colors: true
  save_extracted_windows: false  # Set true for debugging
```

## 🚀 Usage

### Basic Usage
```bash
python fall_detection_pipeline.py
```

### With Custom Config
```bash
python fall_detection_pipeline.py --config my_config.yaml
```

### Pipeline Steps

The pipeline runs automatically through 5 steps:

**Step 1: Loading Data**
- Scans directory structure
- Loads all Fall and ADL files
- Validates file formats

**Step 2: Extracting Windows**
- Detects impact points in Fall files
- Extracts 300ms pre-impact windows
- Extracts random windows from ADL files
- Splits data into 70% training, 30% validation

**Step 3: Learning ADL Baseline**
- Computes baseline statistics from training ADL windows
- Calculates mean and standard deviation for all features
- Saves baseline to `baseline_statistics.json`

**Step 4: Threshold Optimization**
- Grid search over all parameter combinations
- Evaluates on training set
- Validates on validation set
- Ranks by optimization score: `Sensitivity - 0.5 × FPR`
- Saves top 10 parameter sets

**Step 5: Validation and Analysis**
- Runs detection on validation set with best parameters
- Generates detailed per-window results
- Analyzes performance by fall type
- Analyzes false positives by ADL type
- Reports final metrics

## 📈 Output Files

All results are saved to `results/` directory:

### Main Outputs

**`best_parameters.json`**
```json
{
  "k_freefall": 2.5,
  "k_velocity": 2.0,
  "jerk_zscore_threshold": 3.0,
  "orientation_angle_threshold": 45,
  "svm_magnitude_threshold": 2.5,
  "voting_threshold": 3
}
```

**`baseline_statistics.json`**
```json
{
  "vertical_accel_mean": 0.85,
  "vertical_accel_std": 0.12,
  "vertical_velocity_mean": 0.15,
  "vertical_velocity_std": 0.08,
  "jerk_mean": 1.2,
  "jerk_std": 0.5,
  ...
}
```

**`optimization_results.csv`**
- Top 10 parameter combinations
- Training and validation metrics for each
- Sensitivity, specificity, precision, FPR, F1-score, accuracy

**`detailed_results.csv`**
- One row per validation window
- True label, predicted label, correctness
- Confidence scores for all 5 stages
- All extracted features

**`fall_type_analysis.csv`**
- Performance breakdown by fall type
- Sensitivity per fall type (Forward, Backward, LateralLeft, etc.)

**`adl_analysis.csv`**
- False positive analysis by ADL type
- Which activities are most often misclassified

**`debug.log`**
- Complete execution trace
- Detailed logging of all operations

## 📊 Performance Metrics

### Key Metrics Computed

- **Sensitivity (Recall)**: % of fall windows correctly detected
  - Formula: `TP / (TP + FN)`
  - Target: ≥ 80%

- **Specificity**: % of ADL windows correctly rejected
  - Formula: `TN / (TN + FP)`

- **Precision**: % of detections that are true falls
  - Formula: `TP / (TP + FP)`

- **False Positive Rate**: % of ADL windows incorrectly flagged
  - Formula: `FP / (FP + TN)`
  - Target: ≤ 5%

- **F1-Score**: Harmonic mean of precision and recall
  - Formula: `2 × (Precision × Recall) / (Precision + Recall)`

- **Accuracy**: Overall correctness
  - Formula: `(TP + TN) / Total`

## 🔍 Debugging & Analysis

### Enable Debug Mode

In `config.yaml`:
```yaml
logging:
  level: "DEBUG"
  save_extracted_windows: true
  verbose_grid_search: true
  print_window_analysis: true
```

### Debug Features

1. **Save Extracted Windows**: Export all windows as CSV for manual inspection
2. **Verbose Grid Search**: Print metrics for every parameter combination
3. **Window Analysis**: Print feature values vs thresholds for each window
4. **Progress Bars**: Visual progress tracking (requires `tqdm`)

### Common Issues

**Issue: No files found**
- Check `root_path` in config matches your dataset location
- Ensure Fall/ and ADL/ folders exist
- Verify files are in `.txt` format with semicolon delimiters

**Issue: All windows failing validation**
- Check file format matches expected columns
- Verify data doesn't contain NaN or invalid values
- Reduce `min_samples` in config if sampling rate is low

**Issue: Poor performance**
- Increase grid search ranges for more exploration
- Check baseline statistics are reasonable
- Analyze per-fall-type results to identify problematic fall types
- Review false positive ADL types to understand confusion

## 🎓 Research Use Cases

### Typical Workflow

1. **Initial Exploration**
   ```bash
   # Run with default parameters
   python fall_detection_pipeline.py
   ```

2. **Review Results**
   - Check `optimization_results.csv` for best parameters
   - Analyze `fall_type_analysis.csv` for weak fall types
   - Review `adl_analysis.csv` for common false positives

3. **Refinement**
   - Adjust grid search ranges in `config.yaml`
   - Modify feature extraction if needed
   - Re-run optimization

4. **Publication**
   - Use `detailed_results.csv` for statistical analysis
   - Generate ROC curves from confidence scores
   - Report metrics from final validation

### Extending the Pipeline

**Add New Detection Stage:**
1. Add feature extraction in `FeatureExtractor.extract_all_features()`
2. Add detection logic in `FallDetector` (e.g., `stage_6()`)
3. Update voting mechanism to include new stage

**Add New Features:**
1. Extend `DetectionFeatures` dataclass
2. Compute in `FeatureExtractor`
3. Use in existing or new detection stages

**Custom Scoring:**
1. Modify `ThresholdOptimizer.compute_optimization_score()`
2. Adjust weights in config

## 📝 Example Output

```
================================================================================
EARLY FALL DETECTION RESEARCH PIPELINE
================================================================================
2024-01-15 10:30:00 - FallDetection - INFO - Loading data from: E:/early_fall/dataset_drive/Data/
2024-01-15 10:30:02 - FallDetection - INFO - Found 156 Fall files
2024-01-15 10:30:02 - FallDetection - INFO - Found 89 ADL files
================================================================================
STEP 2: Extracting Windows
================================================================================
2024-01-15 10:30:05 - FallDetection - INFO - Split: 109 train Fall, 47 val Fall, 62 train ADL, 27 val ADL
2024-01-15 10:30:15 - FallDetection - INFO - Extracted 171 training windows (109 Fall, 62 ADL)
2024-01-15 10:30:20 - FallDetection - INFO - Extracted 94 validation windows (47 Fall, 47 ADL)
================================================================================
STEP 3: Learning ADL Baseline
================================================================================
2024-01-15 10:30:21 - FallDetection - INFO - Learning baseline from 62 ADL windows
2024-01-15 10:30:22 - FallDetection - INFO - Baseline statistics computed successfully
================================================================================
STEP 4: Threshold Optimization (Grid Search)
================================================================================
2024-01-15 10:30:23 - FallDetection - INFO - Testing 3750 parameter combinations
Grid Search: 100%|████████████████████████| 3750/3750 [05:42<00:00, 10.95it/s]
2024-01-15 10:36:05 - FallDetection - INFO - Best parameters found: {...}
2024-01-15 10:36:05 - FallDetection - INFO - Best validation metrics: Sensitivity=0.851, FPR=0.043, F1=0.870
================================================================================
STEP 5: Validation and Analysis
================================================================================
Validation: 100%|████████████████████████████| 94/94 [00:02<00:00, 38.21it/s]
================================================================================
FINAL RESULTS
================================================================================
2024-01-15 10:36:10 - FallDetection - INFO - Sensitivity (Recall): 85.11%
2024-01-15 10:36:10 - FallDetection - INFO - Specificity: 95.74%
2024-01-15 10:36:10 - FallDetection - INFO - Precision: 90.91%
2024-01-15 10:36:10 - FallDetection - INFO - False Positive Rate: 4.26%
2024-01-15 10:36:10 - FallDetection - INFO - F1-Score: 0.880
2024-01-15 10:36:10 - FallDetection - INFO - Accuracy: 90.43%
================================================================================
2024-01-15 10:36:10 - FallDetection - INFO - ✅ TARGETS MET!
================================================================================
```

## 🤝 Contributing

This is a research pipeline designed for academic use. Feel free to:

- Extend detection stages
- Add new feature extraction methods
- Implement additional optimization algorithms
- Create visualization tools

## 📄 License

Academic research use. Please cite if used in publications.

## 🔗 Related Projects

- **Real-Time IMU Visualization**: See main README.md for live sensor visualization
- **Arduino MPU6050 Code**: Hardware data acquisition code

## 📧 Support

For questions about the fall detection pipeline:
1. Check `debug.log` for detailed error messages
2. Enable debug mode in config
3. Review sample data format
4. Verify all dependencies are installed

---

**Note**: This pipeline is designed for research purposes. For clinical or commercial fall detection systems, additional validation, regulatory approval, and safety testing are required.
