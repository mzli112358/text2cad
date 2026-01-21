"""
Correction Agent for Assembly Generation (Phase 3)

This agent intelligently corrects validation errors in generated assembly JSON.
It uses the LLM as a "debugging assistant" to fix errors while minimizing changes.

Key features:
- Error-specific correction strategies
- Minimal modification principle
- Context-aware prompt engineering
- Support for multiple correction attempts
"""

import json
import torch
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
import sys
import os

# Import validation components
sys.path.append("F:/Text-to-CadQuery")
from src.phase3.validation_agent import ValidationError_Custom, ValidationLevel
from src.phase2.assembly_schema import AssemblyPlan

# Import model components
from transformers import AutoTokenizer, AutoModelForCausalLM
from peft import PeftModel


@dataclass
class CorrectionAttempt:
    """Record of a single correction attempt."""
    attempt_number: int
    original_json: str
    corrected_json: str
    errors_addressed: List[ValidationError_Custom]
    success: bool
    new_errors: Optional[List[ValidationError_Custom]] = None


class CorrectionAgent:
    """
    Intelligent correction agent for assembly JSON.

    Usage:
        agent = CorrectionAgent(model_path="models/deepseek-coder-6.7b-instruct")
        corrected_json = agent.correct(
            original_prompt="Generate shaft-hub assembly",
            generated_json="{...}",
            errors=[...],
            attempt=1
        )
    """

    def __init__(
        self,
        base_model_path: str,
        adapter_path: Optional[str] = None,
        device: str = "auto",
        use_rules: bool = True
    ):
        """
        Initialize correction agent.

        Args:
            base_model_path: Path to base model
            adapter_path: Path to LoRA adapter (optional)
            device: Device to run model on
            use_rules: Whether to use rule-based corrections first
        """
        self.base_model_path = base_model_path
        self.adapter_path = adapter_path
        self.use_rules = use_rules
        self.device = device

        # Lazy loading (only load when needed)
        self.model = None
        self.tokenizer = None

    def _load_model(self):
        """Lazy load model and tokenizer."""
        if self.model is not None:
            return

        print(f"[CorrectionAgent] Loading model from {self.base_model_path}...")

        # Load tokenizer
        self.tokenizer = AutoTokenizer.from_pretrained(
            self.base_model_path,
            trust_remote_code=True
        )
        self.tokenizer.pad_token = self.tokenizer.eos_token

        # Load base model
        self.model = AutoModelForCausalLM.from_pretrained(
            self.base_model_path,
            torch_dtype=torch.bfloat16,
            device_map=self.device,
            trust_remote_code=True
        )

        # Load adapter if provided
        if self.adapter_path and os.path.exists(self.adapter_path):
            print(f"[CorrectionAgent] Loading adapter from {self.adapter_path}...")
            self.model = PeftModel.from_pretrained(self.model, self.adapter_path)

        self.model.eval()
        print("[CorrectionAgent] Model loaded successfully")

    def correct(
        self,
        original_prompt: str,
        generated_json: str,
        errors: List[ValidationError_Custom],
        attempt: int = 1
    ) -> str:
        """
        Correct errors in generated JSON.

        Args:
            original_prompt: Original user instruction
            generated_json: Generated JSON with errors
            errors: List of validation errors
            attempt: Attempt number (1-indexed)

        Returns:
            Corrected JSON string
        """
        # Try rule-based correction first (fast, deterministic)
        if self.use_rules and attempt == 1:
            corrected = self._try_rule_based_correction(generated_json, errors)
            if corrected:
                return corrected

        # Fall back to LLM-based correction
        self._load_model()
        return self._llm_correction(original_prompt, generated_json, errors, attempt)

    def _try_rule_based_correction(
        self,
        json_str: str,
        errors: List[ValidationError_Custom]
    ) -> Optional[str]:
        """
        Apply rule-based corrections for common errors.

        Returns:
            Corrected JSON if successful, None otherwise
        """
        try:
            json_data = json.loads(json_str)
        except json.JSONDecodeError:
            return None  # Can't fix syntax errors with rules

        modified = False

        # Rule 1: Add missing constraint fields
        for error in errors:
            if error.level == ValidationLevel.SCHEMA and "constraint" in error.message.lower():
                if "mate constraint requires" in error.message:
                    modified |= self._fix_mate_constraint(json_data, error)
                elif "align constraint requires" in error.message:
                    modified |= self._fix_align_constraint(json_data, error)

        if modified:
            return json.dumps(json_data, indent=2)
        else:
            return None

    def _fix_mate_constraint(self, json_data: dict, error: ValidationError_Custom) -> bool:
        """
        Fix mate constraint by adding missing face fields.

        Returns:
            True if modification was made
        """
        # Extract constraint index from location (e.g., "constraints[2]")
        if not error.location or "constraints[" not in error.location:
            return False

        try:
            idx = int(error.location.split("[")[1].split("]")[0])
        except (IndexError, ValueError):
            return False

        if idx >= len(json_data.get("constraints", [])):
            return False

        constraint = json_data["constraints"][idx]

        # Add missing fields with reasonable defaults
        modified = False
        if constraint.get("type") == "mate":
            if "target_face" not in constraint:
                constraint["target_face"] = "top"  # Default
                modified = True
            if "reference_face" not in constraint:
                constraint["reference_face"] = "top"  # Default
                modified = True

        return modified

    def _fix_align_constraint(self, json_data: dict, error: ValidationError_Custom) -> bool:
        """
        Fix align constraint by adding missing axis/method fields.

        Returns:
            True if modification was made
        """
        # Extract constraint index
        if not error.location or "constraints[" not in error.location:
            return False

        try:
            idx = int(error.location.split("[")[1].split("]")[0])
        except (IndexError, ValueError):
            return False

        if idx >= len(json_data.get("constraints", [])):
            return False

        constraint = json_data["constraints"][idx]

        # Add missing fields
        modified = False
        if constraint.get("type") == "align":
            if "axis" not in constraint:
                constraint["axis"] = "Z"  # Default
                modified = True
            if "method" not in constraint:
                constraint["method"] = "center"  # Default
                modified = True

        return modified

    def _llm_correction(
        self,
        original_prompt: str,
        generated_json: str,
        errors: List[ValidationError_Custom],
        attempt: int
    ) -> str:
        """
        Use LLM to correct JSON based on validation errors.

        Args:
            original_prompt: Original user instruction
            generated_json: JSON with errors
            errors: List of validation errors
            attempt: Attempt number

        Returns:
            Corrected JSON string
        """
        # Build correction prompt
        correction_prompt = self._build_correction_prompt(
            original_prompt,
            generated_json,
            errors,
            attempt
        )

        # Generate correction
        inputs = self.tokenizer(
            correction_prompt,
            return_tensors="pt",
            truncation=True,
            max_length=2048
        )
        inputs = {k: v.to(self.model.device) for k, v in inputs.items()}

        with torch.no_grad():
            outputs = self.model.generate(
                **inputs,
                max_new_tokens=1024,
                temperature=0.3,  # Low temperature for deterministic fixes
                top_p=0.9,
                do_sample=True,
                pad_token_id=self.tokenizer.eos_token_id
            )

        generated_text = self.tokenizer.decode(outputs[0], skip_special_tokens=True)

        # Extract JSON from response
        corrected_json = self._extract_json(generated_text)

        return corrected_json

    def _build_correction_prompt(
        self,
        original_prompt: str,
        generated_json: str,
        errors: List[ValidationError_Custom],
        attempt: int
    ) -> str:
        """
        Build prompt for LLM-based correction.

        Args:
            original_prompt: Original user instruction
            generated_json: JSON with errors
            errors: List of validation errors
            attempt: Attempt number

        Returns:
            Formatted prompt string
        """
        # Format errors
        error_list = []
        for i, err in enumerate(errors, 1):
            error_str = f"{i}. [Level {err.level.value}] {err.message}"
            if err.location:
                error_str += f"\n   Location: {err.location}"
            if err.suggestion:
                error_str += f"\n   Suggestion: {err.suggestion}"
            error_list.append(error_str)

        errors_formatted = "\n".join(error_list)

        # Add attempt-specific hints
        if attempt == 1:
            hint = "This is the first correction attempt. Focus on fixing the specific errors listed."
        elif attempt == 2:
            hint = "Previous correction attempt failed. Try a different approach. Check if there are underlying issues beyond the obvious errors."
        else:
            hint = "This is the final attempt. Make conservative changes and ensure basic correctness."

        # Build prompt
        prompt = f"""<|user|>
You are an expert CAD assembly code debugger. A generated JSON assembly plan has validation errors.

**Original User Request:**
{original_prompt}

**Generated JSON (with errors):**
```json
{generated_json}
```

**Validation Errors:**
{errors_formatted}

**Correction Guidelines:**
{hint}

1. Identify the root cause of each error
2. Fix ONLY the problematic fields (minimize changes to preserve correct parts)
3. Ensure the corrected JSON follows the assembly schema:
   - Each part must have: id, type, instruction, code
   - Each constraint must have required fields based on type:
     - align: target, reference, axis, method
     - mate: target, reference, target_face, reference_face
     - coaxial: target, reference

**Output the corrected JSON ONLY (no explanations, no markdown code blocks).**
<|assistant|>
"""

        return prompt

    def _extract_json(self, text: str) -> str:
        """
        Extract JSON from LLM response.

        Args:
            text: Raw LLM output

        Returns:
            Extracted JSON string
        """
        # Remove markdown code blocks
        if "```json" in text:
            text = text.split("```json")[1].split("```")[0].strip()
        elif "```" in text:
            text = text.split("```")[1].split("```")[0].strip()

        # Find JSON object boundaries
        start_idx = text.find('{')
        end_idx = text.rfind('}')

        if start_idx != -1 and end_idx != -1:
            return text[start_idx:end_idx+1]
        else:
            return text.strip()


# ============================================================================
# Utility Functions
# ============================================================================

def format_error_message(errors: List[ValidationError_Custom]) -> str:
    """Format list of errors for display."""
    lines = []
    for i, err in enumerate(errors, 1):
        lines.append(f"{i}. [Level {err.level.value}] {err.message}")
        if err.location:
            lines.append(f"   Location: {err.location}")
        if err.suggestion:
            lines.append(f"   Suggestion: {err.suggestion}")
    return "\n".join(lines)


# ============================================================================
# Command-line interface for testing
# ============================================================================

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Test correction agent")
    parser.add_argument("--base-model", required=True, help="Path to base model")
    parser.add_argument("--adapter", help="Path to LoRA adapter (optional)")
    parser.add_argument("--prompt", required=True, help="Original user prompt")
    parser.add_argument("--json", required=True, help="Path to JSON file with errors")
    args = parser.parse_args()

    # Read JSON
    with open(args.json, 'r', encoding='utf-8') as f:
        json_data = f.read()

    # Create mock errors for testing
    errors = [
        ValidationError_Custom(
            level=ValidationLevel.SCHEMA,
            message="mate constraint requires: target_face, reference_face",
            location="constraints[1]",
            suggestion="Add target_face and reference_face fields"
        )
    ]

    # Run correction
    agent = CorrectionAgent(
        base_model_path=args.base_model,
        adapter_path=args.adapter
    )

    corrected = agent.correct(
        original_prompt=args.prompt,
        generated_json=json_data,
        errors=errors,
        attempt=1
    )

    print("\n" + "="*80)
    print("CORRECTED JSON")
    print("="*80)
    print(corrected)
    print("="*80)
