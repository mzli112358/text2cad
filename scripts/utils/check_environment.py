"""
Environment Check Script for Phase 2 Training and Evaluation

This script checks if all required dependencies and data are available.
"""

import os
import sys
import io

# Fix Windows encoding issues
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

def check_python_version():
    """Check Python version >= 3.11"""
    print("\n=== Checking Python Version ===")
    version = sys.version_info
    if version.major >= 3 and version.minor >= 11:
        print(f"✅ Python {version.major}.{version.minor}.{version.micro}")
        return True
    else:
        print(f"❌ Python {version.major}.{version.minor}.{version.micro} (requires >= 3.11)")
        return False

def check_dependencies():
    """Check if required Python packages are installed"""
    print("\n=== Checking Python Dependencies ===")

    dependencies = [
        ("torch", "PyTorch"),
        ("transformers", "HuggingFace Transformers"),
        ("peft", "Parameter-Efficient Fine-Tuning"),
        ("datasets", "HuggingFace Datasets"),
        ("cadquery", "CadQuery"),
        ("pydantic", "Pydantic"),
        ("pytest", "Pytest"),
        ("tqdm", "TQDM")
    ]

    all_installed = True

    for module_name, display_name in dependencies:
        try:
            __import__(module_name)
            print(f"✅ {display_name}")
        except ImportError:
            print(f"❌ {display_name} (not installed)")
            all_installed = False

    if not all_installed:
        print("\n📦 Install missing dependencies with:")
        print("   pip install torch transformers peft datasets cadquery pydantic pytest tqdm")

    return all_installed

def check_model():
    """Check if base model is available"""
    print("\n=== Checking Base Model ===")

    model_path = "models/deepseek-coder-6.7b-instruct"

    if os.path.exists(model_path):
        # Check if config.json exists
        config_path = os.path.join(model_path, "config.json")
        if os.path.exists(config_path):
            print(f"✅ DeepSeek Coder 6.7B Instruct found at {model_path}")
            return True
        else:
            print(f"⚠️  Model directory exists but may be incomplete (missing config.json)")
            return False
    else:
        print(f"❌ Model not found at {model_path}")
        print("\n📥 Download the model from HuggingFace:")
        print("   https://huggingface.co/deepseek-ai/deepseek-coder-6.7b-instruct")
        return False

def check_data():
    """Check if training and test data are available"""
    print("\n=== Checking Training Data ===")

    data_files = {
        "Phase 1 Training": "data_generation/train_dataset.jsonl",
        "Phase 2 Training": "data_generation/train_dataset_assembly_v2.jsonl",
        "Phase 2 Test": "data_generation/test_dataset_assembly_v2.jsonl",
        "Phase 2 Mini": "data_generation/mini_dataset_assembly_v2.jsonl"
    }

    all_present = True

    for name, path in data_files.items():
        if os.path.exists(path):
            size_mb = os.path.getsize(path) / (1024 * 1024)
            print(f"✅ {name}: {path} ({size_mb:.2f} MB)")
        else:
            print(f"❌ {name}: {path} (not found)")
            all_present = False

    if not all_present:
        print("\n📊 Generate missing data with:")
        print("   python -m src.phase2.generate_assembly_data_v2 --mode train")
        print("   python -m src.phase2.generate_assembly_data_v2 --mode test")
        print("   python -m src.phase2.generate_assembly_data_v2 --mode mini")

    return all_present

def check_gpu():
    """Check if CUDA is available"""
    print("\n=== Checking GPU Availability ===")

    try:
        import torch
        if torch.cuda.is_available():
            device_name = torch.cuda.get_device_name(0)
            memory_gb = torch.cuda.get_device_properties(0).total_memory / (1024**3)
            print(f"✅ CUDA available: {device_name} ({memory_gb:.1f} GB)")

            if memory_gb < 12:
                print(f"⚠️  Warning: {memory_gb:.1f} GB VRAM may be insufficient for training")
                print("   Consider using deepseek-coder-1.3b-instruct or reduce batch size")

            return True
        else:
            print("❌ CUDA not available (CPU training will be very slow)")
            return False
    except ImportError:
        print("⚠️  Cannot check GPU (PyTorch not installed)")
        return False

def check_disk_space():
    """Check available disk space"""
    print("\n=== Checking Disk Space ===")

    try:
        import shutil
        total, used, free = shutil.disk_usage(".")
        free_gb = free / (1024**3)

        if free_gb >= 20:
            print(f"✅ Available disk space: {free_gb:.1f} GB")
            return True
        else:
            print(f"⚠️  Low disk space: {free_gb:.1f} GB (recommend >= 20 GB for checkpoints)")
            return False
    except Exception as e:
        print(f"⚠️  Could not check disk space: {e}")
        return True

def main():
    """Run all environment checks"""
    print("="*80)
    print("Text-to-CadQuery Phase 2: Environment Check")
    print("="*80)

    checks = {
        "Python Version": check_python_version(),
        "Dependencies": check_dependencies(),
        "Base Model": check_model(),
        "Training Data": check_data(),
        "GPU": check_gpu(),
        "Disk Space": check_disk_space()
    }

    print("\n" + "="*80)
    print("Summary")
    print("="*80)

    for name, passed in checks.items():
        status = "✅" if passed else "❌"
        print(f"{status} {name}")

    all_passed = all(checks.values())

    print("\n" + "="*80)

    if all_passed:
        print("🎉 Environment is ready!")
        print("\nYou can now run:")
        print("  python -m src.phase2.train_lora_assembly")
        print("  python -m src.phase2.evaluate_assembly")
    else:
        print("⚠️  Some checks failed. Please address the issues above.")

    print("="*80)

    return all_passed

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
