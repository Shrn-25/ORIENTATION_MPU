#!/usr/bin/env python3
"""
Real-time Fall Detection Module
Uses trained parameters from offline optimization for online detection
"""

import json
import numpy as np
import pandas as pd
from collections import deque
from pathlib import Path
import argparse
import time
from typing import Dict, Optional

from fall_detection_pipeline import (
    FeatureExtractor, FallDetector, BaselineStatistics, 
    load_config, IMUWindow
)


class RealtimeFallDetector:
    """
    Real-time fall detection using sliding window and trained parameters
    
    Usage:
        detector = RealtimeFallDetector()
        
        # For each incoming IMU sample:
        result = detector.process_sample(sample_dict)
        
        if result['fall_detected']:
            print("FALL DETECTED!")
    """
    
    def __init__(self, 
                 config_path: str = 'config.yaml',
                 params_path: str = 'results/best_parameters.json',
                 baseline_path: str = 'results/baseline_statistics.json',
                 sampling_rate: int = 100):
        """
        Initialize real-time detector
        
        Args:
            config_path: Path to configuration file
            params_path: Path to optimized parameters JSON
            baseline_path: Path to ADL baseline statistics JSON
            sampling_rate: Expected sampling rate in Hz (default: 100)
        """
        # Load configuration
        self.config = load_config(config_path)
        
        # Load trained parameters
        params_file = Path(params_path)
        if not params_file.exists():
            raise FileNotFoundError(
                f"Parameters file not found: {params_path}\n"
                f"Run the pipeline first: python3 fall_detection_pipeline.py"
            )
        
        with open(params_file, 'r') as f:
            self.params = json.load(f)
        
        # Load baseline statistics
        baseline_file = Path(baseline_path)
        if not baseline_file.exists():
            raise FileNotFoundError(
                f"Baseline file not found: {baseline_path}\n"
                f"Run the pipeline first: python3 fall_detection_pipeline.py"
            )
        
        with open(baseline_file, 'r') as f:
            baseline_dict = json.load(f)
            self.baseline = BaselineStatistics.from_dict(baseline_dict)
        
        # Initialize components (no logger for real-time)
        self.feature_extractor = FeatureExtractor(self.config, None)
        self.detector = FallDetector(self.config, None, self.baseline)
        
        # Sliding window buffer
        self.sampling_rate = sampling_rate
        window_duration = self.config['window']['size_seconds']
        window_size = int(window_duration * sampling_rate)
        self.buffer = deque(maxlen=window_size)
        
        # Statistics
        self.total_samples = 0
        self.fall_count = 0
        self.last_detection_time = None
        self.cooldown_seconds = 2.0  # Prevent multiple detections
        
        print(f"✅ Real-time detector initialized")
        print(f"   Window size: {window_duration}s ({window_size} samples)")
        print(f"   Sampling rate: {sampling_rate} Hz")
        print(f"   Voting threshold: {self.params['voting_threshold']}/5 stages")
    
    def process_sample(self, sample: Dict) -> Dict:
        """
        Process a single IMU sample
        
        Args:
            sample: Dictionary with keys:
                - Time(s): timestamp
                - acc_x(g), acc_y(g), acc_z(g): acceleration
                - gyr_x(°/s), gyr_y(°/s), gyr_z(°/s): gyroscope
                - pitch(°), roll(°): orientation
                - SVM(g): signal vector magnitude
        
        Returns:
            Dictionary with detection results:
                - fall_detected: bool
                - num_stages_triggered: int (0-5)
                - confidence_scores: list of 5 floats
                - stage_triggers: list of 5 bools
                - overall_confidence: float (0-1)
        """
        self.total_samples += 1
        
        # Add to buffer
        self.buffer.append(sample)
        
        # Check cooldown period
        if self.last_detection_time is not None:
            time_since_detection = sample['Time(s)'] - self.last_detection_time
            if time_since_detection < self.cooldown_seconds:
                return {
                    'fall_detected': False,
                    'reason': 'cooldown',
                    'cooldown_remaining': self.cooldown_seconds - time_since_detection
                }
        
        # Check if buffer is full
        if len(self.buffer) < self.buffer.maxlen:
            return {
                'fall_detected': False,
                'reason': 'buffering',
                'buffer_fill': len(self.buffer) / self.buffer.maxlen
            }
        
        try:
            # Convert buffer to DataFrame
            window_df = pd.DataFrame(list(self.buffer))
            
            # Extract features
            features = self.feature_extractor.extract_all_features(window_df)
            
            # Run all 5 detection stages
            stage1_trigger, stage1_conf = self.detector.stage_freefall(
                features, self.params['k_freefall']
            )
            stage2_trigger, stage2_conf = self.detector.stage_velocity(
                features, self.params['k_velocity']
            )
            stage3_trigger, stage3_conf = self.detector.stage_jerk(
                features, self.params['jerk_zscore_threshold']
            )
            stage4_trigger, stage4_conf = self.detector.stage_orientation(
                features, self.params['orientation_angle_threshold']
            )
            stage5_trigger, stage5_conf = self.detector.stage_svm(
                features, self.params['svm_magnitude_threshold']
            )
            
            stage_triggers = [stage1_trigger, stage2_trigger, stage3_trigger,
                             stage4_trigger, stage5_trigger]
            confidence_scores = [stage1_conf, stage2_conf, stage3_conf,
                                stage4_conf, stage5_conf]
            
            # Voting mechanism
            num_triggered = sum(stage_triggers)
            fall_detected = num_triggered >= self.params['voting_threshold']
            
            # Calculate overall confidence (average of triggered stages)
            triggered_confidences = [c for c, t in zip(confidence_scores, stage_triggers) if t]
            overall_confidence = np.mean(triggered_confidences) if triggered_confidences else 0.0
            
            # Update statistics if fall detected
            if fall_detected:
                self.fall_count += 1
                self.last_detection_time = sample['Time(s)']
            
            return {
                'fall_detected': fall_detected,
                'num_stages_triggered': num_triggered,
                'confidence_scores': confidence_scores,
                'stage_triggers': stage_triggers,
                'overall_confidence': overall_confidence,
                'timestamp': sample['Time(s)']
            }
            
        except Exception as e:
            return {
                'fall_detected': False,
                'reason': 'error',
                'error': str(e)
            }
    
    def reset(self):
        """Reset detector state (clear buffer and statistics)"""
        self.buffer.clear()
        self.total_samples = 0
        self.fall_count = 0
        self.last_detection_time = None
        print("✅ Detector reset")
    
    def get_statistics(self) -> Dict:
        """Get detector statistics"""
        return {
            'total_samples': self.total_samples,
            'total_falls_detected': self.fall_count,
            'buffer_size': len(self.buffer),
            'buffer_capacity': self.buffer.maxlen
        }


def demo_with_synthetic_data():
    """Demo using synthetic data"""
    print("=" * 80)
    print("REAL-TIME FALL DETECTOR - DEMO MODE")
    print("=" * 80)
    print()
    
    try:
        # Initialize detector
        detector = RealtimeFallDetector()
        
        print()
        print("Generating synthetic fall event...")
        
        # Generate synthetic fall data
        from fall_detection_demo import generate_synthetic_imu_data
        data = generate_synthetic_imu_data(duration_seconds=5.0, fall=True, fall_time=3.5)
        
        print(f"Processing {len(data)} samples in real-time mode...")
        print()
        
        # Process samples one by one
        fall_detected_at = None
        
        for idx, row in data.iterrows():
            sample = row.to_dict()
            result = detector.process_sample(sample)
            
            # Print status every second
            if idx % 100 == 0:
                if result.get('buffer_fill'):
                    print(f"  [{sample['Time(s)']:.2f}s] Buffering... {result['buffer_fill']:.0%}")
                else:
                    print(f"  [{sample['Time(s)']:.2f}s] Monitoring... (stages: {result.get('num_stages_triggered', 0)}/5)")
            
            # Check for fall detection
            if result.get('fall_detected') and fall_detected_at is None:
                fall_detected_at = sample['Time(s)']
                print()
                print("🚨" + "=" * 78)
                print(f"⚠️  FALL DETECTED at time {fall_detected_at:.3f}s")
                print("=" * 80)
                print(f"   Stages triggered: {result['num_stages_triggered']}/5")
                print(f"   Overall confidence: {result['overall_confidence']:.2%}")
                print()
                print("   Stage breakdown:")
                stage_names = ['Free-fall', 'Velocity', 'Jerk', 'Orientation', 'SVM']
                for i, (name, triggered, conf) in enumerate(zip(stage_names, 
                                                                 result['stage_triggers'],
                                                                 result['confidence_scores']), 1):
                    status = "✓" if triggered else "✗"
                    print(f"      Stage {i} ({name:12s}): {status}  (confidence: {conf:.2%})")
                print("=" * 80)
                print()
                
                # Continue for a bit to show cooldown
                continue
            
            # Simulate real-time delay
            time.sleep(0.001)  # 1ms delay (simulating 1000 Hz processing)
        
        print()
        print("Demo completed!")
        
        # Print statistics
        stats = detector.get_statistics()
        print()
        print("Statistics:")
        print(f"  Total samples processed: {stats['total_samples']}")
        print(f"  Falls detected: {stats['total_falls_detected']}")
        
        if fall_detected_at:
            print(f"  Detection latency: ~{detector.config['window']['size_seconds']}s (window size)")
        else:
            print("  ⚠️  No fall detected (this shouldn't happen with synthetic data)")
        
    except FileNotFoundError as e:
        print(f"❌ Error: {e}")
        print()
        print("Please run the pipeline first to generate parameters:")
        print("  python3 fall_detection_demo.py")
        print("  (then answer 'y' when prompted)")
        return False
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    return True


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description='Real-time Fall Detection'
    )
    parser.add_argument(
        '--demo',
        action='store_true',
        help='Run demo with synthetic data'
    )
    parser.add_argument(
        '--config',
        type=str,
        default='config.yaml',
        help='Path to configuration file'
    )
    parser.add_argument(
        '--params',
        type=str,
        default='results/best_parameters.json',
        help='Path to optimized parameters'
    )
    parser.add_argument(
        '--baseline',
        type=str,
        default='results/baseline_statistics.json',
        help='Path to baseline statistics'
    )
    
    args = parser.parse_args()
    
    if args.demo:
        success = demo_with_synthetic_data()
        return 0 if success else 1
    else:
        print("Real-time Fall Detector")
        print()
        print("To run the demo:")
        print("  python3 realtime_fall_detector.py --demo")
        print()
        print("To use in your code:")
        print("  from realtime_fall_detector import RealtimeFallDetector")
        print("  detector = RealtimeFallDetector()")
        print("  result = detector.process_sample(sample_dict)")
        print()
        return 0


if __name__ == '__main__':
    import sys
    sys.exit(main())
