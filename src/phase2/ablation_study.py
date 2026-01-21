"""
P0.2: Ablation Study for Assembly Generation

Tests the effectiveness of different design choices:
1. Curriculum Learning: Phase1+Phase2 vs Phase2-only
2. Data Scale: 25%, 50%, 75%, 100% of training data
3. Training Stages: Single-stage vs Two-stage

Created: 2026-01-20
Author: Text-to-CadQuery Project
"""

import os
import json
import subprocess
import shutil
from datetime import datetime
from pathlib import Path

# ==================== Configuration ====================

PROJECT_ROOT = Path(r"E:\Text-to-CadQuery")
DATA_DIR = PROJECT_ROOT / "data" / "phase2" / "v3"
CHECKPOINT_DIR = PROJECT_ROOT / "checkpoints" / "phase2" / "ablation"
RESULTS_DIR = PROJECT_ROOT / "evaluation_results" / "ablation"

# Ensure directories exist
CHECKPOINT_DIR.mkdir(parents=True, exist_ok=True)
RESULTS_DIR.mkdir(parents=True, exist_ok=True)

# ==================== Ablation Configurations ====================

ABLATION_CONFIGS = {
    # Baseline: Our full approach (V3)
    "baseline": {
        "name": "Baseline (Full V3)",
        "description": "Two-stage training with curriculum learning",
        "stage1_ratio": 0.7,  # 70% Phase1 + 30% Phase2
        "stage1_epochs": 1,
        "stage2_ratio": 1.0,  # 100% Phase2
        "stage2_epochs": 3,
        "data_scale": 1.0,
    },

    # Ablation 1: No curriculum learning (Phase2 only)
    "no_curriculum": {
        "name": "No Curriculum Learning",
        "description": "Train directly on Phase2 data only",
        "stage1_ratio": 0.0,  # Skip Phase1
        "stage1_epochs": 0,
        "stage2_ratio": 1.0,
        "stage2_epochs": 4,  # Compensate with more epochs
        "data_scale": 1.0,
    },

    # Ablation 2: Different curriculum ratio (50-50)
    "curriculum_50_50": {
        "name": "Curriculum 50-50",
        "description": "Stage1: 50% Phase1 + 50% Phase2",
        "stage1_ratio": 0.5,
        "stage1_epochs": 1,
        "stage2_ratio": 1.0,
        "stage2_epochs": 3,
        "data_scale": 1.0,
    },

    # Ablation 3: Single-stage training
    "single_stage": {
        "name": "Single-stage Training",
        "description": "One-stage training with mixed data",
        "stage1_ratio": 0.7,
        "stage1_epochs": 4,  # All in stage1
        "stage2_ratio": 0.0,  # No stage2
        "stage2_epochs": 0,
        "data_scale": 1.0,
    },

    # Ablation 4: 25% data
    "data_25": {
        "name": "25% Training Data",
        "description": "Test with reduced data (500 samples)",
        "stage1_ratio": 0.7,
        "stage1_epochs": 1,
        "stage2_ratio": 1.0,
        "stage2_epochs": 3,
        "data_scale": 0.25,
    },

    # Ablation 5: 50% data
    "data_50": {
        "name": "50% Training Data",
        "description": "Test with reduced data (1000 samples)",
        "stage1_ratio": 0.7,
        "stage1_epochs": 1,
        "stage2_ratio": 1.0,
        "stage2_epochs": 3,
        "data_scale": 0.50,
    },

    # Ablation 6: 75% data
    "data_75": {
        "name": "75% Training Data",
        "description": "Test with reduced data (1500 samples)",
        "stage1_ratio": 0.7,
        "stage1_epochs": 1,
        "stage2_ratio": 1.0,
        "stage2_epochs": 3,
        "data_scale": 0.75,
    },
}

# ==================== Data Preparation ====================

def create_ablation_dataset(config_key: str, config: dict):
    """
    Create training dataset for ablation study based on config.

    Args:
        config_key: Configuration identifier
        config: Configuration dictionary
    """
    print(f"\n{'='*80}")
    print(f"Creating dataset for: {config['name']}")
    print(f"{'='*80}")

    # Load full datasets
    phase1_data = DATA_DIR.parent.parent / "phase1" / "train_dataset.jsonl"
    phase2_data = DATA_DIR / "train_dataset_assembly_v3.jsonl"

    # Read data
    with open(phase1_data, 'r', encoding='utf-8') as f:
        phase1_samples = [json.loads(line) for line in f]

    with open(phase2_data, 'r', encoding='utf-8') as f:
        phase2_samples = [json.loads(line) for line in f]

    print(f"  Phase1 samples: {len(phase1_samples)}")
    print(f"  Phase2 samples: {len(phase2_samples)}")

    # Apply data scale
    scale = config['data_scale']
    if scale < 1.0:
        phase2_count = int(len(phase2_samples) * scale)
        phase2_samples = phase2_samples[:phase2_count]
        print(f"  Scaled Phase2 to: {len(phase2_samples)} ({scale*100}%)")

    # Create ablation data directory
    ablation_data_dir = DATA_DIR / "ablation" / config_key
    ablation_data_dir.mkdir(parents=True, exist_ok=True)

    # Stage 1 dataset (if applicable)
    if config['stage1_epochs'] > 0 and config['stage1_ratio'] > 0:
        stage1_ratio = config['stage1_ratio']
        phase1_count = int(len(phase1_samples) * stage1_ratio)
        phase2_count = int(len(phase2_samples) * (1 - stage1_ratio))

        stage1_data = phase1_samples[:phase1_count] + phase2_samples[:phase2_count]

        stage1_file = ablation_data_dir / "stage1_train.jsonl"
        with open(stage1_file, 'w', encoding='utf-8') as f:
            for sample in stage1_data:
                f.write(json.dumps(sample, ensure_ascii=False) + '\n')

        print(f"  Stage1 dataset: {len(stage1_data)} samples")
        print(f"    - Phase1: {phase1_count}")
        print(f"    - Phase2: {phase2_count}")
        print(f"    - Saved to: {stage1_file.relative_to(PROJECT_ROOT)}")

    # Stage 2 dataset (if applicable)
    if config['stage2_epochs'] > 0 and config['stage2_ratio'] > 0:
        stage2_data = phase2_samples  # All Phase2 data

        stage2_file = ablation_data_dir / "stage2_train.jsonl"
        with open(stage2_file, 'w', encoding='utf-8') as f:
            for sample in stage2_data:
                f.write(json.dumps(sample, ensure_ascii=False) + '\n')

        print(f"  Stage2 dataset: {len(stage2_data)} samples (100% Phase2)")
        print(f"    - Saved to: {stage2_file.relative_to(PROJECT_ROOT)}")

    print("✅ Dataset creation complete")
    return ablation_data_dir

# ==================== Training Functions ====================

def create_training_script(config_key: str, config: dict, ablation_data_dir: Path):
    """
    Create custom training script for ablation configuration.

    Args:
        config_key: Configuration identifier
        config: Configuration dictionary
        ablation_data_dir: Path to ablation data directory

    Returns:
        Path to training script
    """
    script_content = f'''"""
Ablation Study Training Script: {config['name']}
Generated: {datetime.now().isoformat()}
Config: {config_key}
"""

import os
import sys
sys.path.append(r"{PROJECT_ROOT / 'src' / 'phase2'}")

from train_lora_assembly import train_stage

# Configuration
BASE_MODEL = r"{PROJECT_ROOT / 'models' / 'deepseek-coder-6.7b-instruct'}"
OUTPUT_DIR = r"{CHECKPOINT_DIR / config_key}"

# Stage 1 Training
if {config['stage1_epochs']} > 0:
    print("="*80)
    print("Stage 1: Curriculum Learning")
    print("="*80)

    train_stage(
        base_model_path=BASE_MODEL,
        train_data_path=r"{ablation_data_dir / 'stage1_train.jsonl'}",
        output_dir=OUTPUT_DIR + "_stage1",
        num_epochs={config['stage1_epochs']},
        stage_name="Stage1"
    )

    # Use stage1 output as base for stage2
    BASE_MODEL = OUTPUT_DIR + "_stage1"

# Stage 2 Training
if {config['stage2_epochs']} > 0:
    print("="*80)
    print("Stage 2: Assembly Focus")
    print("="*80)

    train_stage(
        base_model_path=BASE_MODEL,
        train_data_path=r"{ablation_data_dir / 'stage2_train.jsonl'}",
        output_dir=OUTPUT_DIR + "_final",
        num_epochs={config['stage2_epochs']},
        stage_name="Stage2"
    )
else:
    # If no stage2, rename stage1 to final
    import shutil
    if os.path.exists(OUTPUT_DIR + "_stage1"):
        shutil.move(OUTPUT_DIR + "_stage1", OUTPUT_DIR + "_final")

print("✅ Training complete!")
print(f"Final model: {{OUTPUT_DIR}}_final")
'''

    script_file = CHECKPOINT_DIR / f"train_{config_key}.py"
    with open(script_file, 'w', encoding='utf-8') as f:
        f.write(script_content)

    print(f"  Training script: {script_file.relative_to(PROJECT_ROOT)}")
    return script_file

def run_ablation_training(config_key: str, config: dict, dry_run: bool = False):
    """
    Run training for a specific ablation configuration.

    Args:
        config_key: Configuration identifier
        config: Configuration dictionary
        dry_run: If True, only create scripts without training
    """
    print(f"\n{'='*80}")
    print(f"Ablation Study: {config['name']}")
    print(f"{'='*80}")
    print(f"Description: {config['description']}")
    print(f"Config: {json.dumps(config, indent=2)}")

    # Step 1: Create dataset
    ablation_data_dir = create_ablation_dataset(config_key, config)

    # Step 2: Create training script
    script_file = create_training_script(config_key, config, ablation_data_dir)

    if dry_run:
        print("\n⚠️  DRY RUN: Skipping actual training")
        return

    # Step 3: Run training
    print(f"\n{'='*80}")
    print("Starting Training")
    print(f"{'='*80}")

    try:
        subprocess.run(
            ["python", str(script_file)],
            check=True,
            cwd=PROJECT_ROOT
        )
        print("✅ Training completed successfully")
    except subprocess.CalledProcessError as e:
        print(f"❌ Training failed: {e}")
        raise

# ==================== Evaluation Functions ====================

def evaluate_ablation(config_key: str, config: dict):
    """
    Evaluate trained ablation model.

    Args:
        config_key: Configuration identifier
        config: Configuration dictionary

    Returns:
        Evaluation statistics
    """
    print(f"\n{'='*80}")
    print(f"Evaluating: {config['name']}")
    print(f"{'='*80}")

    checkpoint_path = CHECKPOINT_DIR / f"{config_key}_final"

    if not checkpoint_path.exists():
        print(f"❌ Checkpoint not found: {checkpoint_path}")
        return None

    # Create temporary evaluation script
    eval_script = f'''
import sys
sys.path.append(r"{PROJECT_ROOT / 'src' / 'phase2'}")

from evaluate_assembly import load_model_and_tokenizer, run_evaluation, compute_statistics
import json

# Load model
model, tokenizer = load_model_and_tokenizer(
    r"{PROJECT_ROOT / 'models' / 'deepseek-coder-6.7b-instruct'}",
    r"{checkpoint_path}"
)

# Load test data
test_data = []
with open(r"{DATA_DIR / 'test_dataset_assembly_v3.jsonl'}", 'r', encoding='utf-8') as f:
    for line in f:
        test_data.append(json.loads(line))

# Run evaluation
results = run_evaluation(model, tokenizer, test_data, max_samples=100)
stats = compute_statistics(results)

# Save results
output_file = r"{RESULTS_DIR / f'{config_key}_results.json'}"
with open(output_file, 'w', encoding='utf-8') as f:
    json.dump(stats, f, indent=2)

print(f"✅ Results saved: {{output_file}}")
print(f"Pass@1 (Level4): {{stats['level4_full']['rate']:.2f}}%")
'''

    eval_script_file = CHECKPOINT_DIR / f"eval_{config_key}.py"
    with open(eval_script_file, 'w', encoding='utf-8') as f:
        f.write(eval_script)

    try:
        subprocess.run(
            ["python", str(eval_script_file)],
            check=True,
            cwd=PROJECT_ROOT
        )

        # Load and return results
        results_file = RESULTS_DIR / f"{config_key}_results.json"
        with open(results_file, 'r', encoding='utf-8') as f:
            return json.load(f)

    except subprocess.CalledProcessError as e:
        print(f"❌ Evaluation failed: {e}")
        return None

# ==================== Comparison & Visualization ====================

def compare_ablations(results_dict: dict):
    """
    Compare results from multiple ablation configurations.

    Args:
        results_dict: Dictionary mapping config_key to evaluation stats
    """
    print(f"\n{'='*80}")
    print("ABLATION STUDY COMPARISON")
    print(f"{'='*80}\n")

    # Table header
    print(f"{'Configuration':<30} {'Level1':<12} {'Level2':<12} {'Level3':<12} {'Level4':<12} {'Delta':<10}")
    print("-" * 100)

    # Baseline performance
    baseline_perf = results_dict.get('baseline', {}).get('level4_full', {}).get('rate', 0)

    # Print each configuration
    for config_key in ABLATION_CONFIGS.keys():
        if config_key not in results_dict:
            continue

        stats = results_dict[config_key]
        config = ABLATION_CONFIGS[config_key]

        l1 = stats['level1_syntax']['rate']
        l2 = stats['level2_execution']['rate']
        l3 = stats['level3_constraint']['rate']
        l4 = stats['level4_full']['rate']
        delta = l4 - baseline_perf if config_key != 'baseline' else 0.0

        delta_str = f"{delta:+.1f}%" if config_key != 'baseline' else "baseline"

        print(f"{config['name']:<30} {l1:<12.2f}% {l2:<12.2f}% {l3:<12.2f}% {l4:<12.2f}% {delta_str:<10}")

    print("-" * 100)

    # Summary insights
    print("\n📊 Key Insights:")

    # Check if curriculum learning helps
    if 'no_curriculum' in results_dict:
        curr_delta = results_dict['baseline']['level4_full']['rate'] - results_dict['no_curriculum']['level4_full']['rate']
        print(f"  • Curriculum Learning Impact: {curr_delta:+.1f}pp")

    # Check data scale impact
    data_configs = ['data_25', 'data_50', 'data_75', 'baseline']
    if all(k in results_dict for k in data_configs):
        print(f"  • Data Scaling Curve:")
        for k in data_configs:
            scale = ABLATION_CONFIGS[k]['data_scale']
            perf = results_dict[k]['level4_full']['rate']
            print(f"    - {int(scale*100):3d}% data → {perf:.1f}% Pass@1")

# ==================== Main Entry Point ====================

def main():
    """Main ablation study pipeline."""
    print("\n" + "="*80)
    print("Text-to-CadQuery P0.2: Ablation Study")
    print("="*80)

    import argparse
    parser = argparse.ArgumentParser(description="Run ablation studies")
    parser.add_argument('--configs', nargs='+', default=list(ABLATION_CONFIGS.keys()),
                       help='Configurations to run')
    parser.add_argument('--dry-run', action='store_true',
                       help='Create scripts only, do not train')
    parser.add_argument('--eval-only', action='store_true',
                       help='Only run evaluation (skip training)')

    args = parser.parse_args()

    results = {}

    for config_key in args.configs:
        if config_key not in ABLATION_CONFIGS:
            print(f"⚠️  Unknown config: {config_key}")
            continue

        config = ABLATION_CONFIGS[config_key]

        # Training
        if not args.eval_only:
            run_ablation_training(config_key, config, dry_run=args.dry_run)

        # Evaluation
        if not args.dry_run:
            stats = evaluate_ablation(config_key, config)
            if stats:
                results[config_key] = stats

    # Comparison
    if results:
        compare_ablations(results)

        # Save comparison
        comparison_file = RESULTS_DIR / f"ablation_comparison_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(comparison_file, 'w', encoding='utf-8') as f:
            json.dump({
                'timestamp': datetime.now().isoformat(),
                'configs': {k: ABLATION_CONFIGS[k] for k in results.keys()},
                'results': results
            }, f, indent=2)

        print(f"\n✅ Comparison saved: {comparison_file.relative_to(PROJECT_ROOT)}")

    print("\n" + "="*80)
    print("🎉 ABLATION STUDY COMPLETE!")
    print("="*80)

if __name__ == "__main__":
    main()
