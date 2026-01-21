"""
快速测试：仅使用DeepSeek Coder 6.7B base model（不加载LoRA adapter）

对比：
- Base model (未训练): 预期<30%
- Fine-tuned model (V3): 已知90.5%
"""

import torch
from transformers import AutoTokenizer, AutoModelForCausalLM
import json
import os
import sys
from tqdm import tqdm

# Fix Windows encoding issues
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

# Import evaluation functions
sys.path.append(r"F:\Text-to-CadQuery\src")
from phase2.evaluate_assembly import (
    evaluate_level1_syntax,
    evaluate_level2_execution,
    evaluate_level3_constraint,
    EvaluationResult,
    compute_statistics,
    print_report
)

# ==================== Configuration ====================

BASE_MODEL_PATH = r"F:\Text-to-CadQuery\models\deepseek-coder-6.7b-instruct"
TEST_DATA_PATH = r"F:\Text-to-CadQuery\data\phase2\v3\test_dataset_assembly_v3.jsonl"
MAX_SAMPLES = 100  # 测试100个样本（足够看出差异）

# ==================== Load Model ====================

print("\n" + "="*80)
print("Loading Base Model (NO LoRA adapter)")
print("="*80)

print(f"\nLoading tokenizer from {BASE_MODEL_PATH}...")
tokenizer = AutoTokenizer.from_pretrained(BASE_MODEL_PATH, trust_remote_code=True)
tokenizer.pad_token = tokenizer.eos_token

print(f"Loading base model from {BASE_MODEL_PATH}...")
model = AutoModelForCausalLM.from_pretrained(
    BASE_MODEL_PATH,
    torch_dtype=torch.bfloat16,
    device_map="auto",
    trust_remote_code=True
)

print("✅ Base model loaded (NO fine-tuning adapter)")
model.eval()

# ==================== Load Test Data ====================

print(f"\nLoading test data from {TEST_DATA_PATH}...")
test_data = []
with open(TEST_DATA_PATH, "r", encoding="utf-8") as f:
    for line in f:
        test_data.append(json.loads(line))

print(f"✅ Loaded {len(test_data)} test samples")

# Limit samples
if len(test_data) > MAX_SAMPLES:
    print(f"⚠️  Limiting to {MAX_SAMPLES} samples for quick baseline test")
    test_data = test_data[:MAX_SAMPLES]

# ==================== Inference ====================

def generate_assembly_json(prompt: str) -> str:
    """Generate assembly JSON from prompt using base model."""
    full_prompt = f"<|user|>\n{prompt}\n<|assistant|>\n"

    inputs = tokenizer(full_prompt, return_tensors="pt", truncation=True, max_length=2048)
    inputs = {k: v.to(model.device) for k, v in inputs.items()}

    with torch.no_grad():
        outputs = model.generate(
            **inputs,
            max_new_tokens=1024,
            temperature=0.3,
            do_sample=True,
            top_p=0.95,
            pad_token_id=tokenizer.eos_token_id
        )

    generated_text = tokenizer.decode(outputs[0], skip_special_tokens=False)

    # Extract only the assistant's response
    if "<|assistant|>" in generated_text:
        assistant_response = generated_text.split("<|assistant|>")[-1]
        # Remove any trailing tokens
        if "<|endoftext|>" in assistant_response:
            assistant_response = assistant_response.split("<|endoftext|>")[0]
        return assistant_response.strip()
    else:
        return generated_text.strip()

# ==================== Evaluation ====================

print("\n" + "="*80)
print(f"Running Evaluation on {len(test_data)} Samples")
print("="*80 + "\n")

results = []

for idx, sample in enumerate(tqdm(test_data, desc="Evaluating base model")):
    instruction = sample['instruction']
    result = EvaluationResult(idx, instruction)

    try:
        # Generate JSON
        generated_json = generate_assembly_json(instruction)
        result.generated_json = generated_json

        # Level 1: Syntax
        if not evaluate_level1_syntax(result, generated_json):
            results.append(result)
            continue

        # Level 2: Execution
        if not evaluate_level2_execution(result, generated_json):
            results.append(result)
            continue

        # Level 3: Constraint
        if not evaluate_level3_constraint(result, generated_json):
            results.append(result)
            continue

        # Level 4: Full correctness
        result.level4_pass = True

    except Exception as e:
        result.add_error("Evaluation", f"Error: {type(e).__name__}: {str(e)}")

    results.append(result)

# ==================== Report ====================

print("\n" + "="*80)
print("EVALUATION REPORT - Base Model (No Fine-tuning)")
print("="*80 + "\n")

stats = compute_statistics(results)
print_report(stats)

# Save results
output_dir = r"F:\Text-to-CadQuery\evaluation_results\baseline"
os.makedirs(output_dir, exist_ok=True)

from datetime import datetime
timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
results_file = os.path.join(output_dir, f"base_model_only_{timestamp}.json")

report = {
    "timestamp": datetime.now().isoformat(),
    "model": "DeepSeek Coder 6.7B Instruct (Base, No LoRA)",
    "samples_tested": len(test_data),
    "statistics": stats,
    "samples": [r.to_dict() for r in results]
}

with open(results_file, "w", encoding="utf-8") as f:
    json.dump(report, f, indent=2, ensure_ascii=False)

print(f"\n✅ Results saved to: {results_file}")

# ==================== Comparison Summary ====================

print("\n" + "="*80)
print("COMPARISON: Base Model vs Fine-tuned Model")
print("="*80 + "\n")

print(f"{'Metric':<30} {'Base Model':<20} {'Fine-tuned V3':<20} {'Improvement':<15}")
print("-"*85)

base_l4 = stats['level4_full']['rate']
finetuned_l4 = 90.5  # Known from previous evaluation

improvement = finetuned_l4 - base_l4

print(f"{'Level 4 (Full Correctness)':<30} {base_l4:>18.1f}% {finetuned_l4:>18.1f}% {improvement:>13.1f}%")

print("\n" + "="*80)
print("🎉 BASELINE TEST COMPLETE!")
print("="*80)

if base_l4 < 50:
    print(f"\n✅ 结论：训练提升显著 ({improvement:.1f}% 绝对提升)")
    print(f"   Base model基本无法生成正确的装配JSON")
    print(f"   Fine-tuning是必需的!")
else:
    print(f"\n⚠️  Base model表现意外地好 ({base_l4:.1f}%)")
    print(f"   可能需要检查few-shot或模型本身的能力")
