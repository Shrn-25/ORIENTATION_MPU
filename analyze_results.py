#!/usr/bin/env python3
"""
Results Analyzer for Fall Detection Pipeline
Generates additional insights and visualizations from pipeline outputs
"""

import json
import pandas as pd
import numpy as np
from pathlib import Path
import argparse


class ResultsAnalyzer:
    """Analyze fall detection pipeline results"""
    
    def __init__(self, results_dir: str = 'results'):
        self.results_dir = Path(results_dir)
        
        # Load results
        self.best_params = self._load_json('best_parameters.json')
        self.baseline = self._load_json('baseline_statistics.json')
        self.optimization_results = self._load_csv('optimization_results.csv')
        self.detailed_results = self._load_csv('detailed_results.csv')
        self.fall_type_analysis = self._load_csv('fall_type_analysis.csv')
        self.adl_analysis = self._load_csv('adl_analysis.csv')
    
    def _load_json(self, filename: str):
        """Load JSON file"""
        filepath = self.results_dir / filename
        if filepath.exists():
            with open(filepath, 'r') as f:
                return json.load(f)
        return None
    
    def _load_csv(self, filename: str):
        """Load CSV file"""
        filepath = self.results_dir / filename
        if filepath.exists():
            return pd.read_csv(filepath)
        return None
    
    def print_summary(self):
        """Print comprehensive summary"""
        print("=" * 80)
        print("FALL DETECTION PIPELINE - RESULTS ANALYSIS")
        print("=" * 80)
        print()
        
        # Best parameters
        if self.best_params:
            print("📊 BEST PARAMETERS")
            print("-" * 80)
            for key, value in self.best_params.items():
                print(f"  {key:.<35} {value}")
            print()
        
        # Overall metrics
        if self.detailed_results is not None:
            print("📈 OVERALL PERFORMANCE")
            print("-" * 80)
            
            tp = len(self.detailed_results[
                (self.detailed_results['true_label'] == 'Fall') & 
                (self.detailed_results['predicted_label'] == 'Fall')
            ])
            fp = len(self.detailed_results[
                (self.detailed_results['true_label'] == 'ADL') & 
                (self.detailed_results['predicted_label'] == 'Fall')
            ])
            tn = len(self.detailed_results[
                (self.detailed_results['true_label'] == 'ADL') & 
                (self.detailed_results['predicted_label'] == 'ADL')
            ])
            fn = len(self.detailed_results[
                (self.detailed_results['true_label'] == 'Fall') & 
                (self.detailed_results['predicted_label'] == 'ADL')
            ])
            
            total = len(self.detailed_results)
            sensitivity = tp / (tp + fn) if (tp + fn) > 0 else 0
            specificity = tn / (tn + fp) if (tn + fp) > 0 else 0
            precision = tp / (tp + fp) if (tp + fp) > 0 else 0
            fpr = fp / (fp + tn) if (fp + tn) > 0 else 0
            f1 = 2 * (precision * sensitivity) / (precision + sensitivity) if (precision + sensitivity) > 0 else 0
            accuracy = (tp + tn) / total if total > 0 else 0
            
            print(f"  Total Windows:................ {total}")
            print(f"  True Positives (TP):.......... {tp}")
            print(f"  False Positives (FP):......... {fp}")
            print(f"  True Negatives (TN):.......... {tn}")
            print(f"  False Negatives (FN):......... {fn}")
            print()
            print(f"  Sensitivity (Recall):......... {sensitivity:.2%}")
            print(f"  Specificity:.................. {specificity:.2%}")
            print(f"  Precision:.................... {precision:.2%}")
            print(f"  False Positive Rate:.......... {fpr:.2%}")
            print(f"  F1-Score:..................... {f1:.3f}")
            print(f"  Accuracy:..................... {accuracy:.2%}")
            print()
        
        # Stage analysis
        if self.detailed_results is not None:
            print("🎯 STAGE PERFORMANCE")
            print("-" * 80)
            
            stage_cols = [f'stage{i}_triggered' for i in range(1, 6)]
            stage_names = ['Free-fall', 'Velocity', 'Jerk', 'Orientation', 'SVM']
            
            fall_results = self.detailed_results[self.detailed_results['true_label'] == 'Fall']
            adl_results = self.detailed_results[self.detailed_results['true_label'] == 'ADL']
            
            print(f"  {'Stage':<20} {'Fall Trigger %':>15} {'ADL Trigger %':>15} {'Selectivity':>15}")
            print(f"  {'-'*20} {'-'*15} {'-'*15} {'-'*15}")
            
            for i, (col, name) in enumerate(zip(stage_cols, stage_names)):
                fall_trigger = fall_results[col].mean() * 100
                adl_trigger = adl_results[col].mean() * 100
                selectivity = fall_trigger - adl_trigger
                
                print(f"  {name:<20} {fall_trigger:>14.1f}% {adl_trigger:>14.1f}% {selectivity:>14.1f}%")
            
            print()
        
        # Fall type performance
        if self.fall_type_analysis is not None and len(self.fall_type_analysis) > 0:
            print("📉 PERFORMANCE BY FALL TYPE")
            print("-" * 80)
            
            sorted_falls = self.fall_type_analysis.sort_values('sensitivity', ascending=False)
            
            print(f"  {'Fall Type':<20} {'Total':>10} {'Detected':>10} {'Missed':>10} {'Sensitivity':>12}")
            print(f"  {'-'*20} {'-'*10} {'-'*10} {'-'*10} {'-'*12}")
            
            for _, row in sorted_falls.iterrows():
                print(f"  {row['fall_type']:<20} "
                      f"{row['total_windows']:>10} "
                      f"{row['true_positives']:>10} "
                      f"{row['false_negatives']:>10} "
                      f"{row['sensitivity']:>11.1%}")
            print()
        
        # ADL false positives
        if self.adl_analysis is not None and len(self.adl_analysis) > 0:
            print("🚫 FALSE POSITIVES BY ADL TYPE")
            print("-" * 80)
            
            sorted_adl = self.adl_analysis.sort_values('false_positive_rate', ascending=False)
            
            print(f"  {'ADL Type':<20} {'Total':>10} {'Correct':>10} {'False+':>10} {'FP Rate':>12}")
            print(f"  {'-'*20} {'-'*10} {'-'*10} {'-'*10} {'-'*12}")
            
            for _, row in sorted_adl.iterrows():
                print(f"  {row['adl_type']:<20} "
                      f"{row['total_windows']:>10} "
                      f"{row['true_negatives']:>10} "
                      f"{row['false_positives']:>10} "
                      f"{row['false_positive_rate']:>11.1%}")
            print()
        
        # Optimization exploration
        if self.optimization_results is not None:
            print("🔍 PARAMETER SENSITIVITY")
            print("-" * 80)
            
            param_cols = [col for col in self.optimization_results.columns if col.startswith('param_')]
            
            print("  Top 5 vs Bottom 5 parameter differences:")
            print()
            
            top5 = self.optimization_results.head(5)
            bottom5 = self.optimization_results.tail(5)
            
            for col in param_cols:
                param_name = col.replace('param_', '')
                top_mean = top5[col].mean()
                bottom_mean = bottom5[col].mean()
                diff = top_mean - bottom_mean
                
                print(f"  {param_name:<30} Top5: {top_mean:>6.2f}  Bottom5: {bottom_mean:>6.2f}  Δ: {diff:>6.2f}")
            
            print()
    
    def export_confusion_matrix(self, output_file: str = 'confusion_matrix.txt'):
        """Export confusion matrix"""
        if self.detailed_results is None:
            print("No detailed results available")
            return
        
        tp = len(self.detailed_results[
            (self.detailed_results['true_label'] == 'Fall') & 
            (self.detailed_results['predicted_label'] == 'Fall')
        ])
        fp = len(self.detailed_results[
            (self.detailed_results['true_label'] == 'ADL') & 
            (self.detailed_results['predicted_label'] == 'Fall')
        ])
        tn = len(self.detailed_results[
            (self.detailed_results['true_label'] == 'ADL') & 
            (self.detailed_results['predicted_label'] == 'ADL')
        ])
        fn = len(self.detailed_results[
            (self.detailed_results['true_label'] == 'Fall') & 
            (self.detailed_results['predicted_label'] == 'ADL')
        ])
        
        output_path = self.results_dir / output_file
        with open(output_path, 'w') as f:
            f.write("CONFUSION MATRIX\n")
            f.write("=" * 50 + "\n\n")
            f.write("                  Predicted\n")
            f.write("               Fall      ADL\n")
            f.write("           +----------+----------+\n")
            f.write(f"      Fall | {tp:>8} | {fn:>8} |\n")
            f.write("Actual     +----------+----------+\n")
            f.write(f"       ADL | {fp:>8} | {tn:>8} |\n")
            f.write("           +----------+----------+\n")
        
        print(f"✅ Confusion matrix saved to {output_path}")
    
    def export_stage_correlation(self, output_file: str = 'stage_correlation.csv'):
        """Analyze correlation between stages"""
        if self.detailed_results is None:
            print("No detailed results available")
            return
        
        stage_cols = [f'stage{i}_triggered' for i in range(1, 6)]
        stage_names = ['Stage1_Freefall', 'Stage2_Velocity', 'Stage3_Jerk', 
                      'Stage4_Orientation', 'Stage5_SVM']
        
        # Compute correlation
        stage_data = self.detailed_results[stage_cols].astype(int)
        stage_data.columns = stage_names
        
        correlation = stage_data.corr()
        
        output_path = self.results_dir / output_file
        correlation.to_csv(output_path)
        
        print(f"✅ Stage correlation saved to {output_path}")
        print()
        print("Stage Correlation Matrix:")
        print(correlation.round(3))
        print()
    
    def find_difficult_cases(self, n: int = 10):
        """Find most difficult cases (close to decision boundary)"""
        if self.detailed_results is None:
            print("No detailed results available")
            return
        
        print(f"🔎 MOST DIFFICULT CASES (Top {n})")
        print("-" * 80)
        print()
        
        # False negatives (missed falls)
        fn_cases = self.detailed_results[
            (self.detailed_results['true_label'] == 'Fall') & 
            (self.detailed_results['predicted_label'] == 'ADL')
        ]
        
        if len(fn_cases) > 0:
            print(f"  False Negatives (Missed Falls): {len(fn_cases)}")
            print(f"  {'Window ID':<40} {'Stages Triggered'}")
            print(f"  {'-'*40} {'-'*20}")
            
            for _, row in fn_cases.head(n).iterrows():
                print(f"  {row['window_id']:<40} {int(row['num_stages_triggered'])}/5")
            print()
        
        # False positives (ADL misclassified as fall)
        fp_cases = self.detailed_results[
            (self.detailed_results['true_label'] == 'ADL') & 
            (self.detailed_results['predicted_label'] == 'Fall')
        ]
        
        if len(fp_cases) > 0:
            print(f"  False Positives (ADL misclassified): {len(fp_cases)}")
            print(f"  {'Window ID':<40} {'Stages Triggered'}")
            print(f"  {'-'*40} {'-'*20}")
            
            for _, row in fp_cases.head(n).iterrows():
                print(f"  {row['window_id']:<40} {int(row['num_stages_triggered'])}/5")
            print()


def main():
    parser = argparse.ArgumentParser(
        description='Analyze Fall Detection Pipeline Results'
    )
    parser.add_argument(
        '--results-dir',
        type=str,
        default='results',
        help='Directory containing results'
    )
    parser.add_argument(
        '--export-all',
        action='store_true',
        help='Export all additional analysis files'
    )
    
    args = parser.parse_args()
    
    analyzer = ResultsAnalyzer(args.results_dir)
    
    # Print summary
    analyzer.print_summary()
    
    # Find difficult cases
    analyzer.find_difficult_cases()
    
    # Export additional files if requested
    if args.export_all:
        print("=" * 80)
        print("EXPORTING ADDITIONAL ANALYSIS")
        print("=" * 80)
        print()
        
        analyzer.export_confusion_matrix()
        analyzer.export_stage_correlation()
        
        print()
        print("✅ All exports complete")
        print()


if __name__ == '__main__':
    main()
