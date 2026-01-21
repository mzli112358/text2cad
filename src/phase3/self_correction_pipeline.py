"""
Self-Correction Pipeline for Assembly Generation (Phase 3)

This module implements the complete self-correction loop:
1. Generate initial JSON
2. Validate output
3. If errors found, apply correction
4. Repeat up to max_attempts (default: 3)

Goal: Improve Pass@1 (90.5%) to Pass@3 (>95%) with average <1.2 attempts.
"""

import json
import sys
import time
from typing import Optional, Dict, Any, List, Tuple
from dataclasses import dataclass, asdict
import torch

sys.path.append("F:/Text-to-CadQuery")
from src.phase3.validation_agent import ValidationAgent, ValidationResult, ValidationError_Custom
from src.phase3.correction_agent import CorrectionAgent, CorrectionAttempt
from transformers import AutoTokenizer, AutoModelForCausalLM
from peft import PeftModel


@dataclass
class GenerationAttempt:
    """Record of a single generation attempt."""
    attempt_number: int
    generated_json: str
    validation_result: ValidationResult
    timestamp: float
    is_corrected: bool = False  # Whether this was a correction or initial generation


@dataclass
class PipelineResult:
    """Complete result of self-correction pipeline."""
    prompt: str
    final_json: Optional[str]
    success: bool
    num_attempts: int
    attempts: List[GenerationAttempt]
    total_time: float

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "prompt": self.prompt,
            "final_json": self.final_json,
            "success": self.success,
            "num_attempts": self.num_attempts,
            "total_time": self.total_time,
            "attempts": [
                {
                    "attempt_number": att.attempt_number,
                    "generated_json": att.generated_json[:200] + "..." if len(att.generated_json) > 200 else att.generated_json,
                    "is_corrected": att.is_corrected,
                    "validation": {
                        "level1": att.validation_result.level1_syntax,
                        "level2": att.validation_result.level2_schema,
                        "level3": att.validation_result.level3_execution,
                        "level4": att.validation_result.level4_geometric,
                        "errors": [{"level": err.level.name, "message": err.message}
                                  for err in att.validation_result.errors]
                    }
                }
                for att in self.attempts
            ]
        }


class SelfCorrectionPipeline:
    """
    Complete self-correction pipeline.

    Usage:
        pipeline = SelfCorrectionPipeline(
            base_model_path="models/deepseek-coder-6.7b-instruct",
            adapter_path="checkpoints/phase2/v3/final_adapter"
        )

        result = pipeline.generate_with_correction(
            prompt="Generate shaft-hub assembly: 30mm diameter, 100mm long",
            max_attempts=3
        )

        if result.success:
            print(f"Success in {result.num_attempts} attempts!")
    """

    def __init__(
        self,
        base_model_path: str,
        adapter_path: Optional[str] = None,
        device: str = "auto",
        enable_geometric_validation: bool = False
    ):
        """
        Initialize pipeline with model and agents.

        Args:
            base_model_path: Path to base model
            adapter_path: Path to LoRA adapter
            device: Device for inference
            enable_geometric_validation: Enable Level 4 validation (slower)
        """
        self.base_model_path = base_model_path
        self.adapter_path = adapter_path
        self.device = device

        # Initialize agents
        print("[Pipeline] Initializing validation agent...")
        self.validator = ValidationAgent(
            enable_geometric_validation=enable_geometric_validation
        )

        print("[Pipeline] Initializing correction agent...")
        self.corrector = CorrectionAgent(
            base_model_path=base_model_path,
            adapter_path=adapter_path,
            device=device
        )

        # Load generation model
        print("[Pipeline] Loading generation model...")
        self._load_generation_model()

        print("[Pipeline] Pipeline ready!")

    def _load_generation_model(self):
        """Load model for initial generation."""
        self.tokenizer = AutoTokenizer.from_pretrained(
            self.base_model_path,
            trust_remote_code=True
        )
        self.tokenizer.pad_token = self.tokenizer.eos_token

        # Load base model
        base_model = AutoModelForCausalLM.from_pretrained(
            self.base_model_path,
            torch_dtype=torch.bfloat16,
            device_map=self.device,
            trust_remote_code=True
        )

        # Load adapter if provided
        if self.adapter_path:
            print(f"[Pipeline] Loading adapter from {self.adapter_path}")
            self.model = PeftModel.from_pretrained(base_model, self.adapter_path)
        else:
            self.model = base_model

        self.model.eval()

    def _generate_initial(self, prompt: str) -> str:
        """Generate initial JSON from prompt."""
        # Format prompt
        formatted_prompt = f"<|user|>\n{prompt}\n<|assistant|>\n"

        # Tokenize
        inputs = self.tokenizer(
            formatted_prompt,
            return_tensors="pt",
            padding=True,
            truncation=True,
            max_length=512
        ).to(self.model.device)

        # Generate
        with torch.no_grad():
            outputs = self.model.generate(
                **inputs,
                max_new_tokens=1024,
                do_sample=False,  # Greedy decoding
                pad_token_id=self.tokenizer.pad_token_id,
                eos_token_id=self.tokenizer.eos_token_id
            )

        # Decode
        generated_text = self.tokenizer.decode(
            outputs[0][inputs['input_ids'].shape[1]:],
            skip_special_tokens=True
        )

        return generated_text.strip()

    def generate_with_correction(
        self,
        prompt: str,
        max_attempts: int = 3,
        verbose: bool = True
    ) -> PipelineResult:
        """
        Generate assembly JSON with self-correction loop.

        Args:
            prompt: User prompt (e.g., "Generate shaft-hub assembly")
            max_attempts: Maximum number of attempts (including corrections)
            verbose: Print progress messages

        Returns:
            PipelineResult with success status and all attempts
        """
        start_time = time.time()
        attempts = []

        # Attempt 1: Initial generation
        if verbose:
            print(f"\n[Attempt 1/{max_attempts}] Generating initial JSON...")

        current_json = self._generate_initial(prompt)
        validation = self.validator.validate_all(current_json)

        attempts.append(GenerationAttempt(
            attempt_number=1,
            generated_json=current_json,
            validation_result=validation,
            timestamp=time.time() - start_time,
            is_corrected=False
        ))

        if validation.is_valid:
            if verbose:
                print(f"[Attempt 1/{max_attempts}] ✅ Success on first attempt!")

            return PipelineResult(
                prompt=prompt,
                final_json=current_json,
                success=True,
                num_attempts=1,
                attempts=attempts,
                total_time=time.time() - start_time
            )

        # Correction loop (attempts 2 to max_attempts)
        for attempt_num in range(2, max_attempts + 1):
            if verbose:
                print(f"\n[Attempt {attempt_num}/{max_attempts}] Applying correction...")
                print(f"  Errors to fix: {len(validation.errors)}")
                for err in validation.errors:
                    print(f"    - [{err.level.name}] {err.message[:100]}")

            # Apply correction
            corrected_json = self.corrector.correct(
                original_prompt=prompt,
                generated_json=current_json,
                errors=validation.errors,
                attempt=attempt_num
            )

            # Validate correction
            validation = self.validator.validate_all(corrected_json)

            attempts.append(GenerationAttempt(
                attempt_number=attempt_num,
                generated_json=corrected_json,
                validation_result=validation,
                timestamp=time.time() - start_time,
                is_corrected=True
            ))

            if validation.is_valid:
                if verbose:
                    print(f"[Attempt {attempt_num}/{max_attempts}] ✅ Correction successful!")

                return PipelineResult(
                    prompt=prompt,
                    final_json=corrected_json,
                    success=True,
                    num_attempts=attempt_num,
                    attempts=attempts,
                    total_time=time.time() - start_time
                )

            current_json = corrected_json

        # All attempts failed
        if verbose:
            print(f"\n[Failed] Could not generate valid JSON in {max_attempts} attempts")

        return PipelineResult(
            prompt=prompt,
            final_json=current_json,
            success=False,
            num_attempts=max_attempts,
            attempts=attempts,
            total_time=time.time() - start_time
        )


def test_pipeline():
    """Quick test of the pipeline."""
    print("="*80)
    print("Testing Self-Correction Pipeline")
    print("="*80)

    # Initialize pipeline
    pipeline = SelfCorrectionPipeline(
        base_model_path="F:/Text-to-CadQuery/models/deepseek-coder-6.7b-instruct",
        adapter_path="F:/Text-to-CadQuery/checkpoints/phase2/v3/final_adapter"
    )

    # Test prompts
    test_prompts = [
        "Generate assembly: 30x100mm shaft, 20mm hub coaxially mounted.",
        "设计轴-轮毂装配：轴直径40mm长80mm，轮毂centered on shaft"
    ]

    for i, prompt in enumerate(test_prompts, 1):
        print(f"\n{'='*80}")
        print(f"Test {i}/{len(test_prompts)}: {prompt}")
        print('='*80)

        result = pipeline.generate_with_correction(
            prompt=prompt,
            max_attempts=3,
            verbose=True
        )

        print(f"\n{'='*80}")
        print("Result Summary:")
        print(f"  Success: {result.success}")
        print(f"  Attempts: {result.num_attempts}")
        print(f"  Time: {result.total_time:.2f}s")
        print('='*80)


if __name__ == "__main__":
    test_pipeline()
