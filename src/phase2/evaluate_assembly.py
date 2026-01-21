"""
Phase 2.5: Four-Level Evaluation System for Assembly Generation

Evaluation Metrics:
- Level 1: Syntax Validity (JSON parseable) - Target >90%
- Level 2: Execution Validity (part code runs) - Target >85%
- Level 3: Constraint Satisfaction (solver succeeds) - Target >85%
- Level 4: Full Correctness (all levels pass) - Target >70%
"""

import torch
from transformers import AutoTokenizer, AutoModelForCausalLM
from peft import PeftModel
import json
import os
import sys
import io
from tqdm import tqdm
from datetime import datetime
import cadquery as cq

# Fix Windows encoding issues
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

# Import assembly solver
import sys
sys.path.append(os.path.dirname(os.path.dirname(__file__)))
from phase2.assembly_solver_v2 import solve_assembly_from_json
from phase2.assembly_schema import validate_assembly_json

# ==================== Configuration ====================

BASE_MODEL_PATH = r"models\deepseek-coder-6.7b-instruct"
ADAPTER_PATH = r"checkpoints\phase2\v3\final_adapter"
TEST_DATA_PATH = r"data\phase2\v3\test_dataset_assembly_v3.jsonl"
OUTPUT_DIR = "evaluation_results/phase2_v3"

# Create output directory
os.makedirs(OUTPUT_DIR, exist_ok=True)

# ==================== Model Loading ====================

def load_model_and_tokenizer(base_path, adapter_path):
    """
    Load base model and LoRA adapter for inference.

    Args:
        base_path: Path to base model
        adapter_path: Path to LoRA adapter

    Returns:
        (model, tokenizer) tuple
    """
    print("\n" + "="*80)
    print("Loading Model")
    print("="*80)

    # Load tokenizer
    print(f"\nLoading tokenizer from {base_path}...")
    tokenizer = AutoTokenizer.from_pretrained(base_path, trust_remote_code=True)
    tokenizer.pad_token = tokenizer.eos_token

    # Load base model
    print(f"Loading base model from {base_path}...")
    model = AutoModelForCausalLM.from_pretrained(
        base_path,
        dtype=torch.bfloat16,
        device_map="auto",
        trust_remote_code=True
    )

    # Load adapter
    if os.path.exists(adapter_path):
        print(f"Loading LoRA adapter from {adapter_path}...")
        model = PeftModel.from_pretrained(model, adapter_path)
        print("✅ LoRA adapter loaded successfully")
    else:
        print(f"⚠️  Warning: Adapter not found at {adapter_path}, using base model only")

    model.eval()
    return model, tokenizer

# ==================== Inference Function ====================

def generate_assembly_json(model, tokenizer, prompt: str, use_few_shot: bool = False) -> str:
    """
    Generate assembly JSON from natural language prompt.

    Args:
        model: Loaded model
        tokenizer: Loaded tokenizer
        prompt: Natural language instruction
        use_few_shot: Whether to include few-shot examples in prompt

    Returns:
        Generated JSON string
    """
    # Import few-shot examples if needed
    if use_few_shot:
        from .few_shot_examples import FEW_SHOT_EXAMPLES

        # Build few-shot context (use subset to avoid token limit)
        # Select 3 most relevant examples
        few_shot_context = "You are an expert CAD assembly code generator. Here are examples of correct outputs:\n\n"

        # Example 1: Coaxial constraint
        ex1 = FEW_SHOT_EXAMPLES[0]
        few_shot_context += f"Example 1:\nInput: {ex1['instruction']}\nOutput:\n{ex1['output']}\n\n"

        # Example 3: Center alignment
        ex3 = FEW_SHOT_EXAMPLES[2]
        few_shot_context += f"Example 2:\nInput: {ex3['instruction']}\nOutput:\n{ex3['output']}\n\n"

        # Example 4: Mate constraint (most important for fixing errors!)
        ex4 = FEW_SHOT_EXAMPLES[3]
        few_shot_context += f"Example 3:\nInput: {ex4['instruction']}\nOutput:\n{ex4['output']}\n\n"

        few_shot_context += "Now generate the assembly JSON for this instruction:\n"

        # Construct prompt with few-shot examples
        full_prompt = f"<|user|>\n{few_shot_context}{prompt}\n<|assistant|>\n"
    else:
        # Original simple prompt
        full_prompt = f"<|user|>\n{prompt}\n<|assistant|>\n"

    inputs = tokenizer(full_prompt, return_tensors="pt").to(model.device)

    with torch.no_grad():
        outputs = model.generate(
            **inputs,
            max_new_tokens=1024,  # Assembly JSON can be longer
            do_sample=False,
            eos_token_id=tokenizer.eos_token_id,
            pad_token_id=tokenizer.pad_token_id
        )

    # Decode response
    response = tokenizer.decode(outputs[0], skip_special_tokens=True)

    # Extract content after <|assistant|>
    if "<|assistant|>" in response:
        generated = response.split("<|assistant|>")[1].strip()
    else:
        generated = response

    # Clean up potential markdown code blocks
    if "```json" in generated:
        generated = generated.split("```json")[1].split("```")[0].strip()
    elif "```" in generated:
        generated = generated.split("```")[1].split("```")[0].strip()

    return generated

# ==================== Evaluation Functions ====================

class EvaluationResult:
    """Container for evaluation results of a single sample."""

    def __init__(self, sample_id: int, prompt: str):
        self.sample_id = sample_id
        self.prompt = prompt
        self.generated_json = None

        # Level results
        self.level1_pass = False  # Syntax valid
        self.level2_pass = False  # Execution valid
        self.level3_pass = False  # Constraint satisfied
        self.level4_pass = False  # Full correctness

        # Error details
        self.errors = []

    def add_error(self, level: str, error_msg: str):
        """Add error message for a specific level."""
        self.errors.append(f"[{level}] {error_msg}")

    def to_dict(self):
        """Convert to dictionary for JSON serialization."""
        return {
            "sample_id": self.sample_id,
            "prompt": self.prompt[:100] + "..." if len(self.prompt) > 100 else self.prompt,
            "generated_json": self.generated_json[:200] + "..." if self.generated_json and len(self.generated_json) > 200 else self.generated_json,
            "level1_syntax": self.level1_pass,
            "level2_execution": self.level2_pass,
            "level3_constraint": self.level3_pass,
            "level4_full": self.level4_pass,
            "errors": self.errors
        }

def evaluate_level1_syntax(result: EvaluationResult, generated_json: str) -> bool:
    """
    Level 1: Syntax Validity
    Check if the generated output is valid JSON.

    Returns:
        True if JSON is parseable
    """
    try:
        json.loads(generated_json)
        result.level1_pass = True
        return True
    except json.JSONDecodeError as e:
        result.add_error("Level 1", f"JSON parse error: {str(e)}")
        return False

def evaluate_level2_execution(result: EvaluationResult, generated_json: str) -> bool:
    """
    Level 2: Execution Validity
    Check if part codes in the JSON can execute successfully.

    Returns:
        True if all part codes execute without errors
    """
    try:
        # Parse JSON
        data = json.loads(generated_json)

        # Validate schema
        plan = validate_assembly_json(generated_json)

        # Execute each part code
        for part in plan.parts:
            if part.type == "generated" and part.code:
                exec_globals = {"cq": cq}
                try:
                    exec(part.code, exec_globals)
                    if "result" not in exec_globals:
                        result.add_error("Level 2", f"Part '{part.id}' code missing 'result' variable")
                        return False
                except Exception as e:
                    result.add_error("Level 2", f"Part '{part.id}' execution failed: {str(e)}")
                    return False

        result.level2_pass = True
        return True

    except Exception as e:
        result.add_error("Level 2", f"Schema validation failed: {str(e)}")
        return False

def evaluate_level3_constraint(result: EvaluationResult, generated_json: str) -> bool:
    """
    Level 3: Constraint Satisfaction
    Check if the constraint solver can process the assembly successfully.

    Returns:
        True if solver succeeds
    """
    try:
        # Solve assembly
        assembly = solve_assembly_from_json(generated_json, debug=False)

        if assembly is None:
            result.add_error("Level 3", "Solver returned None")
            return False

        result.level3_pass = True
        return True

    except Exception as e:
        result.add_error("Level 3", f"Solver failed: {str(e)}")
        return False

def evaluate_sample(model, tokenizer, sample_id: int, sample: dict, use_few_shot: bool = False) -> EvaluationResult:
    """
    Evaluate a single sample through all four levels.

    Args:
        model: Loaded model
        tokenizer: Loaded tokenizer
        sample_id: Sample index
        sample: Test sample dict with 'instruction' and 'output'
        use_few_shot: Whether to use few-shot prompting

    Returns:
        EvaluationResult object
    """
    prompt = sample['instruction']
    result = EvaluationResult(sample_id, prompt)

    try:
        # Generate JSON
        generated_json = generate_assembly_json(model, tokenizer, prompt, use_few_shot=use_few_shot)
        result.generated_json = generated_json

        # Level 1: Syntax
        if not evaluate_level1_syntax(result, generated_json):
            return result

        # Level 2: Execution
        if not evaluate_level2_execution(result, generated_json):
            return result

        # Level 3: Constraint
        if not evaluate_level3_constraint(result, generated_json):
            return result

        # Level 4: Full correctness (all levels passed)
        result.level4_pass = True

    except Exception as e:
        result.add_error("Generation", f"Failed to generate: {str(e)}")

    return result

# ==================== Main Evaluation ====================

def run_evaluation(model, tokenizer, test_data, max_samples=None, use_few_shot=False):
    """
    Run evaluation on test dataset.

    Args:
        model: Loaded model
        tokenizer: Loaded tokenizer
        test_data: List of test samples
        max_samples: Optional limit on number of samples
        use_few_shot: Whether to use few-shot prompting

    Returns:
        List of EvaluationResult objects
    """
    if max_samples and len(test_data) > max_samples:
        print(f"\n⚠️  Limiting evaluation to {max_samples} samples (total available: {len(test_data)})")
        test_data = test_data[:max_samples]

    print(f"\n" + "="*80)
    print(f"Running Evaluation on {len(test_data)} Samples")
    if use_few_shot:
        print("✨ Mode: Few-shot prompting with 3 examples (coaxial, align, mate)")
    else:
        print("Mode: Zero-shot (original)")
    print("="*80 + "\n")

    results = []

    for idx, sample in enumerate(tqdm(test_data, desc="Evaluating")):
        result = evaluate_sample(model, tokenizer, idx, sample, use_few_shot=use_few_shot)
        results.append(result)

    return results

def compute_statistics(results):
    """
    Compute statistics from evaluation results.

    Returns:
        Dictionary with pass rates for each level
    """
    total = len(results)

    level1_pass = sum(1 for r in results if r.level1_pass)
    level2_pass = sum(1 for r in results if r.level2_pass)
    level3_pass = sum(1 for r in results if r.level3_pass)
    level4_pass = sum(1 for r in results if r.level4_pass)

    return {
        "total_samples": total,
        "level1_syntax": {
            "pass": level1_pass,
            "rate": level1_pass / total * 100 if total > 0 else 0
        },
        "level2_execution": {
            "pass": level2_pass,
            "rate": level2_pass / total * 100 if total > 0 else 0
        },
        "level3_constraint": {
            "pass": level3_pass,
            "rate": level3_pass / total * 100 if total > 0 else 0
        },
        "level4_full": {
            "pass": level4_pass,
            "rate": level4_pass / total * 100 if total > 0 else 0
        }
    }

def print_report(stats):
    """Print evaluation report to console."""
    print("\n" + "="*80)
    print("EVALUATION REPORT")
    print("="*80)

    total = stats["total_samples"]

    print(f"\nTotal Samples: {total}")
    print("\n" + "-"*80)
    print(f"{'Level':<30} {'Pass':<10} {'Rate':<10} {'Target':<10} {'Status'}")
    print("-"*80)

    levels = [
        ("Level 1: Syntax Validity", "level1_syntax", 90),
        ("Level 2: Execution Validity", "level2_execution", 85),
        ("Level 3: Constraint Satisfaction", "level3_constraint", 85),
        ("Level 4: Full Correctness", "level4_full", 70)
    ]

    for level_name, level_key, target in levels:
        pass_count = stats[level_key]["pass"]
        rate = stats[level_key]["rate"]
        status = "✅" if rate >= target else "❌"
        print(f"{level_name:<30} {pass_count:<10} {rate:<10.2f}% {target:<10}% {status}")

    print("-"*80)

def save_detailed_results(results, stats, output_path):
    """Save detailed evaluation results to JSON file."""
    report = {
        "timestamp": datetime.now().isoformat(),
        "statistics": stats,
        "samples": [r.to_dict() for r in results]
    }

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    print(f"\n✅ Detailed results saved to: {output_path}")

def save_failure_analysis(results, output_path):
    """Save analysis of failed samples."""
    failures = {
        "level1_failures": [],
        "level2_failures": [],
        "level3_failures": [],
    }

    for r in results:
        if not r.level1_pass:
            failures["level1_failures"].append(r.to_dict())
        elif not r.level2_pass:
            failures["level2_failures"].append(r.to_dict())
        elif not r.level3_pass:
            failures["level3_failures"].append(r.to_dict())

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(failures, f, indent=2, ensure_ascii=False)

    print(f"✅ Failure analysis saved to: {output_path}")

# ==================== Main Entry Point ====================

def main():
    """Main evaluation pipeline."""
    print("\n" + "="*80)
    print("Text-to-CadQuery Phase 2.5: Assembly Evaluation")
    print("="*80)

    # Check if test data exists
    if not os.path.exists(TEST_DATA_PATH):
        print(f"\n❌ Error: Test data not found at {TEST_DATA_PATH}")
        return

    # Load test data
    print(f"\nLoading test data from {TEST_DATA_PATH}...")
    test_data = []
    with open(TEST_DATA_PATH, "r", encoding="utf-8") as f:
        for line in f:
            test_data.append(json.loads(line))
    print(f"✅ Loaded {len(test_data)} test samples")

    # Load model
    model, tokenizer = load_model_and_tokenizer(BASE_MODEL_PATH, ADAPTER_PATH)

    # Run evaluation with few-shot prompting
    # Set use_few_shot=True to enable few-shot prompting
    use_few_shot = True  # Toggle this to compare zero-shot vs few-shot
    results = run_evaluation(model, tokenizer, test_data, max_samples=100, use_few_shot=use_few_shot)

    # Compute statistics
    stats = compute_statistics(results)

    # Print report
    print_report(stats)

    # Save results
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    results_file = os.path.join(OUTPUT_DIR, f"evaluation_{timestamp}.json")
    failures_file = os.path.join(OUTPUT_DIR, f"failures_{timestamp}.json")

    save_detailed_results(results, stats, results_file)
    save_failure_analysis(results, failures_file)

    print("\n" + "="*80)
    print("🎉 EVALUATION COMPLETE!")
    print("="*80)

if __name__ == "__main__":
    main()
