"""
Run Stage 2 training only (assuming Stage 1 is already complete)
"""

import sys
import os
import io

# Fix Windows encoding issues
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

# Add src to path
sys.path.insert(0, os.path.dirname(__file__))

from src.phase2.train_lora_assembly import train_stage2, STAGE1_OUTPUT

if __name__ == "__main__":
    print("\n" + "="*80)
    print("Text-to-CadQuery Phase 2.4: Stage 2 Training Only")
    print("="*80)

    # Check if Stage 1 checkpoint exists
    if not os.path.exists(STAGE1_OUTPUT):
        print(f"\n❌ Error: Stage 1 checkpoint not found at {STAGE1_OUTPUT}")
        print("Please run Stage 1 training first or check the path.")
        sys.exit(1)

    print(f"\nOK Found Stage 1 checkpoint at {STAGE1_OUTPUT}")
    print("\nStarting Stage 2 training...")

    # Run Stage 2 only
    final_checkpoint = train_stage2(STAGE1_OUTPUT)

    print("\n" + "="*80)
    print("🎉 STAGE 2 TRAINING COMPLETE!")
    print("="*80)
    print(f"\nFinal checkpoint: {final_checkpoint}")
    print("\nYou can now run evaluate_assembly.py to test the model.")
