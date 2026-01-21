"""
Phase 2.4: Two-Stage Assembly Training with V3 Support

Wrapper script that adds version support and logging to train_lora_assembly.py
Supports both v2 and v3 datasets.

Usage:
    python src/phase2/train_lora_assembly_v3.py --version v3 --stage 1
    python src/phase2/train_lora_assembly_v3.py --version v3 --stage 2
    python src/phase2/train_lora_assembly_v3.py --version v3  # Both stages
"""

import argparse
import sys
import os
import time

# Update paths before importing training module
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

from src.shared.logging_utils import TrainingLogger


def main():
    parser = argparse.ArgumentParser(description="Train assembly generation model with version support")
    parser.add_argument('--version', type=str, choices=['v2', 'v3'], default='v3',
                       help='Dataset version to use (default: v3)')
    parser.add_argument('--stage', type=int, choices=[1, 2], default=None,
                       help='Train only specific stage (default: both stages)')
    parser.add_argument('--model', type=str, default='models/deepseek-coder-6.7b-instruct',
                       help='Path to base model')
    args = parser.parse_args()

    # Set version-specific paths
    if args.version == 'v3':
        phase2_data = r"data\phase2\v3\train_dataset_assembly_v3.jsonl"
        stage1_output = "./checkpoints/phase2/v3/stage1_adapter"
        stage2_output = "./checkpoints/phase2/v3/final_adapter"
    else:  # v2
        phase2_data = r"data\phase2\v2\train_dataset_assembly_v2.jsonl"
        stage1_output = "./checkpoints/phase2/v2/stage1_adapter"
        stage2_output = "./checkpoints/phase2/v2/final_adapter"

    phase1_data = r"data\phase1\train_dataset.jsonl"

    # Validate files exist
    if not os.path.exists(args.model):
        print(f"❌ Error: Base model not found at {args.model}")
        print("Please download DeepSeek Coder 6.7B Instruct first.")
        return

    if not os.path.exists(phase1_data):
        print(f"❌ Error: Phase 1 data not found at {phase1_data}")
        return

    if not os.path.exists(phase2_data):
        print(f"❌ Error: Phase 2 {args.version} data not found at {phase2_data}")
        return

    # Print configuration
    print("\n" + "="*80)
    print(f"Text-to-CadQuery Phase 2.4: Two-Stage Assembly Training ({args.version.upper()})")
    print("="*80)
    print(f"\nConfiguration:")
    print(f"  Version: {args.version}")
    print(f"  Model: {args.model}")
    print(f"  Phase 1 data: {phase1_data}")
    print(f"  Phase 2 data: {phase2_data}")
    print(f"  Stage 1 output: {stage1_output}")
    print(f"  Stage 2 output: {stage2_output}")
    if args.stage:
        print(f"  Training stage: {args.stage} only")
    else:
        print(f"  Training stages: Both (1 and 2)")
    print("="*80 + "\n")

    # Import training module (after path is set)
    import train_lora_assembly as training_module

    # Override module configuration
    training_module.PHASE2_DATA = phase2_data
    training_module.STAGE1_OUTPUT = stage1_output
    training_module.STAGE2_OUTPUT = stage2_output
    training_module.MODEL_PATH = args.model
    training_module.PHASE1_DATA = phase1_data

    # Create loggers
    if args.stage == 1 or args.stage is None:
        logger_s1 = TrainingLogger(phase="phase2", stage=f"stage1_{args.version}")
        logger_s1.log_config({
            "version": args.version,
            "stage": 1,
            "model": args.model,
            "phase1_data": phase1_data,
            "phase2_data": phase2_data,
            "curriculum": "70% Phase1 + 30% Phase2",
            "epochs": 1,
            "batch_size": 4,
            "gradient_accumulation": 4,
            "learning_rate": 1e-4,
            "lora_r": 16,
            "lora_alpha": 32
        })

    if args.stage == 2 or args.stage is None:
        logger_s2 = TrainingLogger(phase="phase2", stage=f"stage2_{args.version}")
        logger_s2.log_config({
            "version": args.version,
            "stage": 2,
            "model": args.model,
            "phase2_data": phase2_data,
            "curriculum": "100% Phase2",
            "epochs": 3,
            "batch_size": 4,
            "gradient_accumulation": 4,
            "learning_rate": 1e-4,
            "lora_r": 16,
            "lora_alpha": 32
        })

    # Training execution
    total_start = time.time()

    try:
        if args.stage == 1:
            # Stage 1 only
            logger_s1.info("Starting Stage 1 training...")
            stage1_start = time.time()
            stage1_checkpoint = training_module.train_stage1()
            stage1_time = time.time() - stage1_start
            logger_s1.log_completion(stage1_time, final_loss=0.0)  # Loss from trainer
            print(f"\n✅ Stage 1 complete: {stage1_checkpoint}")

        elif args.stage == 2:
            # Stage 2 only (load from existing stage 1)
            if not os.path.exists(stage1_output):
                print(f"❌ Error: Stage 1 checkpoint not found at {stage1_output}")
                print("Please run Stage 1 first or train both stages together.")
                return

            logger_s2.info("Starting Stage 2 training...")
            stage2_start = time.time()
            final_checkpoint = training_module.train_stage2(stage1_output)
            stage2_time = time.time() - stage2_start
            logger_s2.log_completion(stage2_time, final_loss=0.0)
            print(f"\n✅ Stage 2 complete: {final_checkpoint}")

        else:
            # Both stages
            # Stage 1
            logger_s1.info("Starting Stage 1 training...")
            stage1_start = time.time()
            stage1_checkpoint = training_module.train_stage1()
            stage1_time = time.time() - stage1_start
            logger_s1.log_completion(stage1_time, final_loss=0.0)

            # Stage 2
            logger_s2.info("Starting Stage 2 training...")
            stage2_start = time.time()
            final_checkpoint = training_module.train_stage2(stage1_checkpoint)
            stage2_time = time.time() - stage2_start
            logger_s2.log_completion(stage2_time, final_loss=0.0)

            total_time = time.time() - total_start
            print("\n" + "="*80)
            print("🎉 TWO-STAGE TRAINING COMPLETE!")
            print("="*80)
            print(f"\nStage 1 checkpoint: {stage1_checkpoint}")
            print(f"Final checkpoint: {final_checkpoint}")
            print(f"Total training time: {total_time/3600:.2f} hours")
            print(f"\nLogs saved to:")
            print(f"  {logger_s1.log_file}")
            print(f"  {logger_s2.log_file}")
            print("\nYou can now run evaluate_assembly.py to test the model.")

    except KeyboardInterrupt:
        print("\n\n⚠️  Training interrupted by user")
        return
    except Exception as e:
        print(f"\n\n❌ Training failed with error: {e}")
        import traceback
        traceback.print_exc()
        return


if __name__ == "__main__":
    main()
