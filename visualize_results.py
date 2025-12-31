#!/usr/bin/env python3
"""
Visualization Tools for Fall Detection Results
Generates plots and charts from pipeline output
"""

import pandas as pd
import numpy as np
from pathlib import Path
import argparse
import json

# Try to import matplotlib
try:
    import matplotlib
    matplotlib.use('Agg')  # Non-interactive backend
    import matplotlib.pyplot as plt
    import seaborn as sns
    sns.set_style('whitegrid')
    PLOTTING_AVAILABLE = True
except ImportError:
    PLOTTING_AVAILABLE = False
    print("Warning: matplotlib/seaborn not installed. Install with:")
    print("  pip install matplotlib seaborn")


class ResultsVisualizer:
    """Generate visualizations from pipeline results"""
    
    def __init__(self, results_dir: str = 'results'):
        self.results_dir = Path(results_dir)
        
        # Load data
        self.detailed_results = self._load_csv('detailed_results.csv')
        self.fall_analysis = self._load_csv('fall_type_analysis.csv')
        self.adl_analysis = self._load_csv('adl_analysis.csv')
        self.opt_results = self._load_csv('optimization_results.csv')
        self.best_params = self._load_json('best_parameters.json')
        
        print(f"✅ Loaded results from {self.results_dir}")
    
    def _load_csv(self, filename: str):
        """Load CSV file"""
        filepath = self.results_dir / filename
        if filepath.exists():
            return pd.read_csv(filepath)
        else:
            print(f"⚠️  File not found: {filename}")
            return None
    
    def _load_json(self, filename: str):
        """Load JSON file"""
        filepath = self.results_dir / filename
        if filepath.exists():
            with open(filepath, 'r') as f:
                return json.load(f)
        return None
    
    def plot_confusion_matrix(self):
        """Plot confusion matrix"""
        if not PLOTTING_AVAILABLE or self.detailed_results is None:
            return
        
        df = self.detailed_results
        
        # Count outcomes
        tp = len(df[(df['true_label'] == 'Fall') & (df['predicted_label'] == 'Fall')])
        fp = len(df[(df['true_label'] == 'ADL') & (df['predicted_label'] == 'Fall')])
        tn = len(df[(df['true_label'] == 'ADL') & (df['predicted_label'] == 'ADL')])
        fn = len(df[(df['true_label'] == 'Fall') & (df['predicted_label'] == 'ADL')])
        
        # Create matrix
        cm = np.array([[tp, fn], [fp, tn]])
        
        # Calculate percentages
        cm_percent = cm / cm.sum() * 100
        
        # Plot
        fig, ax = plt.subplots(figsize=(10, 8))
        
        # Heatmap
        sns.heatmap(cm, annot=False, fmt='d', cmap='Blues',
                   xticklabels=['Fall', 'ADL'],
                   yticklabels=['Fall', 'ADL'],
                   cbar_kws={'label': 'Count'},
                   ax=ax)
        
        # Add text annotations with counts and percentages
        for i in range(2):
            for j in range(2):
                text = f'{cm[i, j]}\n({cm_percent[i, j]:.1f}%)'
                ax.text(j + 0.5, i + 0.5, text,
                       ha='center', va='center',
                       color='white' if cm[i, j] > cm.max() / 2 else 'black',
                       fontsize=14, fontweight='bold')
        
        ax.set_xlabel('Predicted Label', fontsize=12, fontweight='bold')
        ax.set_ylabel('True Label', fontsize=12, fontweight='bold')
        ax.set_title('Confusion Matrix', fontsize=14, fontweight='bold', pad=20)
        
        # Add metrics text
        total = tp + fp + tn + fn
        sensitivity = tp / (tp + fn) if (tp + fn) > 0 else 0
        specificity = tn / (tn + fp) if (tn + fp) > 0 else 0
        precision = tp / (tp + fp) if (tp + fp) > 0 else 0
        accuracy = (tp + tn) / total if total > 0 else 0
        
        metrics_text = (
            f'Sensitivity: {sensitivity:.2%}\n'
            f'Specificity: {specificity:.2%}\n'
            f'Precision: {precision:.2%}\n'
            f'Accuracy: {accuracy:.2%}'
        )
        
        ax.text(1.15, 0.5, metrics_text,
               transform=ax.transAxes,
               fontsize=11,
               verticalalignment='center',
               bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))
        
        plt.tight_layout()
        output_path = self.results_dir / 'confusion_matrix.png'
        plt.savefig(output_path, dpi=300, bbox_inches='tight')
        plt.close()
        
        print(f"✅ Saved {output_path}")
    
    def plot_stage_performance(self):
        """Plot performance of each detection stage"""
        if not PLOTTING_AVAILABLE or self.detailed_results is None:
            return
        
        df = self.detailed_results
        
        stage_cols = [f'stage{i}_triggered' for i in range(1, 6)]
        stage_names = ['Free-fall', 'Velocity', 'Jerk', 'Orientation', 'SVM']
        
        # Separate Fall and ADL results
        fall_results = df[df['true_label'] == 'Fall']
        adl_results = df[df['true_label'] == 'ADL']
        
        # Calculate trigger rates
        fall_rates = [fall_results[col].mean() * 100 for col in stage_cols]
        adl_rates = [adl_results[col].mean() * 100 for col in stage_cols]
        selectivity = [f - a for f, a in zip(fall_rates, adl_rates)]
        
        # Create subplots
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 10))
        
        # Plot 1: Trigger rates
        x = np.arange(len(stage_names))
        width = 0.35
        
        bars1 = ax1.bar(x - width/2, fall_rates, width, label='Fall', 
                       color='#d62728', alpha=0.8)
        bars2 = ax1.bar(x + width/2, adl_rates, width, label='ADL',
                       color='#2ca02c', alpha=0.8)
        
        ax1.set_xlabel('Detection Stage', fontsize=12, fontweight='bold')
        ax1.set_ylabel('Trigger Rate (%)', fontsize=12, fontweight='bold')
        ax1.set_title('Stage Performance: Trigger Rates', fontsize=14, fontweight='bold')
        ax1.set_xticks(x)
        ax1.set_xticklabels(stage_names)
        ax1.legend(fontsize=11)
        ax1.grid(True, alpha=0.3, axis='y')
        ax1.set_ylim(0, 105)
        
        # Add value labels on bars
        for bars in [bars1, bars2]:
            for bar in bars:
                height = bar.get_height()
                ax1.text(bar.get_x() + bar.get_width()/2., height + 1,
                        f'{height:.1f}%',
                        ha='center', va='bottom', fontsize=9)
        
        # Plot 2: Selectivity (Fall rate - ADL rate)
        colors = ['#2ca02c' if s > 0 else '#d62728' for s in selectivity]
        bars3 = ax2.bar(stage_names, selectivity, color=colors, alpha=0.8)
        
        ax2.set_xlabel('Detection Stage', fontsize=12, fontweight='bold')
        ax2.set_ylabel('Selectivity (Fall% - ADL%)', fontsize=12, fontweight='bold')
        ax2.set_title('Stage Selectivity (Higher is Better)', fontsize=14, fontweight='bold')
        ax2.axhline(y=0, color='black', linestyle='-', linewidth=0.8)
        ax2.grid(True, alpha=0.3, axis='y')
        
        # Add value labels
        for bar, val in zip(bars3, selectivity):
            height = bar.get_height()
            ax2.text(bar.get_x() + bar.get_width()/2., height + (2 if height > 0 else -2),
                    f'{val:.1f}%',
                    ha='center', va='bottom' if height > 0 else 'top', fontsize=10)
        
        plt.tight_layout()
        output_path = self.results_dir / 'stage_performance.png'
        plt.savefig(output_path, dpi=300, bbox_inches='tight')
        plt.close()
        
        print(f"✅ Saved {output_path}")
    
    def plot_fall_type_analysis(self):
        """Plot performance by fall type"""
        if not PLOTTING_AVAILABLE or self.fall_analysis is None:
            return
        
        df = self.fall_analysis.sort_values('sensitivity', ascending=True)
        
        fig, ax = plt.subplots(figsize=(12, 8))
        
        # Horizontal bar chart
        bars = ax.barh(df['fall_type'], df['sensitivity'] * 100, 
                      color='#1f77b4', alpha=0.8)
        
        # Add target line
        ax.axvline(x=80, color='red', linestyle='--', linewidth=2, 
                  label='Target (80%)', alpha=0.7)
        
        # Color bars below target differently
        for i, (bar, sens) in enumerate(zip(bars, df['sensitivity'] * 100)):
            if sens < 80:
                bar.set_color('#d62728')
                bar.set_alpha(0.7)
        
        ax.set_xlabel('Sensitivity (%)', fontsize=12, fontweight='bold')
        ax.set_ylabel('Fall Type', fontsize=12, fontweight='bold')
        ax.set_title('Fall Detection Sensitivity by Fall Type', 
                    fontsize=14, fontweight='bold', pad=20)
        ax.grid(True, alpha=0.3, axis='x')
        ax.set_xlim(0, 105)
        ax.legend(fontsize=11)
        
        # Add value labels
        for i, (bar, row) in enumerate(zip(bars, df.itertuples())):
            width = bar.get_width()
            label_text = f'{width:.1f}% ({row.true_positives}/{row.total_windows})'
            ax.text(width + 1, bar.get_y() + bar.get_height()/2,
                   label_text,
                   ha='left', va='center', fontsize=10)
        
        plt.tight_layout()
        output_path = self.results_dir / 'fall_type_analysis.png'
        plt.savefig(output_path, dpi=300, bbox_inches='tight')
        plt.close()
        
        print(f"✅ Saved {output_path}")
    
    def plot_adl_false_positives(self):
        """Plot false positive rates by ADL type"""
        if not PLOTTING_AVAILABLE or self.adl_analysis is None:
            return
        
        df = self.adl_analysis.sort_values('false_positive_rate', ascending=True)
        
        fig, ax = plt.subplots(figsize=(12, 8))
        
        # Horizontal bar chart
        bars = ax.barh(df['adl_type'], df['false_positive_rate'] * 100,
                      color='#2ca02c', alpha=0.8)
        
        # Add target line
        ax.axvline(x=5, color='red', linestyle='--', linewidth=2,
                  label='Target (5%)', alpha=0.7)
        
        # Color bars above target differently
        for i, (bar, fpr) in enumerate(zip(bars, df['false_positive_rate'] * 100)):
            if fpr > 5:
                bar.set_color('#d62728')
                bar.set_alpha(0.7)
        
        ax.set_xlabel('False Positive Rate (%)', fontsize=12, fontweight='bold')
        ax.set_ylabel('ADL Type', fontsize=12, fontweight='bold')
        ax.set_title('False Positive Rate by ADL Type (Lower is Better)',
                    fontsize=14, fontweight='bold', pad=20)
        ax.grid(True, alpha=0.3, axis='x')
        ax.set_xlim(0, max(df['false_positive_rate'].max() * 100 + 5, 20))
        ax.legend(fontsize=11)
        
        # Add value labels
        for i, (bar, row) in enumerate(zip(bars, df.itertuples())):
            width = bar.get_width()
            label_text = f'{width:.1f}% ({row.false_positives}/{row.total_windows})'
            ax.text(width + 0.3, bar.get_y() + bar.get_height()/2,
                   label_text,
                   ha='left', va='center', fontsize=10)
        
        plt.tight_layout()
        output_path = self.results_dir / 'adl_false_positives.png'
        plt.savefig(output_path, dpi=300, bbox_inches='tight')
        plt.close()
        
        print(f"✅ Saved {output_path}")
    
    def plot_confidence_distribution(self):
        """Plot distribution of confidence scores"""
        if not PLOTTING_AVAILABLE or self.detailed_results is None:
            return
        
        df = self.detailed_results
        
        # Calculate average confidence per window
        df['avg_confidence'] = df[['stage1_confidence', 'stage2_confidence',
                                   'stage3_confidence', 'stage4_confidence',
                                   'stage5_confidence']].mean(axis=1)
        
        fall_conf = df[df['true_label'] == 'Fall']['avg_confidence']
        adl_conf = df[df['true_label'] == 'ADL']['avg_confidence']
        
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))
        
        # Histogram
        ax1.hist(fall_conf, bins=20, alpha=0.7, label='Fall', color='#d62728', density=True)
        ax1.hist(adl_conf, bins=20, alpha=0.7, label='ADL', color='#2ca02c', density=True)
        ax1.set_xlabel('Average Confidence Score', fontsize=12, fontweight='bold')
        ax1.set_ylabel('Density', fontsize=12, fontweight='bold')
        ax1.set_title('Confidence Score Distribution', fontsize=14, fontweight='bold')
        ax1.legend(fontsize=11)
        ax1.grid(True, alpha=0.3, axis='y')
        
        # Box plot
        data_to_plot = [fall_conf, adl_conf]
        bp = ax2.boxplot(data_to_plot, labels=['Fall', 'ADL'],
                        patch_artist=True,
                        notch=True,
                        showmeans=True)
        
        # Color boxes
        colors = ['#d62728', '#2ca02c']
        for patch, color in zip(bp['boxes'], colors):
            patch.set_facecolor(color)
            patch.set_alpha(0.7)
        
        ax2.set_ylabel('Average Confidence Score', fontsize=12, fontweight='bold')
        ax2.set_title('Confidence Score Comparison', fontsize=14, fontweight='bold')
        ax2.grid(True, alpha=0.3, axis='y')
        
        plt.tight_layout()
        output_path = self.results_dir / 'confidence_distribution.png'
        plt.savefig(output_path, dpi=300, bbox_inches='tight')
        plt.close()
        
        print(f"✅ Saved {output_path}")
    
    def plot_parameter_sensitivity(self):
        """Plot parameter sensitivity from optimization results"""
        if not PLOTTING_AVAILABLE or self.opt_results is None:
            return
        
        # Get top 20 results
        df = self.opt_results.head(20)
        
        param_cols = [col for col in df.columns if col.startswith('param_')]
        
        fig, axes = plt.subplots(2, 3, figsize=(16, 10))
        axes = axes.flatten()
        
        for i, col in enumerate(param_cols):
            if i >= len(axes):
                break
            
            ax = axes[i]
            param_name = col.replace('param_', '').replace('_', ' ').title()
            
            # Scatter plot of parameter value vs score
            scatter = ax.scatter(df[col], df['val_score'], 
                               c=df['val_score'], cmap='viridis',
                               s=100, alpha=0.7, edgecolors='black')
            
            # Best parameter (first row)
            best_val = df[col].iloc[0]
            best_score = df['val_score'].iloc[0]
            ax.scatter([best_val], [best_score], 
                      color='red', s=200, marker='*',
                      edgecolors='black', linewidths=2,
                      label='Best', zorder=10)
            
            ax.set_xlabel(param_name, fontsize=11, fontweight='bold')
            ax.set_ylabel('Validation Score', fontsize=11, fontweight='bold')
            ax.set_title(f'{param_name} Sensitivity', fontsize=12, fontweight='bold')
            ax.grid(True, alpha=0.3)
            ax.legend(fontsize=9)
            
            # Add colorbar
            plt.colorbar(scatter, ax=ax, label='Score')
        
        # Hide unused subplots
        for i in range(len(param_cols), len(axes)):
            axes[i].axis('off')
        
        plt.tight_layout()
        output_path = self.results_dir / 'parameter_sensitivity.png'
        plt.savefig(output_path, dpi=300, bbox_inches='tight')
        plt.close()
        
        print(f"✅ Saved {output_path}")
    
    def generate_all_plots(self):
        """Generate all available plots"""
        if not PLOTTING_AVAILABLE:
            print("❌ Plotting not available. Install matplotlib and seaborn:")
            print("   pip install matplotlib seaborn")
            return
        
        print("\nGenerating visualizations...")
        print("-" * 80)
        
        self.plot_confusion_matrix()
        self.plot_stage_performance()
        self.plot_fall_type_analysis()
        self.plot_adl_false_positives()
        self.plot_confidence_distribution()
        self.plot_parameter_sensitivity()
        
        print("-" * 80)
        print(f"\n✅ All visualizations saved to {self.results_dir}/")
    
    def generate_summary_report(self):
        """Generate text summary report"""
        output_path = self.results_dir / 'summary_report.txt'
        
        with open(output_path, 'w') as f:
            f.write("=" * 80 + "\n")
            f.write("FALL DETECTION PIPELINE - SUMMARY REPORT\n")
            f.write("=" * 80 + "\n\n")
            
            # Best parameters
            if self.best_params:
                f.write("BEST PARAMETERS\n")
                f.write("-" * 80 + "\n")
                for key, value in self.best_params.items():
                    f.write(f"  {key:.<40} {value}\n")
                f.write("\n")
            
            # Overall metrics
            if self.detailed_results is not None:
                df = self.detailed_results
                tp = len(df[(df['true_label'] == 'Fall') & (df['predicted_label'] == 'Fall')])
                fp = len(df[(df['true_label'] == 'ADL') & (df['predicted_label'] == 'Fall')])
                tn = len(df[(df['true_label'] == 'ADL') & (df['predicted_label'] == 'ADL')])
                fn = len(df[(df['true_label'] == 'Fall') & (df['predicted_label'] == 'ADL')])
                
                total = len(df)
                sensitivity = tp / (tp + fn) if (tp + fn) > 0 else 0
                specificity = tn / (tn + fp) if (tn + fp) > 0 else 0
                precision = tp / (tp + fp) if (tp + fp) > 0 else 0
                fpr = fp / (fp + tn) if (fp + tn) > 0 else 0
                f1 = 2 * (precision * sensitivity) / (precision + sensitivity) if (precision + sensitivity) > 0 else 0
                accuracy = (tp + tn) / total if total > 0 else 0
                
                f.write("OVERALL PERFORMANCE\n")
                f.write("-" * 80 + "\n")
                f.write(f"  Total Windows:.................... {total}\n")
                f.write(f"  True Positives (TP):.............. {tp}\n")
                f.write(f"  False Positives (FP):............. {fp}\n")
                f.write(f"  True Negatives (TN):.............. {tn}\n")
                f.write(f"  False Negatives (FN):............. {fn}\n")
                f.write("\n")
                f.write(f"  Sensitivity (Recall):............. {sensitivity:.2%}\n")
                f.write(f"  Specificity:...................... {specificity:.2%}\n")
                f.write(f"  Precision:........................ {precision:.2%}\n")
                f.write(f"  False Positive Rate:.............. {fpr:.2%}\n")
                f.write(f"  F1-Score:......................... {f1:.3f}\n")
                f.write(f"  Accuracy:......................... {accuracy:.2%}\n")
                f.write("\n")
            
            f.write("=" * 80 + "\n")
            f.write("Report generated by visualize_results.py\n")
            f.write("=" * 80 + "\n")
        
        print(f"✅ Saved {output_path}")


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description='Visualize Fall Detection Pipeline Results'
    )
    parser.add_argument(
        '--results-dir',
        type=str,
        default='results',
        help='Directory containing results'
    )
    parser.add_argument(
        '--plot',
        type=str,
        choices=['confusion', 'stages', 'fall_types', 'adl', 'confidence', 'parameters', 'all'],
        help='Generate specific plot (default: all)'
    )
    
    args = parser.parse_args()
    
    visualizer = ResultsVisualizer(args.results_dir)
    
    if args.plot == 'confusion':
        visualizer.plot_confusion_matrix()
    elif args.plot == 'stages':
        visualizer.plot_stage_performance()
    elif args.plot == 'fall_types':
        visualizer.plot_fall_type_analysis()
    elif args.plot == 'adl':
        visualizer.plot_adl_false_positives()
    elif args.plot == 'confidence':
        visualizer.plot_confidence_distribution()
    elif args.plot == 'parameters':
        visualizer.plot_parameter_sensitivity()
    else:
        # Generate all plots
        visualizer.generate_all_plots()
        visualizer.generate_summary_report()


if __name__ == '__main__':
    main()
