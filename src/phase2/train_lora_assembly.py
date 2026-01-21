"""
Phase 2.4: Two-Stage Curriculum Learning for Assembly Generation

Stage 1 (Warm-up): 70% Phase 1 (single parts) + 30% Phase 2 (assemblies), 1 epoch
Stage 2 (Focus): 100% Phase 2 (assemblies), 3 epochs

This prevents catastrophic forgetting while focusing on assembly generation.

Version: Updated for v3 support with command-line arguments and logging
"""

import torch
import os
import json
import argparse
import sys
import time
from datasets import load_dataset, concatenate_datasets
from transformers import (
    AutoTokenizer,
    AutoModelForCausalLM,
    TrainingArguments,
    Trainer,
    DataCollatorForSeq2Seq
)
from peft import LoraConfig, get_peft_model, TaskType, PeftModel

# Add parent directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))
from src.shared.logging_utils import TrainingLogger

# ==================== Configuration ====================

MODEL_PATH = r"models\deepseek-coder-6.7b-instruct"
PHASE1_DATA = r"data\phase1\train_dataset.jsonl"

# Version-specific paths (will be set by command-line args)
PHASE2_DATA_V2 = r"data\phase2\v2\train_dataset_assembly_v2.jsonl"
PHASE2_DATA_V3 = r"data\phase2\v3\train_dataset_assembly_v3.jsonl"

# Default to v2
PHASE2_DATA = PHASE2_DATA_V2
STAGE1_OUTPUT = "./checkpoints/phase2/v2/stage1_adapter"
STAGE2_OUTPUT = "./checkpoints/phase2/v2/final_adapter"

# LoRA Configuration (same as Phase 1)
LORA_CONFIG = LoraConfig(
    task_type=TaskType.CAUSAL_LM,
    target_modules=["q_proj", "k_proj", "v_proj", "o_proj"],
    inference_mode=False,
    r=16,
    lora_alpha=32,
    lora_dropout=0.1
)

# Training Configuration
TRAINING_CONFIG = {
    "per_device_train_batch_size": 4,
    "gradient_accumulation_steps": 4,
    "logging_steps": 10,
    "save_steps": 100,
    "learning_rate": 1e-4,
    "bf16": True,
    "dataloader_pin_memory": False,
    "remove_unused_columns": False,
    "optim": "adamw_torch",
    "gradient_checkpointing": False
}

# ==================== Data Processing ====================

def process_func(example, tokenizer, max_length=512):
    """
    Process a single example with label masking.
    Only computes loss on the output part, not the instruction.
    """
    instruction = example["instruction"]
    output = example["output"]

    # Construct prompt in exact training format
    user_prompt = f"<|user|>\n{instruction}\n<|assistant|>\n"
    full_text = user_prompt + output + tokenizer.eos_token

    # Tokenize user prompt and full text
    user_tokens = tokenizer(user_prompt, add_special_tokens=True)["input_ids"]
    full_tokens = tokenizer(full_text, add_special_tokens=True, max_length=max_length, truncation=True)["input_ids"]

    # Create labels: -100 for user prompt, actual tokens for output
    len_user = len(user_tokens)
    len_full = len(full_tokens)

    labels = [-100] * len_full
    if len_full > len_user:
        for i in range(len_user, len_full):
            labels[i] = full_tokens[i]

    return {
        "input_ids": full_tokens,
        "attention_mask": [1] * len_full,
        "labels": labels
    }

def load_and_mix_datasets(phase1_path, phase2_path, phase1_ratio=0.7, tokenizer=None):
    """
    Load and mix Phase 1 and Phase 2 datasets.

    Args:
        phase1_path: Path to Phase 1 data (single parts)
        phase2_path: Path to Phase 2 data (assemblies)
        phase1_ratio: Ratio of Phase 1 samples (default 0.7 for 70%)
        tokenizer: Tokenizer to use for processing

    Returns:
        Mixed dataset with specified ratio
    """
    # Load datasets
    phase1_data = load_dataset("json", data_files=phase1_path, split="train")
    phase2_data = load_dataset("json", data_files=phase2_path, split="train")

    # Calculate sample counts
    n_phase1 = len(phase1_data)
    n_phase2 = len(phase2_data)

    # Calculate target counts based on ratio
    total_target = n_phase1 + n_phase2
    target_phase1 = int(total_target * phase1_ratio)
    target_phase2 = total_target - target_phase1

    # Sample datasets
    if target_phase1 < n_phase1:
        phase1_sampled = phase1_data.shuffle(seed=42).select(range(target_phase1))
    else:
        phase1_sampled = phase1_data

    if target_phase2 < n_phase2:
        phase2_sampled = phase2_data.shuffle(seed=42).select(range(target_phase2))
    else:
        phase2_sampled = phase2_data

    # Concatenate and shuffle
    mixed_dataset = concatenate_datasets([phase1_sampled, phase2_sampled])
    mixed_dataset = mixed_dataset.shuffle(seed=42)

    print(f"\n=== Dataset Mixing ===")
    print(f"Phase 1: {len(phase1_sampled)} samples ({len(phase1_sampled)/len(mixed_dataset)*100:.1f}%)")
    print(f"Phase 2: {len(phase2_sampled)} samples ({len(phase2_sampled)/len(mixed_dataset)*100:.1f}%)")
    print(f"Total: {len(mixed_dataset)} samples")

    # Tokenize
    if tokenizer:
        mixed_dataset = mixed_dataset.map(
            lambda x: process_func(x, tokenizer),
            remove_columns=mixed_dataset.column_names
        )

    return mixed_dataset

def load_phase2_only(phase2_path, tokenizer=None):
    """Load Phase 2 data only for Stage 2 training."""
    phase2_data = load_dataset("json", data_files=phase2_path, split="train")

    print(f"\n=== Phase 2 Only ===")
    print(f"Assembly samples: {len(phase2_data)}")

    if tokenizer:
        phase2_data = phase2_data.map(
            lambda x: process_func(x, tokenizer),
            remove_columns=phase2_data.column_names
        )

    return phase2_data

# ==================== Training Functions ====================

def train_stage1():
    """
    Stage 1: Warm-up training with mixed data (70% Phase 1 + 30% Phase 2), 1 epoch
    """
    print("\n" + "="*80)
    print("STAGE 1: Warm-up Training (70% Single Parts + 30% Assemblies)")
    print("="*80 + "\n")

    # Load tokenizer
    tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH, trust_remote_code=True)
    tokenizer.pad_token = tokenizer.eos_token

    # Load and mix datasets
    mixed_dataset = load_and_mix_datasets(PHASE1_DATA, PHASE2_DATA, phase1_ratio=0.7, tokenizer=tokenizer)

    # Load base model
    print("\nLoading base model...")
    model = AutoModelForCausalLM.from_pretrained(
        MODEL_PATH,
        dtype=torch.bfloat16,
        device_map="auto",
        trust_remote_code=True
    )

    # Apply LoRA
    print("Applying LoRA configuration...")
    model = get_peft_model(model, LORA_CONFIG)
    model.train()

    # Print trainable parameters
    model.print_trainable_parameters()

    # Training arguments
    training_args = TrainingArguments(
        output_dir=STAGE1_OUTPUT,
        num_train_epochs=1,  # Stage 1: 1 epoch only
        save_on_each_node=True,
        **TRAINING_CONFIG
    )

    # Create trainer
    trainer = Trainer(
        model=model,
        args=training_args,
        train_dataset=mixed_dataset,
        data_collator=DataCollatorForSeq2Seq(tokenizer=tokenizer, padding=True),
    )

    # Train
    print("\nStarting Stage 1 training...")
    trainer.train()

    # Save adapter
    print(f"\nSaving Stage 1 adapter to {STAGE1_OUTPUT}")
    trainer.save_model(STAGE1_OUTPUT)
    tokenizer.save_pretrained(STAGE1_OUTPUT)

    print("\n✅ Stage 1 training complete!")
    return STAGE1_OUTPUT

def train_stage2(stage1_checkpoint):
    """
    Stage 2: Focus training on assemblies only (100% Phase 2), 3 epochs
    Continue from Stage 1 checkpoint.
    """
    print("\n" + "="*80)
    print("STAGE 2: Focus Training (100% Assemblies Only)")
    print("="*80 + "\n")

    # Load tokenizer
    tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH, trust_remote_code=True)
    tokenizer.pad_token = tokenizer.eos_token

    # Load Phase 2 data only
    phase2_dataset = load_phase2_only(PHASE2_DATA, tokenizer=tokenizer)

    # Load base model
    print(f"\nLoading base model from {MODEL_PATH}...")
    model = AutoModelForCausalLM.from_pretrained(
        MODEL_PATH,
        dtype=torch.bfloat16,
        device_map="auto",
        trust_remote_code=True
    )

    # Load Stage 1 adapter
    print(f"Loading Stage 1 adapter from {stage1_checkpoint}...")
    model = PeftModel.from_pretrained(
        model,
        stage1_checkpoint,
        is_trainable=True  # Critical: Set adapter to trainable mode
    )

    # Ensure model is in training mode
    model.train()

    # Enable gradient computation for adapter parameters
    for name, param in model.named_parameters():
        if "lora" in name.lower():
            param.requires_grad = True

    # Print trainable parameters
    model.print_trainable_parameters()

    # Training arguments
    training_args = TrainingArguments(
        output_dir=STAGE2_OUTPUT,
        num_train_epochs=3,  # Stage 2: 3 epochs
        save_on_each_node=True,
        **TRAINING_CONFIG
    )

    # Create trainer
    trainer = Trainer(
        model=model,
        args=training_args,
        train_dataset=phase2_dataset,
        data_collator=DataCollatorForSeq2Seq(tokenizer=tokenizer, padding=True),
    )

    # Train
    print("\nStarting Stage 2 training...")
    trainer.train()

    # Save final adapter
    print(f"\nSaving final adapter to {STAGE2_OUTPUT}")
    trainer.save_model(STAGE2_OUTPUT)
    tokenizer.save_pretrained(STAGE2_OUTPUT)

    print("\n✅ Stage 2 training complete!")
    return STAGE2_OUTPUT

# ==================== Main Execution ====================

def main():
    """
    Execute two-stage curriculum learning training.
    """
    print("\n" + "="*80)
    print("Text-to-CadQuery Phase 2.4: Two-Stage Assembly Training")
    print("="*80)

    # Check if model exists
    if not os.path.exists(MODEL_PATH):
        print(f"\n❌ Error: Base model not found at {MODEL_PATH}")
        print("Please download DeepSeek Coder 6.7B Instruct from HuggingFace first.")
        return

    # Check if data exists
    if not os.path.exists(PHASE1_DATA):
        print(f"\n❌ Error: Phase 1 data not found at {PHASE1_DATA}")
        return

    if not os.path.exists(PHASE2_DATA):
        print(f"\n❌ Error: Phase 2 data not found at {PHASE2_DATA}")
        return

    # Stage 1: Warm-up training
    stage1_checkpoint = train_stage1()

    # Stage 2: Focus training
    final_checkpoint = train_stage2(stage1_checkpoint)

    print("\n" + "="*80)
    print("🎉 TWO-STAGE TRAINING COMPLETE!")
    print("="*80)
    print(f"\nStage 1 checkpoint: {stage1_checkpoint}")
    print(f"Final checkpoint: {final_checkpoint}")
    print("\nYou can now run evaluate_assembly.py to test the model.")

if __name__ == "__main__":
    main()
