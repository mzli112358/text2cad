"""
P0.1: Baseline Model Evaluation for Assembly Generation

Evaluates GPT-4, Claude 3.5, DeepSeek-V3, and other baseline models
using Few-shot prompting and OpenRouter API.

Created: 2026-01-20
"""

import json
import os
import sys
import argparse
from datetime import datetime
from tqdm import tqdm
import io
import cadquery as cq
import yaml

# Import few-shot examples
from .few_shot_examples import format_few_shot_prompt, FEW_SHOT_EXAMPLES

# Import evaluation functions from existing script
from .evaluate_assembly import (
    evaluate_level1_syntax,
    evaluate_level2_execution,
    evaluate_level3_constraint,
    EvaluationResult,
    compute_statistics,
    print_report
)

# ==================== Configuration ====================

def load_api_config():
    """Load API configuration from yaml file"""
    config_path = os.path.join(os.path.dirname(__file__), "..", "..", "api_config.yaml")

    if not os.path.exists(config_path):
        raise FileNotFoundError(
            f"API configuration not found at {config_path}\n"
            f"Please copy api_config.yaml.example to api_config.yaml and fill in your credentials."
        )

    with open(config_path, 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)

    return config

# Load configuration
CONFIG = load_api_config()
API_BASE_URL = CONFIG['base_url']
API_KEY = CONFIG['api_key']

# Build baseline models dict from config
BASELINE_MODELS = {}
for model_key, model_config in CONFIG['baseline_models'].items():
    if model_config.get('enabled', False):
        BASELINE_MODELS[model_key] = {
            "id": model_config['id'],
            "name": model_config['name'],
            "provider": CONFIG['api_provider'],
            "max_tokens": model_config.get('max_tokens', 2048),
            "temperature": model_config.get('temperature', 0.0)
        }

print(f"Loaded {len(BASELINE_MODELS)} enabled baseline models: {list(BASELINE_MODELS.keys())}")

# Test Data
TEST_DATA_PATH = r"data\phase2\v3\test_dataset_assembly_v3.jsonl"
OUTPUT_DIR = "evaluation_results/baseline"

# Evaluation Settings
MAX_SAMPLES = 100  # Limit to 100 samples for baseline (cost control)
MAX_TOKENS = 1024  # Max tokens to generate
TEMPERATURE = 0.0  # Deterministic generation

# Create output directory
os.makedirs(OUTPUT_DIR, exist_ok=True)

# ==================== OpenRouter API Client ====================

def call_openrouter_api(model_id: str, prompt: str, max_tokens: int = MAX_TOKENS, temperature: float = TEMPERATURE, verbose: bool = False) -> str:
    """
    Call OpenRouter API with retry logic.

    Args:
        model_id: Model identifier (e.g., "openai/gpt-4-turbo")
        prompt: Input prompt
        max_tokens: Maximum tokens to generate
        temperature: Sampling temperature

    Returns:
        Generated text
    """
    try:
        from openai import OpenAI
    except ImportError:
        raise ImportError("Please install openai package: pip install openai")

    if not API_KEY:
        raise ValueError("API_KEY not set in api_config.yaml")

    if verbose:
        print(f"\n{'='*80}")
        print(f"🔍 API CALL DEBUG INFO")
        print(f"{'='*80}")
        print(f"Base URL: {API_BASE_URL}")
        print(f"Model ID: {model_id}")
        print(f"API Key: {API_KEY[:20]}...{API_KEY[-4:]}")
        print(f"Max Tokens: {max_tokens}")
        print(f"Temperature: {temperature}")
        print(f"Prompt Length: {len(prompt)} chars")
        print(f"{'='*80}\n")

    client = OpenAI(
        base_url=API_BASE_URL,
        api_key=API_KEY
    )

    try:
        if verbose:
            print("📡 Sending request to API...")

        completion = client.chat.completions.create(
            model=model_id,
            messages=[
                {"role": "user", "content": prompt}
            ],
            max_tokens=max_tokens,
            temperature=temperature
        )

        if verbose:
            print(f"✅ API call successful!")
            print(f"Response ID: {completion.id if hasattr(completion, 'id') else 'N/A'}")
            print(f"Model Used: {completion.model if hasattr(completion, 'model') else 'N/A'}")
            print(f"Choices: {len(completion.choices)}")

        response_content = completion.choices[0].message.content.strip()

        if verbose:
            print(f"Response Length: {len(response_content)} chars")
            print(f"Response Preview: {response_content[:200]}...")
            print(f"{'='*80}\n")

        return response_content

    except Exception as e:
        # Detailed error logging
        print(f"\n{'='*80}")
        print(f"❌ API CALL FAILED")
        print(f"{'='*80}")
        print(f"Model: {model_id}")
        print(f"Base URL: {API_BASE_URL}")
        print(f"API Key: {API_KEY[:20]}...{API_KEY[-4:]}")
        print(f"Error Type: {type(e).__name__}")
        print(f"Error Message: {str(e)}")

        # Try to extract HTTP status code if available
        if hasattr(e, 'response'):
            print(f"HTTP Status Code: {e.response.status_code}")
            print(f"Response Headers: {e.response.headers}")
            print(f"Response Body: {e.response.text[:1000]}")  # First 1000 chars
        elif hasattr(e, 'status_code'):
            print(f"HTTP Status Code: {e.status_code}")

        # Print the full exception for debugging
        import traceback
        print(f"\nFull Traceback:")
        traceback.print_exc()

        print(f"{'='*80}\n")
        return None

# ==================== API Test Mode ====================

def test_api():
    """Test API connection with a simple hello message."""
    print("\n" + "="*80)
    print("🧪 API CONNECTION TEST MODE")
    print("="*80 + "\n")

    if not BASELINE_MODELS:
        print("❌ No models enabled in api_config.yaml")
        return

    # Use the first enabled model
    model_key = list(BASELINE_MODELS.keys())[0]
    model_config = BASELINE_MODELS[model_key]
    model_id = model_config['id']
    model_name = model_config['name']

    print(f"Testing with model: {model_name} ({model_id})")
    print(f"Base URL: {API_BASE_URL}")
    print(f"API Key: {API_KEY[:20]}...{API_KEY[-4:]}")
    print("\n" + "-"*80 + "\n")

    # Simple test message
    test_prompt = "Hello, how are you?"

    print(f"📤 Sending test message: '{test_prompt}'")
    print()

    # Call API with verbose logging
    response = call_openrouter_api(
        model_id=model_id,
        prompt=test_prompt,
        max_tokens=100,
        temperature=0.7,
        verbose=True
    )

    if response:
        print("\n" + "="*80)
        print("✅ API TEST SUCCESSFUL!")
        print("="*80)
        print(f"\n📥 Response from {model_name}:")
        print("-"*80)
        print(response)
        print("-"*80)
        print("\n✨ API is working correctly! You can now run the full evaluation.")
    else:
        print("\n" + "="*80)
        print("❌ API TEST FAILED!")
        print("="*80)
        print("\nPlease check the error messages above and verify:")
        print("  1. Your API key is correct")
        print("  2. The base URL is correct")
        print("  3. The model ID is correct")
        print("  4. You have sufficient credits/quota")

    print("\n" + "="*80 + "\n")

# ==================== Baseline Evaluation ====================

def generate_assembly_baseline(model_id: str, model_name: str, instruction: str, verbose: bool = False) -> str:
    """
    Generate assembly JSON using baseline model with Few-shot prompting.

    Args:
        model_id: Model identifier for OpenRouter
        model_name: Human-readable model name
        instruction: Assembly instruction
        verbose: Whether to print debug info

    Returns:
        Generated JSON string
    """
    # Format few-shot prompt - use string concatenation instead of .format()
    # to avoid issues with JSON braces in the examples
    prompt_template = format_few_shot_prompt(FEW_SHOT_EXAMPLES)
    # Replace the {instruction} placeholder manually
    prompt = prompt_template.replace("{instruction}", instruction)

    # Call API with verbose option
    response = call_openrouter_api(model_id, prompt, verbose=verbose)

    if response is None:
        return None

    # Clean up response (remove markdown code blocks if present)
    if "```json" in response:
        response = response.split("```json")[1].split("```")[0].strip()
    elif "```" in response:
        response = response.split("```")[1].split("```")[0].strip()

    return response

def evaluate_baseline_sample(model_id: str, model_name: str, sample_id: int, sample: dict, verbose: bool = False) -> EvaluationResult:
    """
    Evaluate a single sample with baseline model.

    Args:
        model_id: Model identifier
        model_name: Model name
        sample_id: Sample index
        sample: Test sample dict
        verbose: Whether to print debug info

    Returns:
        EvaluationResult object
    """
    instruction = sample['instruction']
    result = EvaluationResult(sample_id, instruction)

    try:
        if verbose:
            print(f"\n📝 Instruction: {instruction[:100]}...")
            print(f"📤 Calling API for sample {sample_id}...")
        
        # Generate JSON
        generated_json = generate_assembly_baseline(model_id, model_name, instruction, verbose=verbose)

        if generated_json is None:
            if verbose:
                print(f"❌ API call returned None")
            result.add_error("Generation", "API call failed")
            return result

        if verbose:
            print(f"✅ Generated response length: {len(generated_json)} chars")
            print(f"Response preview: {generated_json[:200]}...")
        
        result.generated_json = generated_json

        # Level 1: Syntax
        if not evaluate_level1_syntax(result, generated_json):
            if verbose:
                print(f"❌ Level 1 (Syntax) failed: {result.errors}")
            return result

        # Level 2: Execution
        if not evaluate_level2_execution(result, generated_json):
            if verbose:
                print(f"❌ Level 2 (Execution) failed: {result.errors}")
            return result

        # Level 3: Constraint
        if not evaluate_level3_constraint(result, generated_json):
            if verbose:
                print(f"❌ Level 3 (Constraint) failed: {result.errors}")
            return result

        # Level 4: Full correctness
        result.level4_pass = True
        if verbose:
            print(f"✅ All levels passed!")

    except Exception as e:
        if verbose:
            print(f"❌ Exception during evaluation: {type(e).__name__}: {str(e)}")
            import traceback
            traceback.print_exc()
        result.add_error("Evaluation", f"Error: {type(e).__name__}: {str(e)}")

    return result

def run_baseline_evaluation(model_key: str, test_data: list, max_samples: int = MAX_SAMPLES):
    """
    Run baseline evaluation on a specific model.

    Args:
        model_key: Key in BASELINE_MODELS dict
        test_data: List of test samples
        max_samples: Maximum number of samples to evaluate

    Returns:
        List of EvaluationResult objects
    """
    model_config = BASELINE_MODELS[model_key]
    model_id = model_config["id"]
    model_name = model_config["name"]

    print(f"\n{'='*80}")
    print(f"Evaluating Baseline Model: {model_name}")
    print(f"Model ID: {model_id}")
    print(f"Provider: {model_config['provider']}")
    print(f"{'='*80}\n")

    # Limit samples
    if len(test_data) > max_samples:
        print(f"⚠️  Limiting evaluation to {max_samples} samples (total available: {len(test_data)})")
        test_data = test_data[:max_samples]

    results = []

    for idx, sample in enumerate(tqdm(test_data, desc=f"Evaluating {model_name}")):
        # Show verbose debug for all samples when limiting to small number
        verbose = (len(test_data) <= 5) or (idx < 5)
        if verbose:
            print(f"\n{'='*80}")
            print(f"Sample {idx + 1}/{len(test_data)}")
            print(f"{'='*80}")
        
        result = evaluate_baseline_sample(model_id, model_name, idx, sample, verbose=verbose)
        results.append(result)

    return results

# ==================== Main Entry Point ====================

def main():
    """Main evaluation pipeline for baseline models."""
    print("\n" + "="*80)
    print("Text-to-CadQuery P0.1: Baseline Model Evaluation")
    print("="*80)

    # Check API key
    if not API_KEY:
        print("\n❌ ERROR: API_KEY not set in api_config.yaml!")
        print("\nPlease check your api_config.yaml file and ensure the 'api_key' field is set.")
        return

    # Check if any models are enabled
    if not BASELINE_MODELS:
        print("\n❌ ERROR: No baseline models enabled in api_config.yaml!")
        print("\nPlease enable at least one model by setting 'enabled: true' in api_config.yaml")
        return

    # Load test data
    if not os.path.exists(TEST_DATA_PATH):
        print(f"\n❌ Error: Test data not found at {TEST_DATA_PATH}")
        return

    print(f"\nLoading test data from {TEST_DATA_PATH}...")
    test_data = []
    with open(TEST_DATA_PATH, "r", encoding="utf-8") as f:
        for line in f:
            test_data.append(json.loads(line))
    print(f"✅ Loaded {len(test_data)} test samples")

    # Evaluate each baseline model
    all_results = {}

    for model_key in BASELINE_MODELS.keys():
        results = run_baseline_evaluation(model_key, test_data, MAX_SAMPLES)
        all_results[model_key] = results

        # Compute and print statistics
        stats = compute_statistics(results)
        print("\n" + "-"*80)
        print(f"Results for {BASELINE_MODELS[model_key]['name']}:")
        print("-"*80)
        print_report(stats)

        # Save results
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        results_file = os.path.join(OUTPUT_DIR, f"{model_key}_{timestamp}.json")

        report = {
            "timestamp": datetime.now().isoformat(),
            "model": BASELINE_MODELS[model_key],
            "statistics": stats,
            "samples": [r.to_dict() for r in results]
        }

        with open(results_file, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2, ensure_ascii=False)

        print(f"\n✅ Results saved to: {results_file}")

    # Summary comparison
    print("\n" + "="*80)
    print("SUMMARY: Baseline Model Comparison")
    print("="*80 + "\n")

    print(f"{'Model':<25} {'Level1 (Syntax)':<20} {'Level2 (Execution)':<20} {'Level3 (Constraint)':<20} {'Level4 (Full)':<20}")
    print("-"*105)

    for model_key, results in all_results.items():
        stats = compute_statistics(results)
        model_name = BASELINE_MODELS[model_key]['name']

        print(f"{model_name:<25} "
              f"{stats['level1_syntax']['rate']:<20.2f}% "
              f"{stats['level2_execution']['rate']:<20.2f}% "
              f"{stats['level3_constraint']['rate']:<20.2f}% "
              f"{stats['level4_full']['rate']:<20.2f}%")

    print("="*80)
    print("🎉 BASELINE EVALUATION COMPLETE!")
    print("="*80)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Baseline Model Evaluation for Text-to-CadQuery"
    )
    parser.add_argument(
        "--test-api",
        action="store_true",
        help="Test API connection with a simple 'hello' message"
    )
    args = parser.parse_args()

    if args.test_api:
        # Run API test mode
        test_api()
    else:
        # Run full evaluation
        main()
