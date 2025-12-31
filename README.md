
# Real-Time IMU 3D Visualization-PYTHON Version

⚡ A real-time 3D IMU (Inertial Measurement Unit) visualization system built in Python with instant response to sensor movement. Translated from Processing with significant improvements for real-time performance.

![IMU Demo](demo.gif) <!-- Add a GIF of your working system -->

## 🎯 Project Overview

This project visualizes IMU sensor data (roll, pitch, yaw) as a real-time 3D rotating cube. Originally built in Processing, this Python version includes advanced buffer management for zero-lag response and professional UI design.

### ✨ Key Features

- ⚡ **Real-time response** - Zero lag through smart serial buffer management
- 🎯 **Accurate orientation mapping** - Corrected coordinate system transformations
- 📊 **Professional UI** - Clean matplotlib display with no text overlaps
- 🔄 **Dual modes** - Serial IMU data + Demo mode for testing
- 🎮 **Interactive controls** - Keyboard shortcuts for easy operation
- 📡 **Robust communication** - Handles Arduino serial data at 115200 baud

## 🛠 Hardware Requirements

- Arduino Uno/Nano/ESP32
- MPU6050 IMU sensor (or compatible 6-DOF/9-DOF sensor)
- USB cable for serial communication

## 💻 Software Requirements
- Python 3.6+
- matplotlib (3D plotting)
- arduino ide
- numpy (mathematical operations)
- pyserial (Arduino communication)

## Guide to use:
- upload the MPU_basic code to Arduino Uno (or any boards by doing appropiate modifications))
- run the realtime_imu.py
- Wait 7 seconds for CALIBRATION
- Have fun


# Real-Time IMU 3D Visualization-Arduino Processing version

🎮 The original Processing implementation of real-time IMU visualization that inspired the Python version. Features direct Arduino-to-Processing communication with 3D cube rotation based on MPU6050 sensor data.

![Processing IMU Demo](processing_demo.gif)

## 🎯 Project Overview

This is the original Processing sketch that visualizes IMU sensor orientation data as a real-time rotating 3D cube. The cube responds instantly to physical movement of the MPU6050 sensor, providing intuitive visualization of roll, pitch, and yaw rotations.

### ✨ Key Features

- 🎮 **Processing-native 3D rendering** - Smooth, responsive visualization
- ⚡ **Real-time Arduino communication** - Direct serial data streaming
- 🎯 **Accurate orientation mapping** - Roll, pitch, yaw visualization
- 🎨 **Colorful 3D cube** - Different colored faces for easy orientation reference
- 🎮 **Interactive controls** - Keyboard shortcuts for mode switching
- 📊 **Live data display** - Real-time angle values and connection status

## 🛠 Hardware Requirements

- **Arduino Uno/Nano/ESP32**
- **MPU6050 IMU Sensor** (6-DOF accelerometer + gyroscope)
- **Jumper wires** for I2C connection
- **USB cable** for Arduino-PC communication

### 🔌 Wiring Diagram

MPU6050 Arduino
VCC → 3.3V
GND → GND
SCL → A5 (SCL)
SDA → A4 (SDA)

text

## 💻 Software Requirements

- **Processing IDE** (3.5.4 or newer) - Download from [processing.org](https://processing.org/download/)
- **Arduino IDE** - For uploading sensor code
- **MPU6050 Arduino Library** - Install via Arduino Library Manager

  
## Guide to use:
- upload the MPU_basic code to Arduino Uno (or any boards by doing appropiate modifications))
- download the 3d model in obj format
- store it in the same folder as of the .pde file
- change the name of the 3D object,and PORT in the .pde file
- connect Arduino
- Run the .pde file
- Wait 7 seconds for CALIBRATION
- Have fun

---

# 🚨 Early Fall Detection Research Pipeline

**NEW**: Complete automated research system for early fall detection using waist-mounted IMU sensor data with multi-stage detection algorithm and automated threshold optimization.

## 📚 Overview

This repository now includes a comprehensive fall detection research pipeline that implements a sophisticated 5-stage algorithm designed to detect falls during the **pre-impact phase** (300ms before impact). Perfect for academic research, algorithm development, and fall detection system prototyping.

### 🎯 Key Features

- 🔄 **Automated Dataset Loading** - Traverse and parse Fall/ADL directory structures
- 🎯 **Impact Detection** - Automatically find impact points using SVM analysis
- ⏱️ **Pre-Impact Window Extraction** - Extract 300ms windows before fall impact
- 🧠 **5-Stage Detection Algorithm** - Multi-stage fall detection with adaptive thresholds
- 🔍 **Grid Search Optimization** - Automated threshold tuning for optimal performance
- 📊 **Comprehensive Analytics** - Detailed per-fall-type and per-ADL-type analysis
- 📈 **Performance Metrics** - Sensitivity, specificity, precision, FPR, F1-score
- 🎨 **Color-coded Logging** - Easy-to-read console output with progress tracking

## 🧪 5-Stage Detection Algorithm

1. **Free-Fall Detection** - Vertical acceleration approaching gravity (0.7-0.9g)
2. **Velocity Spike Detection** - Rapid downward velocity increases
3. **Jerk Analysis** - High rate of acceleration change (uncontrolled motion)
4. **Body Orientation Abnormality** - Extreme pitch/roll angles and rapid rotation
5. **Acceleration Magnitude Anomaly** - Sustained high SVM during fall

Each stage uses **adaptive thresholds** learned from ADL baseline data, and a **voting mechanism** determines the final fall detection decision.

## 🚀 Quick Start

### Installation

```bash
# Install dependencies
pip install -r requirements_fall_detection.txt
```

### Try the Demo

```bash
# Generate synthetic data and run demo
python fall_detection_demo.py
```

### Run with Real Dataset

```bash
# Configure data path in config.yaml
# Then run the pipeline
python fall_detection_pipeline.py
```

### Analyze Results

```bash
# Generate comprehensive analysis
python analyze_results.py --results-dir results --export-all
```

## 📊 Expected Performance

- ✅ **Sensitivity**: >80% (falls correctly detected)
- ✅ **False Positive Rate**: <5% (ADL incorrectly flagged)
- ✅ **F1-Score**: ~0.88
- ✅ **Accuracy**: ~90%

## 📁 Output Files

All results saved to `results/` directory:

- `best_parameters.json` - Optimal threshold configuration
- `baseline_statistics.json` - Learned ADL baseline
- `optimization_results.csv` - Top 10 parameter sets with metrics
- `detailed_results.csv` - Per-window detection outcomes
- `fall_type_analysis.csv` - Performance by fall type
- `adl_analysis.csv` - False positives by ADL type
- `debug.log` - Complete execution trace

## 📖 Documentation

For complete documentation, see:
- **[FALL_DETECTION_README.md](FALL_DETECTION_README.md)** - Comprehensive pipeline documentation
- **[config.yaml](config.yaml)** - Configuration options and parameters
- **[Requirements](requirements_fall_detection.txt)** - Python dependencies

## 🎓 Research Use Cases

- Fall detection algorithm development and validation
- Threshold optimization for different sensor placements
- Feature extraction and analysis
- Comparative studies of detection methods
- Dataset benchmarking
- Pre-impact vs post-impact detection research

## 📦 Repository Structure

```
.
├── realtime_imu.py                    # Real-time IMU visualization (Python)
├── fixed_processing_3d_model.pde      # Real-time IMU visualization (Processing)
├── arduino_mpu6050_basic.ino          # Arduino sensor code
├── drone_costum.obj                   # 3D model for visualization
│
├── fall_detection_pipeline.py         # Main fall detection pipeline
├── config.yaml                        # Pipeline configuration
├── fall_detection_demo.py             # Demo with synthetic data
├── analyze_results.py                 # Results analysis tool
├── realtime_fall_detector.py          # Real-time detection module
├── visualize_results.py               # Generate plots and charts
├── test_pipeline.py                   # Unit tests
├── requirements_fall_detection.txt    # Python dependencies
│
├── FALL_DETECTION_README.md           # Detailed documentation
├── TUTORIAL.md                        # Step-by-step guide
├── QUICK_REFERENCE.md                 # Quick reference card
└── IMPLEMENTATION_SUMMARY.md          # Implementation details
```

## 🤝 Contributing

Contributions welcome! Areas for enhancement:
- Additional detection stages
- Machine learning integration
- Real-time fall detection mode
- Visualization tools for results
- Additional feature extraction methods

## 📄 License

This project is provided for academic and research purposes.
