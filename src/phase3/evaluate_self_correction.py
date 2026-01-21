"""
Evaluation Script for Phase 3 Self-Correction Pipeline

This script evaluates the self-correction pipeline on the test dataset,
measuring Pass@1, Pass@2, and Pass@3 metrics.

Target:
- Pass@1: 90.5% (baseline from Phase 2)
- Pass@2: >94%
- Pass@3: >95%
- Average attempts: <1.2
"""

import json
import sys
import time
from pathlib import Path
from typing import Dict, List, Any, Optional
from datetime import datetime

sys.path.append("F:/Text-to-CadQuery")
from src.phase3.self_correction_pipeline import SelfCorrectionPipeline, PipelineResult
from tqdm import tqdm


def load_test_dataset(dataset_path: str, limit: Optional[int] = None) -> List[Dict[str, str]]:
    """Load test dataset from JSONL file."""
    samples = []
    with open(dataset_path, 'r', encoding='utf-8') as f:
        for i, line in enumerate(f):
            if limit and i >= limit:
                break
            data = json.loads(line)
            samples.append({
                "id": i,
                "prompt": data["instruction"],
                "expected_output": data.get("output", "")
            })
    return samples


def evaluate_pipeline(
    pipeline: SelfCorrectionPipeline,
    test_samples: List[Dict[str, str]],
    max_attempts: int = 3,
    output_dir: str = "evaluation_results/phase3",
    verbose: bool = True
) -> Dict[str, Any]:
    """
    Evaluate self-correction pipeline on test samples.

    Args:
        pipeline: Initialized pipeline
        test_samples: List of test samples
        max_attempts: Maximum correction attempts
        output_dir: Directory to save results
        verbose: Print progress

    Returns:
        Dictionary with evaluation metrics
    """
    # Create output directory
    Path(output_dir).mkdir(parents=True, exist_ok=True)

    # Timestamp for this evaluation
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    # Results storage
    all_results = []
    pass_at_k = {1: 0, 2: 0, 3: 0}  # Count successes at each attempt
    total_attempts = []
    success_times = []

    # Run evaluation
    print(f"\n{'='*80}")
    print(f"Evaluating Self-Correction Pipeline")
    print(f"{'='*80}")
    print(f"  Test samples: {len(test_samples)}")
    print(f"  Max attempts: {max_attempts}")
    print(f"  Output: {output_dir}")
    print('='*80)

    start_time = time.time()

    for sample in tqdm(test_samples, desc="Evaluating", disable=not verbose):
        # Run pipeline
        result = pipeline.generate_with_correction(
            prompt=sample["prompt"],
            max_attempts=max_attempts,
            verbose=False
        )

        # Record result
        all_results.append({
            "sample_id": sample["id"],
            "prompt": sample["prompt"],
            "result": result.to_dict()
        })

        # Update metrics
        if result.success:
            # Update Pass@k counters
            for k in range(result.num_attempts, max_attempts + 1):
                pass_at_k[k] += 1
            total_attempts.append(result.num_attempts)
            success_times.append(result.total_time)
        else:
            total_attempts.append(max_attempts)  # Failed after max attempts

    total_time = time.time() - start_time

    # Calculate metrics
    total_samples = len(test_samples)
    metrics = {
        "timestamp": timestamp,
        "total_samples": total_samples,
        "max_attempts": max_attempts,
        "pass_at_1": {
            "count": pass_at_k[1],
            "rate": pass_at_k[1] / total_samples * 100
        },
        "pass_at_2": {
            "count": pass_at_k[2],
            "rate": pass_at_k[2] / total_samples * 100
        },
        "pass_at_3": {
            "count": pass_at_k[3],
            "rate": pass_at_k[3] / total_samples * 100
        },
        "average_attempts": sum(total_attempts) / len(total_attempts),
        "average_success_time": sum(success_times) / len(success_times) if success_times else 0,
        "total_evaluation_time": total_time
    }

    # Calculate improvement metrics
    phase2_pass1 = 90.5  # Baseline from Phase 2
    improvement = {
        "pass1_to_pass2_gain": metrics["pass_at_2"]["rate"] - metrics["pass_at_1"]["rate"],
        "pass1_to_pass3_gain": metrics["pass_at_3"]["rate"] - metrics["pass_at_1"]["rate"],
        "pass2_to_pass3_gain": metrics["pass_at_3"]["rate"] - metrics["pass_at_2"]["rate"],
        "vs_phase2_baseline": metrics["pass_at_3"]["rate"] - phase2_pass1
    }
    metrics["improvement"] = improvement

    # Identify failed samples for analysis
    failed_samples = [
        {
            "sample_id": r["sample_id"],
            "prompt": r["prompt"],
            "attempts": r["result"]["num_attempts"],
            "final_errors": r["result"]["attempts"][-1]["validation"]["errors"]
        }
        for r in all_results
        if not r["result"]["success"]
    ]

    # Print summary
    print(f"\n{'='*80}")
    print("Evaluation Complete")
    print('='*80)
    print(f"  Total samples: {total_samples}")
    print(f"  Total time: {total_time/60:.1f} minutes")
    print(f"  Avg time/sample: {total_time/total_samples:.2f}s")
    print()
    print("Performance Metrics:")
    print(f"  Pass@1: {metrics['pass_at_1']['count']}/{total_samples} ({metrics['pass_at_1']['rate']:.2f}%)")
    print(f"  Pass@2: {metrics['pass_at_2']['count']}/{total_samples} ({metrics['pass_at_2']['rate']:.2f}%)")
    print(f"  Pass@3: {metrics['pass_at_3']['count']}/{total_samples} ({metrics['pass_at_3']['rate']:.2f}%)")
    print()
    print("Improvement Analysis:")
    print(f"  Pass@1 → Pass@2: +{improvement['pass1_to_pass2_gain']:.2f}%")
    print(f"  Pass@1 → Pass@3: +{improvement['pass1_to_pass3_gain']:.2f}%")
    print(f"  Pass@2 → Pass@3: +{improvement['pass2_to_pass3_gain']:.2f}%")
    print()
    print("Efficiency:")
    print(f"  Average attempts: {metrics['average_attempts']:.2f}")
    print(f"  Average time (success): {metrics['average_success_time']:.2f}s")
    print()
    print("Target Achievement:")
    print(f"  Pass@3 >95%: {'✅' if metrics['pass_at_3']['rate'] >= 95 else '❌'} ({metrics['pass_at_3']['rate']:.2f}%)")
    print(f"  Avg attempts <1.2: {'✅' if metrics['average_attempts'] < 1.2 else '❌'} ({metrics['average_attempts']:.2f})")
    print('='*80)

    # Save results
    results_file = f"{output_dir}/evaluation_{timestamp}.json"
    with open(results_file, 'w', encoding='utf-8') as f:
        json.dump({
            "metrics": metrics,
            "samples": all_results
        }, f, indent=2, ensure_ascii=False)
    print(f"\nDetailed results saved to: {results_file}")

    # Save failures
    if failed_samples:
        failures_file = f"{output_dir}/failures_{timestamp}.json"
        with open(failures_file, 'w', encoding='utf-8') as f:
            json.dump(failed_samples, f, indent=2, ensure_ascii=False)
        print(f"Failed samples saved to: {failures_file}")
        print(f"  Total failures: {len(failed_samples)}/{total_samples}")

    return metrics


def main():
    """Main evaluation script."""
    import argparse

    parser = argparse.ArgumentParser(description="Evaluate Phase 3 Self-Correction Pipeline")
    parser.add_argument(
        "--dataset",
        type=str,
        default="F:/Text-to-CadQuery/data/phase2/v3/mini_dataset_assembly_v3.jsonl",
        help="Path to test dataset"
    )
    parser.add_argument(
        "--base-model",
        type=str,
        default="F:/Text-to-CadQuery/models/deepseek-coder-6.7b-instruct",
        help="Path to base model"
    )
    parser.add_argument(
        "--adapter",
        type=str,
        default="F:/Text-to-CadQuery/checkpoints/phase2/v3/final_adapter",
        help="Path to LoRA adapter"
    )
    parser.add_argument(
        "--max-attempts",
        type=int,
        default=3,
        help="Maximum correction attempts"
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Limit number of samples (for testing)"
    )
    parser.add_argument(
        "--output",
        type=str,
        default="evaluation_results/phase3",
        help="Output directory"
    )

    args = parser.parse_args()

    # Load test dataset
    print(f"Loading test dataset from {args.dataset}...")
    test_samples = load_test_dataset(args.dataset, limit=args.limit)
    print(f"Loaded {len(test_samples)} samples")

    # Initialize pipeline
    print("\nInitializing self-correction pipeline...")
    pipeline = SelfCorrectionPipeline(
        base_model_path=args.base_model,
        adapter_path=args.adapter
    )

    # Run evaluation
    metrics = evaluate_pipeline(
        pipeline=pipeline,
        test_samples=test_samples,
        max_attempts=args.max_attempts,
        output_dir=args.output
    )

    # Return exit code based on success
    if metrics["pass_at_3"]["rate"] >= 95 and metrics["average_attempts"] < 1.2:
        print("\n✅ All targets achieved!")
        return 0
    else:
        print("\n⚠️ Some targets not met. See results above.")
        return 1


if __name__ == "__main__":
    import sys
    sys.exit(main())
