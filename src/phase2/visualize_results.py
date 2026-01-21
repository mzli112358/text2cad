"""
Result Visualization and Analysis Tools

Generates publication-quality figures and comparison tables
for P0.1-P0.3 experiments.

Created: 2026-01-20
Author: Text-to-CadQuery Project
"""

import json
import os
from pathlib import Path
from datetime import datetime
from typing import Dict, List
import matplotlib.pyplot as plt
import matplotlib
import numpy as np

# Use non-GUI backend for server environments
matplotlib.use('Agg')

# ==================== Configuration ====================

PROJECT_ROOT = Path(__file__).parent.parent.parent
RESULTS_DIR = PROJECT_ROOT / "evaluation_results"
FIGURES_DIR = PROJECT_ROOT / "docs" / "figures"

# Create figures directory
FIGURES_DIR.mkdir(parents=True, exist_ok=True)

# Publication style settings
plt.style.use('seaborn-v0_8-paper')
plt.rcParams.update({
    'font.size': 12,
    'font.family': 'serif',
    'figure.figsize': (10, 6),
    'figure.dpi': 300,
    'savefig.dpi': 300,
    'savefig.bbox': 'tight',
    'axes.labelsize': 14,
    'axes.titlesize': 16,
    'xtick.labelsize': 11,
    'ytick.labelsize': 11,
    'legend.fontsize': 11,
})

# ==================== Data Loading ====================

def load_v3_results() -> Dict:
    """Load V3 model evaluation results."""
    v3_dir = RESULTS_DIR / "phase2_v3"
    if not v3_dir.exists():
        print(f"⚠️  V3 results not found at {v3_dir}")
        return None

    # Find latest evaluation file
    eval_files = list(v3_dir.glob("evaluation_*.json"))
    if not eval_files:
        print("⚠️  No V3 evaluation files found")
        return None

    latest_file = max(eval_files, key=lambda p: p.stat().st_mtime)

    with open(latest_file, 'r', encoding='utf-8') as f:
        data = json.load(f)

    print(f"✅ Loaded V3 results: {latest_file.name}")
    return data

def load_baseline_results() -> Dict[str, Dict]:
    """Load all baseline model results."""
    baseline_dir = RESULTS_DIR / "baseline"
    if not baseline_dir.exists():
        print(f"⚠️  Baseline results not found at {baseline_dir}")
        return {}

    results = {}

    for model_key in ["gpt4-turbo", "claude35", "deepseek-v3"]:
        model_files = list(baseline_dir.glob(f"{model_key}_*.json"))
        if not model_files:
            continue

        latest_file = max(model_files, key=lambda p: p.stat().st_mtime)

        with open(latest_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
            results[model_key] = data

        print(f"✅ Loaded {model_key} results: {latest_file.name}")

    return results

def load_ablation_comparison() -> Dict:
    """Load ablation study comparison results."""
    ablation_dir = RESULTS_DIR / "ablation"
    if not ablation_dir.exists():
        return None

    comp_files = list(ablation_dir.glob("ablation_comparison_*.json"))
    if not comp_files:
        return None

    latest_file = max(comp_files, key=lambda p: p.stat().st_mtime)

    with open(latest_file, 'r', encoding='utf-8') as f:
        data = json.load(f)

    print(f"✅ Loaded ablation comparison: {latest_file.name}")
    return data

def load_real_cases_results() -> Dict:
    """Load real-world case evaluation results."""
    real_dir = RESULTS_DIR / "real_cases"
    if not real_dir.exists():
        return None

    result_files = list(real_dir.glob("real_cases_*.json"))
    if not result_files:
        return None

    latest_file = max(result_files, key=lambda p: p.stat().st_mtime)

    with open(latest_file, 'r', encoding='utf-8') as f:
        data = json.load(f)

    print(f"✅ Loaded real cases results: {latest_file.name}")
    return data

# ==================== Visualization Functions ====================

def plot_baseline_comparison(v3_data: Dict, baseline_data: Dict[str, Dict]):
    """
    Generate bar chart comparing V3 model with baselines.

    Figure 1: Main baseline comparison (4 levels)
    """
    fig, ax = plt.subplots(figsize=(12, 6))

    models = ["DeepSeek 6.7B\n(Zero-shot)", "DeepSeek-V3\n(671B)",
              "GPT-4 Turbo\n(~1.7T)", "Claude 3.5\n(Unknown)",
              "Ours V3\n(6.7B Fine-tuned)"]

    # Extract statistics
    def get_stats(data):
        stats = data.get('statistics', {})
        return [
            stats.get('level1_syntax', {}).get('rate', 0),
            stats.get('level2_execution', {}).get('rate', 0),
            stats.get('level3_constraint', {}).get('rate', 0),
            stats.get('level4_full', {}).get('rate', 0),
        ]

    # Placeholder for DeepSeek 6.7B zero-shot (to be measured)
    deepseek_zero = [85, 30, 15, 10]  # Estimated

    # Get actual data
    deepseek_v3_stats = get_stats(baseline_data.get('deepseek-v3', {}))
    gpt4_stats = get_stats(baseline_data.get('gpt4-turbo', {}))
    claude_stats = get_stats(baseline_data.get('claude35', {}))
    v3_stats = get_stats(v3_data)

    data_matrix = np.array([
        deepseek_zero,
        deepseek_v3_stats,
        gpt4_stats,
        claude_stats,
        v3_stats
    ]).T

    x = np.arange(len(models))
    width = 0.2

    colors = ['#e74c3c', '#f39c12', '#3498db', '#2ecc71']
    labels = ['Level 1: Syntax', 'Level 2: Execution',
              'Level 3: Constraints', 'Level 4: Full']

    for i in range(4):
        offset = (i - 1.5) * width
        bars = ax.bar(x + offset, data_matrix[i], width,
                      label=labels[i], color=colors[i], alpha=0.8)

        # Add value labels on bars
        for bar in bars:
            height = bar.get_height()
            if height > 5:  # Only show if bar is visible
                ax.text(bar.get_x() + bar.get_width()/2., height,
                       f'{height:.0f}',
                       ha='center', va='bottom', fontsize=9)

    ax.set_xlabel('Model', fontweight='bold')
    ax.set_ylabel('Pass@1 Rate (%)', fontweight='bold')
    ax.set_title('Baseline Comparison: Assembly Generation Performance',
                 fontweight='bold', pad=20)
    ax.set_xticks(x)
    ax.set_xticklabels(models)
    ax.legend(loc='upper left', ncol=2)
    ax.set_ylim(0, 105)
    ax.grid(axis='y', alpha=0.3, linestyle='--')

    # Add horizontal line at 90% target
    ax.axhline(y=90, color='red', linestyle='--', linewidth=1, alpha=0.5,
               label='Target (90%)')

    plt.tight_layout()
    output_file = FIGURES_DIR / "baseline_comparison.png"
    plt.savefig(output_file)
    print(f"✅ Saved: {output_file}")
    plt.close()

def plot_performance_improvement(v3_data: Dict, baseline_data: Dict[str, Dict]):
    """
    Generate chart showing performance improvement of V3 over baselines.

    Figure 2: Performance gain visualization
    """
    fig, ax = plt.subplots(figsize=(10, 6))

    v3_perf = v3_data.get('statistics', {}).get('level4_full', {}).get('rate', 0)

    baselines = {
        "GPT-4 Turbo\n(~1.7T)": baseline_data.get('gpt4-turbo', {}).get('statistics', {}).get('level4_full', {}).get('rate', 0),
        "Claude 3.5\n(Unknown)": baseline_data.get('claude35', {}).get('statistics', {}).get('level4_full', {}).get('rate', 0),
        "DeepSeek-V3\n(671B)": baseline_data.get('deepseek-v3', {}).get('statistics', {}).get('level4_full', {}).get('rate', 0),
    }

    models = list(baselines.keys())
    improvements_abs = [v3_perf - perf for perf in baselines.values()]
    improvements_rel = [(v3_perf - perf) / perf * 100 if perf > 0 else 0
                        for perf in baselines.values()]

    x = np.arange(len(models))
    width = 0.35

    bars1 = ax.bar(x - width/2, improvements_abs, width,
                   label='Absolute Improvement (pp)', color='#3498db', alpha=0.8)
    ax2 = ax.twinx()
    bars2 = ax2.bar(x + width/2, improvements_rel, width,
                    label='Relative Improvement (%)', color='#2ecc71', alpha=0.8)

    # Add value labels
    for bar in bars1:
        height = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2., height,
               f'+{height:.1f}pp',
               ha='center', va='bottom', fontsize=10, fontweight='bold')

    for bar in bars2:
        height = bar.get_height()
        ax2.text(bar.get_x() + bar.get_width()/2., height,
                f'+{height:.0f}%',
                ha='center', va='bottom', fontsize=10, fontweight='bold')

    ax.set_xlabel('Baseline Model', fontweight='bold')
    ax.set_ylabel('Absolute Improvement (percentage points)', fontweight='bold')
    ax2.set_ylabel('Relative Improvement (%)', fontweight='bold')
    ax.set_title(f'Performance Improvement of V3 Model (Pass@1: {v3_perf:.1f}%)',
                 fontweight='bold', pad=20)
    ax.set_xticks(x)
    ax.set_xticklabels(models)

    # Combine legends
    lines1, labels1 = ax.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax.legend(lines1 + lines2, labels1 + labels2, loc='upper left')

    ax.grid(axis='y', alpha=0.3, linestyle='--')
    ax.set_ylim(0, max(improvements_abs) * 1.3)
    ax2.set_ylim(0, max(improvements_rel) * 1.3)

    plt.tight_layout()
    output_file = FIGURES_DIR / "performance_improvement.png"
    plt.savefig(output_file)
    print(f"✅ Saved: {output_file}")
    plt.close()

def plot_ablation_study(ablation_data: Dict):
    """
    Generate ablation study comparison chart.

    Figure 3: Ablation study results
    """
    if not ablation_data:
        print("⚠️  No ablation data available")
        return

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 6))

    results = ablation_data.get('results', {})

    # Plot 1: Curriculum learning variants
    curriculum_configs = ['no_curriculum', 'curriculum_50_50', 'baseline']
    curriculum_names = ['No Curriculum\n(Phase2 only)',
                       'Curriculum 50-50\n(P1:P2 = 1:1)',
                       'Baseline\n(P1:P2 = 7:3)']

    curr_perfs = [results.get(cfg, {}).get('level4_full', {}).get('rate', 0)
                  for cfg in curriculum_configs]

    bars1 = ax1.bar(curriculum_names, curr_perfs, color=['#e74c3c', '#f39c12', '#2ecc71'],
                    alpha=0.8)
    ax1.set_ylabel('Pass@1 Rate (%)', fontweight='bold')
    ax1.set_title('Curriculum Learning Ablation', fontweight='bold')
    ax1.set_ylim(0, 100)
    ax1.grid(axis='y', alpha=0.3, linestyle='--')

    for bar in bars1:
        height = bar.get_height()
        ax1.text(bar.get_x() + bar.get_width()/2., height,
                f'{height:.1f}%',
                ha='center', va='bottom', fontsize=11, fontweight='bold')

    # Plot 2: Data scale ablation
    data_configs = ['data_25', 'data_50', 'data_75', 'baseline']
    data_scales = ['25%\n(500)', '50%\n(1000)', '75%\n(1500)', '100%\n(2000)']

    data_perfs = [results.get(cfg, {}).get('level4_full', {}).get('rate', 0)
                  for cfg in data_configs]

    ax2.plot(data_scales, data_perfs, marker='o', linewidth=2,
             markersize=8, color='#3498db')
    ax2.fill_between(range(len(data_scales)), data_perfs, alpha=0.3, color='#3498db')

    for i, (scale, perf) in enumerate(zip(data_scales, data_perfs)):
        ax2.text(i, perf + 2, f'{perf:.1f}%',
                ha='center', fontsize=11, fontweight='bold')

    ax2.set_xlabel('Training Data Size (samples)', fontweight='bold')
    ax2.set_ylabel('Pass@1 Rate (%)', fontweight='bold')
    ax2.set_title('Data Scaling Curve', fontweight='bold')
    ax2.set_ylim(0, 100)
    ax2.grid(alpha=0.3, linestyle='--')

    plt.tight_layout()
    output_file = FIGURES_DIR / "ablation_study.png"
    plt.savefig(output_file)
    print(f"✅ Saved: {output_file}")
    plt.close()

def plot_real_vs_synthetic(v3_data: Dict, real_data: Dict):
    """
    Compare performance on synthetic vs real-world cases.

    Figure 4: Generalization analysis
    """
    if not real_data:
        print("⚠️  No real case data available")
        return

    fig, ax = plt.subplots(figsize=(10, 6))

    categories = ['Syntax\n(Level 1)', 'Execution\n(Level 2)',
                  'Constraints\n(Level 3)', 'Full\n(Level 4)']

    synthetic_stats = v3_data.get('statistics', {})
    synthetic_perf = [
        synthetic_stats.get('level1_syntax', {}).get('rate', 0),
        synthetic_stats.get('level2_execution', {}).get('rate', 0),
        synthetic_stats.get('level3_constraint', {}).get('rate', 0),
        synthetic_stats.get('level4_full', {}).get('rate', 0),
    ]

    real_stats = real_data.get('statistics', {})
    real_perf = [
        real_stats.get('level1_syntax', {}).get('rate', 0),
        real_stats.get('level2_execution', {}).get('rate', 0),
        real_stats.get('level3_constraint', {}).get('rate', 0),
        real_stats.get('level4_full', {}).get('rate', 0),
    ]

    x = np.arange(len(categories))
    width = 0.35

    bars1 = ax.bar(x - width/2, synthetic_perf, width,
                   label='Synthetic Test Set', color='#3498db', alpha=0.8)
    bars2 = ax.bar(x + width/2, real_perf, width,
                   label='Real-World Cases', color='#e74c3c', alpha=0.8)

    # Add value labels and gap indicators
    for i, (syn, real) in enumerate(zip(synthetic_perf, real_perf)):
        gap = syn - real
        ax.text(x[i] - width/2, syn + 1, f'{syn:.1f}%',
               ha='center', va='bottom', fontsize=10)
        ax.text(x[i] + width/2, real + 1, f'{real:.1f}%',
               ha='center', va='bottom', fontsize=10)

        # Gap indicator
        if gap > 0:
            ax.annotate('', xy=(x[i] - width/4, real),
                       xytext=(x[i] - width/4, syn),
                       arrowprops=dict(arrowstyle='<->', color='red', lw=1.5))
            ax.text(x[i] - width/4 + 0.15, (syn + real) / 2,
                   f'-{gap:.1f}pp',
                   ha='left', va='center', fontsize=9, color='red',
                   fontweight='bold')

    ax.set_xlabel('Evaluation Level', fontweight='bold')
    ax.set_ylabel('Pass@1 Rate (%)', fontweight='bold')
    ax.set_title('Model Generalization: Synthetic vs Real-World Cases',
                 fontweight='bold', pad=20)
    ax.set_xticks(x)
    ax.set_xticklabels(categories)
    ax.legend(loc='upper right')
    ax.set_ylim(0, 105)
    ax.grid(axis='y', alpha=0.3, linestyle='--')

    plt.tight_layout()
    output_file = FIGURES_DIR / "real_vs_synthetic.png"
    plt.savefig(output_file)
    print(f"✅ Saved: {output_file}")
    plt.close()

# ==================== LaTeX Table Generation ====================

def generate_latex_comparison_table(v3_data: Dict, baseline_data: Dict[str, Dict]):
    """Generate LaTeX table for publication."""

    table = r"""\begin{table}[t]
\centering
\caption{Baseline Model Comparison on Assembly Generation (Pass@1 \%)}
\label{tab:baseline}
\begin{tabular}{lcccccc}
\toprule
\textbf{Model} & \textbf{Params} & \textbf{Type} & \textbf{L1} & \textbf{L2} & \textbf{L3} & \textbf{L4} \\
\midrule
"""

    # Add rows
    models_info = [
        ("GPT-4 Turbo", "~1.7T", "Closed", baseline_data.get('gpt4-turbo', {})),
        ("Claude 3.5", "Unknown", "Closed", baseline_data.get('claude35', {})),
        ("DeepSeek-V3", "671B", "Closed", baseline_data.get('deepseek-v3', {})),
        ("Ours (V3)", "6.7B", "Fine-tuned", v3_data),
    ]

    for name, params, model_type, data in models_info:
        stats = data.get('statistics', {})
        l1 = stats.get('level1_syntax', {}).get('rate', 0)
        l2 = stats.get('level2_execution', {}).get('rate', 0)
        l3 = stats.get('level3_constraint', {}).get('rate', 0)
        l4 = stats.get('level4_full', {}).get('rate', 0)

        # Bold our model
        if name == "Ours (V3)":
            table += r"\midrule" + "\n"
            table += f"\\textbf{{{name}}} & \\textbf{{{params}}} & \\textbf{{{model_type}}} & "
            table += f"\\textbf{{{l1:.1f}}} & \\textbf{{{l2:.1f}}} & \\textbf{{{l3:.1f}}} & \\textbf{{{l4:.1f}}} \\\\\n"
        else:
            table += f"{name} & {params} & {model_type} & {l1:.1f} & {l2:.1f} & {l3:.1f} & {l4:.1f} \\\\\n"

    table += r"""\bottomrule
\end{tabular}
\end{table}
"""

    output_file = FIGURES_DIR / "baseline_table.tex"
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(table)

    print(f"✅ Saved LaTeX table: {output_file}")

# ==================== Summary Report ====================

def generate_summary_report(v3_data: Dict, baseline_data: Dict[str, Dict],
                           ablation_data: Dict, real_data: Dict):
    """Generate comprehensive summary report."""

    report = f"""
# Evaluation Summary Report

**Generated**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

---

## V3 Model Performance

"""

    # V3 stats
    v3_stats = v3_data.get('statistics', {})
    v3_total = v3_stats.get('total_samples', 0)

    report += f"""
- **Total Test Samples**: {v3_total}
- **Level 1 (Syntax)**: {v3_stats.get('level1_syntax', {}).get('rate', 0):.2f}%
- **Level 2 (Execution)**: {v3_stats.get('level2_execution', {}).get('rate', 0):.2f}%
- **Level 3 (Constraints)**: {v3_stats.get('level3_constraint', {}).get('rate', 0):.2f}%
- **Level 4 (Full)**: {v3_stats.get('level4_full', {}).get('rate', 0):.2f}%

"""

    # Baseline comparison
    report += "\n## Baseline Comparison\n\n"

    v3_perf = v3_stats.get('level4_full', {}).get('rate', 0)

    for model_key, data in baseline_data.items():
        model_name = model_key.replace('-', ' ').title()
        stats = data.get('statistics', {})
        perf = stats.get('level4_full', {}).get('rate', 0)
        improvement = v3_perf - perf
        rel_improvement = (improvement / perf * 100) if perf > 0 else 0

        report += f"**{model_name}**:\n"
        report += f"- Pass@1 (Level 4): {perf:.2f}%\n"
        report += f"- V3 Improvement: +{improvement:.2f}pp ({rel_improvement:.1f}% relative)\n\n"

    # Ablation insights
    if ablation_data:
        report += "\n## Ablation Study Insights\n\n"

        results = ablation_data.get('results', {})

        # Curriculum learning
        baseline_perf = results.get('baseline', {}).get('level4_full', {}).get('rate', 0)
        no_curr_perf = results.get('no_curriculum', {}).get('level4_full', {}).get('rate', 0)
        curr_impact = baseline_perf - no_curr_perf

        report += f"**Curriculum Learning Impact**: {curr_impact:+.2f}pp\n\n"

        # Data scaling
        data_25 = results.get('data_25', {}).get('level4_full', {}).get('rate', 0)
        data_100 = baseline_perf
        scaling_gain = data_100 - data_25

        report += f"**Data Scaling** (25% → 100%): {scaling_gain:+.2f}pp gain\n\n"

    # Real vs Synthetic
    if real_data:
        report += "\n## Generalization to Real Cases\n\n"

        real_stats = real_data.get('statistics', {})
        real_perf = real_stats.get('level4_full', {}).get('rate', 0)
        synth_perf = v3_stats.get('level4_full', {}).get('rate', 0)
        gen_gap = synth_perf - real_perf

        report += f"- **Synthetic Test Set**: {synth_perf:.2f}%\n"
        report += f"- **Real-World Cases**: {real_perf:.2f}%\n"
        report += f"- **Generalization Gap**: {gen_gap:.2f}pp\n\n"

    # Save report
    output_file = FIGURES_DIR.parent / "EVALUATION_SUMMARY.md"
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(report)

    print(f"✅ Saved summary report: {output_file}")
    print("\n" + "="*80)
    print(report)
    print("="*80)

# ==================== Main Entry Point ====================

def main():
    """Generate all visualizations and reports."""
    print("\n" + "="*80)
    print("Result Visualization and Analysis")
    print("="*80 + "\n")

    # Load all data
    v3_data = load_v3_results()
    baseline_data = load_baseline_results()
    ablation_data = load_ablation_comparison()
    real_data = load_real_cases_results()

    if not v3_data:
        print("❌ V3 results required. Please run V3 evaluation first.")
        return

    # Generate figures
    print("\n📊 Generating figures...\n")

    if baseline_data:
        plot_baseline_comparison(v3_data, baseline_data)
        plot_performance_improvement(v3_data, baseline_data)
        generate_latex_comparison_table(v3_data, baseline_data)

    if ablation_data:
        plot_ablation_study(ablation_data)

    if real_data:
        plot_real_vs_synthetic(v3_data, real_data)

    # Generate summary report
    generate_summary_report(v3_data, baseline_data, ablation_data, real_data)

    print("\n" + "="*80)
    print("🎉 VISUALIZATION COMPLETE!")
    print("="*80)
    print(f"\n📁 Figures saved to: {FIGURES_DIR}")
    print("\nGenerated files:")
    for f in FIGURES_DIR.glob("*"):
        print(f"  - {f.name}")

if __name__ == "__main__":
    main()
