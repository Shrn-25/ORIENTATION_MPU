# Fall Detection Pipeline - Quick Reference Card

## 🚀 Quick Start (5 Minutes)

```bash
# 1. Install dependencies
pip install numpy pandas pyyaml tqdm

# 2. Run demo with synthetic data
python3 fall_detection_demo.py
# → Press 'y' when prompted

# 3. View results
python3 analyze_results.py --results-dir demo_results
```

---

## 📁 File Quick Reference

| File | Purpose | When to Use |
|------|---------|-------------|
| `fall_detection_pipeline.py` | Main pipeline | Run research analysis |
| `fall_detection_demo.py` | Generate test data | Try before real data |
| `analyze_results.py` | Analyze outputs | After pipeline completes |
| `realtime_fall_detector.py` | Real-time detection | Deploy trained model |
| `visualize_results.py` | Generate plots | Create charts/graphs |
| `test_pipeline.py` | Verify installation | After setup |
| `config.yaml` | Configure pipeline | Customize parameters |

---

## ⚡ Common Commands

```bash
# Run with default config
python3 fall_detection_pipeline.py

# Run with custom config
python3 fall_detection_pipeline.py --config my_config.yaml

# Analyze results
python3 analyze_results.py --results-dir results

# Export all analysis files
python3 analyze_results.py --results-dir results --export-all

# Run tests
python3 test_pipeline.py

# Generate demo data
python3 fall_detection_demo.py

# Real-time detection demo
python3 realtime_fall_detector.py --demo

# Generate visualizations
python3 visualize_results.py --results-dir results

# Generate specific plot
python3 visualize_results.py --plot confusion
```

---

## 📊 Output Files Cheat Sheet

| File | Contains |
|------|----------|
| `best_parameters.json` | Optimal thresholds found |
| `baseline_statistics.json` | ADL baseline stats |
| `optimization_results.csv` | Top 10 parameter sets |
| `detailed_results.csv` | Per-window outcomes |
| `fall_type_analysis.csv` | Sensitivity by fall type |
| `adl_analysis.csv` | False positives by ADL type |
| `debug.log` | Full execution log |

---

## 🎛️ Key Configuration Parameters

```yaml
# Dataset path
data:
  root_path: "/path/to/your/dataset/"

# Window size (default: 300ms)
window:
  size_seconds: 0.3

# Train/validation split
split:
  train_ratio: 0.7

# Grid search ranges (reduce for faster testing)
optimization:
  k_freefall: [2.0, 2.5, 3.0]
  voting_threshold: [3]

# Performance targets
targets:
  min_sensitivity: 0.80
  max_false_positive_rate: 0.05

# Logging level
logging:
  level: "INFO"  # DEBUG for more detail
```

---

## 🧠 5-Stage Algorithm Summary

| Stage | What It Detects | Key Feature |
|-------|-----------------|-------------|
| 1. Free-fall | Low vertical acceleration | ~0.7-0.9g |
| 2. Velocity | Rapid downward motion | Cumulative accel |
| 3. Jerk | Sudden acceleration change | Z-score > 3σ |
| 4. Orientation | Extreme body angles | Pitch/roll > 45° |
| 5. SVM | High total acceleration | Above baseline + 2.5σ |

**Decision**: Fall detected if ≥ 3 stages trigger

---

## 🎯 Performance Targets

| Metric | Target | Typical |
|--------|--------|---------|
| Sensitivity | ≥80% | 75-92% |
| False Positive Rate | ≤5% | 3-8% |
| F1-Score | ≥0.80 | 0.80-0.90 |
| Accuracy | ≥85% | 85-93% |

---

## 📋 Dataset Requirements

**Directory Structure:**
```
Data/
├── Fall/
│   ├── Forward/*.txt
│   ├── Backward/*.txt
│   └── LateralLeft/*.txt
└── ADL/
    ├── Walking/*.txt
    ├── Sitting/*.txt
    └── Standing/*.txt
```

**File Format:**
- Semicolon-delimited (`;`)
- Header row with column names
- Required columns:
  - Time(s), acc_x(g), acc_y(g), acc_z(g)
  - gyr_x(°/s), gyr_y(°/s), gyr_z(°/s)
  - SVM(g), pitch(°), roll(°)

---

## 🔧 Troubleshooting Quick Fixes

| Problem | Quick Fix |
|---------|-----------|
| No files found | Check `root_path` in config.yaml |
| Window validation fails | Reduce `min_samples` to 5 |
| Grid search too slow | Reduce parameter ranges |
| Out of memory | Process fewer files, disable window saving |
| Poor performance | Expand grid search ranges |
| Import errors | `pip install -r requirements_fall_detection.txt` |

---

## 📖 Documentation Quick Links

| Document | For |
|----------|-----|
| `TUTORIAL.md` | Step-by-step guide |
| `FALL_DETECTION_README.md` | Complete technical docs |
| `IMPLEMENTATION_SUMMARY.md` | Architecture overview |
| `config.yaml` | All parameters explained |

---

## 💡 Pro Tips

1. **Start with demo**: Always test with synthetic data first
2. **Reduce grid search**: Use fewer parameters for initial testing
3. **Check baseline**: Verify `baseline_statistics.json` values are reasonable
4. **Analyze failures**: Use `analyze_results.py` to find difficult cases
5. **Tune iteratively**: Adjust one parameter at a time based on results

---

## 🚨 Emergency Checklist

If pipeline fails:

1. ☑️ Run `python3 test_pipeline.py`
2. ☑️ Check `debug.log` for errors
3. ☑️ Verify dataset path in config
4. ☑️ Ensure files match expected format
5. ☑️ Try demo mode first
6. ☑️ Enable DEBUG logging
7. ☑️ Check available memory/disk space

---

## 📞 Getting Help

1. **Check logs**: `cat results/debug.log`
2. **Enable verbose**: Set `logging.level: "DEBUG"` in config
3. **Review tutorial**: See `TUTORIAL.md` troubleshooting section
4. **Test installation**: Run `python3 test_pipeline.py`

---

## 🎓 Workflow Summary

```
1. Prepare Dataset → Organize Fall/ and ADL/ folders
              ↓
2. Configure → Edit config.yaml (data path, parameters)
              ↓
3. Run Pipeline → python3 fall_detection_pipeline.py
              ↓
4. Check Results → Review console output, check if targets met
              ↓
5. Analyze → python3 analyze_results.py --results-dir results
              ↓
6. Iterate → Adjust parameters based on analysis, re-run
```

---

## 📈 Typical Execution Times

| Dataset Size | Files | Grid Search | Total Time |
|--------------|-------|-------------|------------|
| Small | 50 | 1,000 combos | 2-5 min |
| Medium | 200 | 3,000 combos | 10-20 min |
| Large | 500+ | 5,000 combos | 30-60 min |

**Tip**: Reduce parameter ranges for faster initial testing

---

## 🎯 One-Liner Usage

```bash
# Complete workflow in one command (after setup)
python3 fall_detection_pipeline.py && \
python3 analyze_results.py --results-dir results --export-all
```

---

## ✅ Success Indicators

Pipeline successful when you see:

```
✅ TARGETS MET!
Sensitivity (Recall): 85.11%
False Positive Rate: 4.26%
F1-Score: 0.880
```

---

**Keep this card handy for quick reference! 📌**
