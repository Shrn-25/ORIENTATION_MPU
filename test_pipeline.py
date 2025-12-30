#!/usr/bin/env python3
"""
Quick test script to verify the fall detection pipeline works
"""

import sys
import os
from pathlib import Path

def test_imports():
    """Test that all modules can be imported"""
    print("Testing imports...")
    try:
        import numpy as np
        import pandas as pd
        import yaml
        from fall_detection_pipeline import (
            DataLoader, ImpactDetector, FeatureExtractor,
            BaselineCalculator, FallDetector, ThresholdOptimizer,
            ResearchPipeline, IMUWindow, DetectionFeatures,
            BaselineStatistics, DetectionResult, PerformanceMetrics
        )
        print("✅ All imports successful")
        return True
    except Exception as e:
        print(f"❌ Import failed: {e}")
        return False

def test_config_loading():
    """Test configuration loading"""
    print("\nTesting configuration loading...")
    try:
        from fall_detection_pipeline import load_config
        config = load_config('config.yaml')
        assert 'data' in config
        assert 'window' in config
        assert 'optimization' in config
        print("✅ Configuration loaded successfully")
        return True
    except Exception as e:
        print(f"❌ Config loading failed: {e}")
        return False

def test_synthetic_data_generation():
    """Test synthetic data generation"""
    print("\nTesting synthetic data generation...")
    try:
        from fall_detection_demo import generate_synthetic_imu_data
        
        # Generate ADL data
        adl_data = generate_synthetic_imu_data(duration_seconds=2.0, fall=False)
        assert len(adl_data) > 0
        assert 'SVM(g)' in adl_data.columns
        
        # Generate Fall data
        fall_data = generate_synthetic_imu_data(duration_seconds=2.0, fall=True)
        assert len(fall_data) > 0
        assert fall_data['SVM(g)'].max() > 1.5  # Should have impact
        
        print("✅ Synthetic data generation works")
        return True
    except Exception as e:
        print(f"❌ Synthetic data generation failed: {e}")
        return False

def test_feature_extraction():
    """Test feature extraction"""
    print("\nTesting feature extraction...")
    try:
        from fall_detection_pipeline import FeatureExtractor, load_config
        from fall_detection_demo import generate_synthetic_imu_data
        
        config = load_config('config.yaml')
        extractor = FeatureExtractor(config, None)
        
        # Generate test data
        data = generate_synthetic_imu_data(duration_seconds=1.0, fall=True)
        
        # Extract features
        features = extractor.extract_all_features(data)
        
        assert features.vertical_accel_mean is not None
        assert features.svm_mean > 0
        assert features.jerk_mean >= 0
        
        print("✅ Feature extraction works")
        return True
    except Exception as e:
        print(f"❌ Feature extraction failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_analyzer():
    """Test results analyzer"""
    print("\nTesting results analyzer...")
    try:
        from analyze_results import ResultsAnalyzer
        
        # This will fail gracefully if no results exist
        analyzer = ResultsAnalyzer('results')
        print("✅ Results analyzer loads")
        return True
    except Exception as e:
        print(f"❌ Results analyzer failed: {e}")
        return False

def main():
    """Run all tests"""
    print("=" * 80)
    print("FALL DETECTION PIPELINE - UNIT TESTS")
    print("=" * 80)
    print()
    
    tests = [
        test_imports,
        test_config_loading,
        test_synthetic_data_generation,
        test_feature_extraction,
        test_analyzer
    ]
    
    results = []
    for test in tests:
        try:
            results.append(test())
        except Exception as e:
            print(f"❌ Test crashed: {e}")
            results.append(False)
    
    print()
    print("=" * 80)
    print(f"TESTS COMPLETED: {sum(results)}/{len(results)} passed")
    print("=" * 80)
    
    if all(results):
        print("\n✅ All tests passed! Pipeline is ready to use.")
        return 0
    else:
        print("\n⚠️  Some tests failed. Check output above.")
        return 1

if __name__ == '__main__':
    sys.exit(main())
