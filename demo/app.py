"""
Text-to-CAD Assembly Demo Server

A Flask web application that demonstrates the comparison between
local fine-tuned model and API-based models for CAD assembly generation.
"""

import os
import sys
import json
import io
import tempfile
from pathlib import Path
from flask import Flask, render_template, request, jsonify, send_file
from flask_cors import CORS
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM
from peft import PeftModel
import cadquery as cq
import yaml

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.phase2.assembly_solver_v2 import solve_assembly_from_json
from src.phase2.few_shot_examples import format_few_shot_prompt, FEW_SHOT_EXAMPLES
from src.phase2.evaluate_baseline import call_openrouter_api, load_api_config

# Configuration - must be defined before Flask app initialization
BASE_DIR = Path(__file__).parent
STATIC_DIR = BASE_DIR / "static"
TEMPLATES_DIR = BASE_DIR / "templates"
GLTF_DIR = STATIC_DIR / "gltf"

# Create necessary directories
STATIC_DIR.mkdir(parents=True, exist_ok=True)
TEMPLATES_DIR.mkdir(parents=True, exist_ok=True)
GLTF_DIR.mkdir(parents=True, exist_ok=True)

# Initialize Flask app after directories are created
app = Flask(__name__, template_folder=str(TEMPLATES_DIR), static_folder=str(STATIC_DIR))
CORS(app)

# Model paths (relative to project root)
PROJECT_ROOT = BASE_DIR.parent
BASE_MODEL_PATH = PROJECT_ROOT / "models" / "deepseek-coder-6.7b-instruct"
ADAPTER_PATH = PROJECT_ROOT / "checkpoints" / "phase2" / "v3" / "final_adapter"

# Load API config if available
API_CONFIG = None
try:
    config_path = Path(__file__).parent.parent / "api_config.yaml"
    if config_path.exists():
        API_CONFIG = load_api_config()
        print(f"✅ API config loaded from {config_path}")
    else:
        print(f"⚠️  API config not found at {config_path}, API model will be disabled")
except Exception as e:
    print(f"⚠️  Failed to load API config: {e}, API model will be disabled")

# Global model variables (lazy loading)
local_model = None
local_tokenizer = None

def load_local_model():
    """Lazy load local model on first use"""
    global local_model, local_tokenizer
    
    if local_model is None:
        print("\n" + "="*80)
        print("Loading Local Model (DeepSeek-6.7B + LoRA)")
        print("="*80)
        
        # Load tokenizer
        print(f"Loading tokenizer from {BASE_MODEL_PATH}...")
        local_tokenizer = AutoTokenizer.from_pretrained(
            str(BASE_MODEL_PATH), 
            trust_remote_code=True
        )
        local_tokenizer.pad_token = local_tokenizer.eos_token
        
        # Load base model
        print(f"Loading base model from {BASE_MODEL_PATH}...")
        local_model = AutoModelForCausalLM.from_pretrained(
            str(BASE_MODEL_PATH),
            dtype=torch.bfloat16,
            device_map="auto",
            trust_remote_code=True
        )
        
        # Load adapter
        if ADAPTER_PATH.exists():
            print(f"Loading LoRA adapter from {ADAPTER_PATH}...")
            local_model = PeftModel.from_pretrained(local_model, str(ADAPTER_PATH))
            print("✅ LoRA adapter loaded")
        else:
            print(f"⚠️  Adapter not found at {ADAPTER_PATH}, using base model only")
        
        local_model.eval()
        print("✅ Local model loaded successfully\n")
    
    return local_model, local_tokenizer

def generate_with_local_model(prompt: str) -> str:
    """Generate assembly JSON using local fine-tuned model"""
    model, tokenizer = load_local_model()
    
    # Format prompt
    full_prompt = f"<|user|>\n{prompt}\n<|assistant|>\n"
    
    inputs = tokenizer(full_prompt, return_tensors="pt").to(model.device)
    
    with torch.no_grad():
        outputs = model.generate(
            **inputs,
            max_new_tokens=1024,
            do_sample=False,
            eos_token_id=tokenizer.eos_token_id,
            pad_token_id=tokenizer.pad_token_id
        )
    
    response = tokenizer.decode(outputs[0], skip_special_tokens=True)
    
    # Extract content after <|assistant|>
    if "<|assistant|>" in response:
        generated = response.split("<|assistant|>")[1].strip()
    else:
        generated = response
    
    # Clean up markdown code blocks
    if "```json" in generated:
        generated = generated.split("```json")[1].split("```")[0].strip()
    elif "```" in generated:
        generated = generated.split("```")[1].split("```")[0].strip()
    
    return generated

def generate_with_api_model(prompt: str) -> str:
    """Generate assembly JSON using API model (Qwen3-30B)"""
    if API_CONFIG is None:
        return None
    
    try:
        # Use Qwen3-30B as default
        model_id = "Qwen/Qwen2.5-Coder-32B-Instruct"  # Fallback
        if "baseline_models" in API_CONFIG:
            for key, config in API_CONFIG["baseline_models"].items():
                if config.get("enabled", False) and "qwen" in key.lower():
                    model_id = config["id"]
                    break
        
        # Format few-shot prompt
        prompt_template = format_few_shot_prompt(FEW_SHOT_EXAMPLES)
        full_prompt = prompt_template.replace("{instruction}", prompt)
        
        # Call API
        response = call_openrouter_api(
            model_id=model_id,
            prompt=full_prompt,
            max_tokens=1024,
            temperature=0.0
        )
        
        if response:
            # Clean up response
            if "```json" in response:
                response = response.split("```json")[1].split("```")[0].strip()
            elif "```" in response:
                response = response.split("```")[1].split("```")[0].strip()
        
        return response
    except Exception as e:
        print(f"❌ API call failed: {e}")
        return None

def json_to_gltf(json_str: str, output_path: Path) -> bool:
    """Convert assembly JSON to glTF file"""
    try:
        assembly = solve_assembly_from_json(json_str, debug=False)
        assembly.save(str(output_path))
        return True
    except Exception as e:
        print(f"❌ Failed to generate glTF: {e}")
        import traceback
        traceback.print_exc()
        return False

@app.route('/')
def index():
    """Serve the main demo page"""
    return render_template('index.html')

@app.route('/api/generate', methods=['POST'])
def generate():
    """Generate assembly from prompt using both models"""
    data = request.json
    prompt = data.get('prompt', '').strip()
    
    if not prompt:
        return jsonify({'error': 'Prompt is required'}), 400
    
    # Generate with both models in parallel (simulated)
    results = {
        'local': None,
        'api': None,
        'errors': {}
    }
    
    # Local model generation
    try:
        print(f"\n🔵 Generating with local model...")
        local_json = generate_with_local_model(prompt)
        if local_json:
            # Save glTF
            local_gltf_path = GLTF_DIR / "local_output.gltf"
            if json_to_gltf(local_json, local_gltf_path):
                results['local'] = {
                    'json': local_json,
                    'gltf_url': '/static/gltf/local_output.gltf'
                }
            else:
                results['errors']['local'] = 'Failed to generate glTF from JSON'
        else:
            results['errors']['local'] = 'Failed to generate JSON'
    except Exception as e:
        results['errors']['local'] = str(e)
        print(f"❌ Local model error: {e}")
    
    # API model generation
    try:
        print(f"\n🟢 Generating with API model...")
        api_json = generate_with_api_model(prompt)
        if api_json:
            # Save glTF
            api_gltf_path = GLTF_DIR / "api_output.gltf"
            if json_to_gltf(api_json, api_gltf_path):
                results['api'] = {
                    'json': api_json,
                    'gltf_url': '/static/gltf/api_output.gltf'
                }
            else:
                results['errors']['api'] = 'Failed to generate glTF from JSON'
        else:
            results['errors']['api'] = 'API model not available or failed'
    except Exception as e:
        results['errors']['api'] = str(e)
        print(f"❌ API model error: {e}")
    
    return jsonify(results)

@app.route('/api/examples', methods=['GET'])
def get_examples():
    """Get example prompts from test dataset"""
    examples = []
    
    # Try to load from test dataset
    test_data_path = PROJECT_ROOT / "data" / "phase2" / "v3" / "test_dataset_assembly_v3.jsonl"
    
    if test_data_path.exists():
        try:
            with open(test_data_path, 'r', encoding='utf-8') as f:
                for i, line in enumerate(f):
                    if i >= 20:  # Limit to 20 examples
                        break
                    data = json.loads(line)
                    examples.append({
                        'instruction': data.get('instruction', ''),
                        'id': i + 1
                    })
        except Exception as e:
            print(f"⚠️  Failed to load examples: {e}")
    
    # Fallback to few-shot examples if dataset not found
    if not examples:
        for i, ex in enumerate(FEW_SHOT_EXAMPLES[:10]):
            examples.append({
                'instruction': ex['instruction'],
                'id': i + 1
            })
    
    return jsonify({'examples': examples})

@app.route('/static/gltf/<filename>')
def serve_gltf(filename):
    """Serve glTF files"""
    file_path = GLTF_DIR / filename
    if file_path.exists():
        return send_file(file_path, mimetype='model/gltf+json')
    else:
        return jsonify({'error': 'File not found'}), 404

if __name__ == '__main__':
    print("\n" + "="*80)
    print("Text-to-CAD Assembly Demo Server")
    print("="*80)
    print(f"Static directory: {STATIC_DIR}")
    print(f"glTF directory: {GLTF_DIR}")
    print("\nStarting server on http://127.0.0.1:5000")
    print("="*80 + "\n")
    
    app.run(host='127.0.0.1', port=5000, debug=True)
