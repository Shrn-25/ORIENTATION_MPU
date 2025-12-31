# Fall Detection Pipeline Tutorial

Step-by-step guide to using the Early Fall Detection Research Pipeline.

## Table of Contents
1. [Installation](#installation)
2. [Quick Start with Demo](#quick-start-with-demo)
3. [Using Your Own Dataset](#using-your-own-dataset)
4. [Understanding the Output](#understanding-the-output)
5. [Customizing Parameters](#customizing-parameters)
6. [Advanced Analysis](#advanced-analysis)
7. [Troubleshooting](#troubleshooting)

---

## Installation

### Step 1: Install Python Dependencies

```bash
# Install required packages
pip install -r requirements_fall_detection.txt

# Or install manually:
pip install numpy pandas pyyaml tqdm
```

### Step 2: Verify Installation

```bash
# Run the test suite
python3 test_pipeline.py
```

You should see:
```
✅ All tests passed! Pipeline is ready to use.
```

---

## Quick Start with Demo

The easiest way to understand the pipeline is to run it with synthetic data.

### Step 1: Generate Synthetic Dataset

```bash
python3 fall_detection_demo.py
```

This will:
- Create a `synthetic_fall_dataset/` directory
- Generate 40 Fall files (10 per fall type: Forward, Backward, LateralLeft, LateralRight)
- Generate 40 ADL files (10 per activity: Walking, Sitting, Standing, Bending)
- Create a demo configuration file `config_demo.yaml`

### Step 2: Run the Pipeline

When prompted, type `y` to run the pipeline immediately, or run manually:

```bash
python3 fall_detection_pipeline.py --config config_demo.yaml
```

### Step 3: View Results

```bash
# View comprehensive analysis
python3 analyze_results.py --results-dir demo_results

# Export additional files
python3 analyze_results.py --results-dir demo_results --export-all
```

### What to Expect

The demo should complete in 2-5 minutes and produce:

- **Sensitivity**: 70-90% (falls correctly detected)
- **False Positive Rate**: 5-15% (ADL incorrectly flagged)
- **F1-Score**: 0.75-0.85

Note: Synthetic data has simpler patterns than real data, so performance may vary.

---

## Using Your Own Dataset

### Step 1: Prepare Your Dataset

Organize your data in this structure:

```
/path/to/your/dataset/
├── Fall/
│   ├── Forward/
│   │   ├── trial001.txt
│   │   ├── trial002.txt
│   │   └── ...
│   ├── Backward/
│   ├── LateralLeft/
│   ├── LateralRight/
│   └── ...
└── ADL/
    ├── Walking/
    ├── Sitting/
    ├── Standing/
    └── ...
```

### Step 2: Verify File Format

Each TXT file must be semicolon-delimited with these columns:

```
Time(s);acc_x(g);acc_y(g);acc_z(g);gyr_x(°/s);gyr_y(°/s);gyr_z(°/s);mag_x(G);mag_y(G);mag_z(G);SVM(g);yaw(°);pitch(°);roll(°)
```

Example row:
```
0.000;0.12;-0.05;0.98;2.3;-1.1;0.5;0.32;-0.15;0.42;1.02;0;5;-2
```

### Step 3: Configure the Pipeline

Edit `config.yaml`:

```yaml
data:
  root_path: "/path/to/your/dataset/"  # ← Change this
  fall_folder: "Fall"
  adl_folder: "ADL"
```

### Step 4: Run the Pipeline

```bash
python3 fall_detection_pipeline.py
```

The pipeline will:
1. Load all Fall and ADL files
2. Extract pre-impact windows
3. Split data 70% train / 30% validation
4. Learn ADL baseline from training data
5. Grid search for optimal parameters
6. Validate on held-out data
7. Generate comprehensive reports

---

## Understanding the Output

### Console Output

```
================================================================================
EARLY FALL DETECTION RESEARCH PIPELINE
================================================================================
2024-01-15 10:30:00 - FallDetection - INFO - Loading data from: /path/to/data/
2024-01-15 10:30:02 - FallDetection - INFO - Found 156 Fall files
2024-01-15 10:30:02 - FallDetection - INFO - Found 89 ADL files

================================================================================
STEP 4: Threshold Optimization (Grid Search)
================================================================================
Grid Search: 100%|████████████████| 3750/3750 [05:42<00:00, 10.95it/s]
Best parameters found: {...}

================================================================================
FINAL RESULTS
================================================================================
Sensitivity (Recall): 85.11%
Specificity: 95.74%
Precision: 90.91%
False Positive Rate: 4.26%
F1-Score: 0.880
Accuracy: 90.43%
✅ TARGETS MET!
```

### Output Files

**`results/best_parameters.json`**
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

These are the optimal parameters found by grid search.

**`results/baseline_statistics.json`**
```json
{
  "vertical_accel_mean": 0.85,
  "vertical_accel_std": 0.12,
  "vertical_velocity_mean": 0.15,
  ...
}
```

Statistics learned from ADL data used for adaptive thresholds.

**`results/optimization_results.csv`**

Top 10 parameter combinations with their metrics:

| rank | val_score | param_k_freefall | param_voting_threshold | val_sensitivity | val_false_positive_rate |
|------|-----------|------------------|------------------------|-----------------|-------------------------|
| 1    | 0.829     | 2.5              | 3                      | 0.851           | 0.043                   |
| 2    | 0.825     | 2.0              | 3                      | 0.840           | 0.030                   |
| ...  | ...       | ...              | ...                    | ...             | ...                     |

**`results/detailed_results.csv`**

Per-window detection outcomes:

| window_id | true_label | predicted_label | stage1_triggered | stage2_triggered | ... | feature_svm_max |
|-----------|------------|-----------------|------------------|------------------|-----|-----------------|
| trial001_3.200 | Fall | Fall | True | True | ... | 3.45 |
| trial002_1.500 | ADL | ADL | False | False | ... | 1.12 |

Use this for detailed analysis and debugging.

**`results/fall_type_analysis.csv`**

Performance breakdown by fall type:

| fall_type     | total_windows | true_positives | false_negatives | sensitivity |
|---------------|---------------|----------------|-----------------|-------------|
| Forward       | 15            | 14             | 1               | 0.933       |
| Backward      | 12            | 10             | 2               | 0.833       |
| LateralLeft   | 11            | 9              | 2               | 0.818       |
| LateralRight  | 9             | 8              | 1               | 0.889       |

Identifies which fall types are hardest to detect.

**`results/adl_analysis.csv`**

False positive analysis by ADL type:

| adl_type  | total_windows | true_negatives | false_positives | false_positive_rate |
|-----------|---------------|----------------|-----------------|---------------------|
| Walking   | 15            | 14             | 1               | 0.067               |
| Sitting   | 12            | 12             | 0               | 0.000               |
| Standing  | 10            | 9              | 1               | 0.100               |
| Bending   | 10            | 8              | 2               | 0.200               |

Identifies which ADL activities are confused with falls.

---

## Customizing Parameters

### Adjusting Grid Search Ranges

Edit `config.yaml` to change parameter search space:

```yaml
optimization:
  # Broader search (more thorough, slower)
  k_freefall: [1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0]
  
  # Narrower search (faster)
  k_freefall: [2.0, 2.5, 3.0]
```

### Changing Window Size

```yaml
window:
  size_seconds: 0.3  # Default: 300ms
  # Try: 0.2 (200ms), 0.4 (400ms), 0.5 (500ms)
```

### Adjusting Train/Validation Split

```yaml
split:
  train_ratio: 0.7   # 70% training
  # Try: 0.8 (80% training, 20% validation)
  # Or: 0.6 (60% training, 40% validation)
```

### Changing Performance Targets

```yaml
targets:
  min_sensitivity: 0.80      # Require at least 80% sensitivity
  max_false_positive_rate: 0.05  # Allow max 5% FPR
```

### Optimization Scoring

```yaml
optimization:
  sensitivity_weight: 1.0        # How much to prioritize sensitivity
  false_positive_penalty: 0.5    # How much to penalize FPR
  
  # Formula: Score = (sensitivity_weight × Sensitivity) - (penalty × FPR)
```

---

## Advanced Analysis

### Analyze Specific Windows

```python
import pandas as pd

# Load detailed results
results = pd.read_csv('results/detailed_results.csv')

# Find false negatives (missed falls)
fn = results[(results['true_label'] == 'Fall') & 
             (results['predicted_label'] == 'ADL')]

print(f"Missed {len(fn)} falls")
print(fn[['window_id', 'num_stages_triggered', 'feature_svm_max']])
```

### Stage Contribution Analysis

```python
# Which stages are most important?
stages = ['stage1_triggered', 'stage2_triggered', 'stage3_triggered',
          'stage4_triggered', 'stage5_triggered']

fall_results = results[results['true_label'] == 'Fall']

for i, stage in enumerate(stages, 1):
    trigger_rate = fall_results[stage].mean() * 100
    print(f"Stage {i} triggers on {trigger_rate:.1f}% of falls")
```

### Feature Distribution Analysis

```python
import matplotlib.pyplot as plt

fall_features = results[results['true_label'] == 'Fall']['feature_svm_max']
adl_features = results[results['true_label'] == 'ADL']['feature_svm_max']

plt.hist(fall_features, alpha=0.5, label='Fall', bins=20)
plt.hist(adl_features, alpha=0.5, label='ADL', bins=20)
plt.xlabel('SVM Max (g)')
plt.ylabel('Frequency')
plt.legend()
plt.title('SVM Distribution: Fall vs ADL')
plt.savefig('svm_distribution.png')
```

### Export for External Analysis

```bash
# All results are in CSV format - easy to load in:
# - Excel
# - MATLAB
# - R
# - SPSS
# - Any data analysis tool

# Or use pandas in Python:
import pandas as pd
results = pd.read_csv('results/detailed_results.csv')
```

---

## Troubleshooting

### Problem: No files found

**Error**: `No Fall files found!` or `No ADL files found!`

**Solution**:
1. Check `root_path` in `config.yaml`
2. Ensure Fall/ and ADL/ subdirectories exist
3. Verify files have `.txt` extension
4. Use absolute path (e.g., `/home/user/data/` not `~/data/`)

### Problem: All windows fail validation

**Error**: Many "Window too short" warnings

**Solution**:
1. Check file format matches expected columns
2. Reduce `min_samples` in config:
   ```yaml
   window:
     min_samples: 5  # Default is 10
   ```
3. Verify sampling rate is adequate (typically ≥100 Hz)

### Problem: Poor performance

**Issue**: Sensitivity < 70% or FPR > 10%

**Solutions**:

1. **Expand grid search**:
   ```yaml
   optimization:
     k_freefall: [1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 5.0]
   ```

2. **Check baseline statistics**:
   ```bash
   cat results/baseline_statistics.json
   ```
   Ensure values are reasonable (not NaN or extreme).

3. **Analyze difficult cases**:
   ```bash
   python3 analyze_results.py --results-dir results
   ```
   Look at "Most Difficult Cases" section.

4. **Review per-fall-type results**:
   Check `fall_type_analysis.csv` to see which fall types are problematic.

5. **Adjust window size**:
   Try 200ms or 400ms instead of 300ms.

### Problem: Grid search too slow

**Issue**: Takes hours to complete

**Solutions**:

1. **Reduce parameter ranges**:
   ```yaml
   optimization:
     k_freefall: [2.0, 2.5, 3.0]  # Instead of [1.5, 2.0, 2.5, 3.0, 3.5]
   ```

2. **Use fewer voting thresholds**:
   ```yaml
   optimization:
     voting_threshold: [3]  # Only test one value
   ```

3. **Reduce training data** (temporarily):
   ```yaml
   split:
     train_ratio: 0.5  # Use less training data
   ```

### Problem: Out of memory

**Error**: `MemoryError` or system slowdown

**Solutions**:

1. Process fewer files at once (edit data loader)
2. Reduce grid search combinations
3. Disable window saving:
   ```yaml
   logging:
     save_extracted_windows: false
   ```

### Problem: Incorrect file parsing

**Error**: "Missing columns" or "No valid data"

**Solutions**:

1. **Check delimiter**: Must be semicolon (`;`)
2. **Check column names**: Must match exactly (case-sensitive)
3. **Check for headers**: First line should be column names
4. **Test single file**:
   ```python
   import pandas as pd
   df = pd.read_csv('path/to/file.txt', sep=';')
   print(df.columns)
   print(df.head())
   ```

---

## Next Steps

Once you've successfully run the pipeline:

1. **Tune parameters** based on your specific needs
2. **Analyze difficult cases** to understand limitations
3. **Try different window sizes** for your application
4. **Extend the algorithm** with additional stages
5. **Integrate machine learning** for feature selection
6. **Deploy to real-time system** for live detection

For more details, see:
- [FALL_DETECTION_README.md](FALL_DETECTION_README.md) - Complete documentation
- [config.yaml](config.yaml) - All configuration options
- Code comments in `fall_detection_pipeline.py`

---

**Happy Fall Detecting! 🚨**
