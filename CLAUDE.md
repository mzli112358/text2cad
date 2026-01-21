# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a research project for **Text-to-CAD code generation** using Large Language Models. The goal is to generate parametric CAD models by fine-tuning LLMs to output executable CadQuery Python code from natural language descriptions.

**Current Stage**: Phase 1 (Single parametric part generation) is complete with 100% Pass@1 success rate. **Phase 2 Tasks 2.1-2.3 COMPLETE** (JSON schema, intelligent solver, 2400 training samples generated). Phase 2.4-2.5 (Model training & evaluation) pending.

**Architecture**: Neuro-Symbolic system where:
- LLM generates high-level code and assembly instructions
- CadQuery geometric kernel handles precise mathematical computation
- Python solver executes assembly constraints

## Development Commands

### Data Generation

**Phase 1: Single Parts**
```bash
# Generate training data (1000 samples of flanges, shafts, boxes)
python data_generation/generate_data.py

# Generate test data (200 samples)
python data_generation/generate_data.py test

# Verify generated data
python data_generation/verify_data.py
```

**Phase 2: Assemblies (NEW)**
```bash
# Generate training data (2000 assembly samples with JSON constraints)
python generate_assembly_data_v2.py --mode train

# Generate test data (400 assembly samples)
python generate_assembly_data_v2.py --mode test

# Generate mini data (50 samples for quick testing)
python generate_assembly_data_v2.py --mode mini

# Test schema validation
python assembly_schema.py

# Test constraint solver
python assembly_solver_v2.py
```

### Model Training
```bash
# Train LoRA adapter on DeepSeek Coder
python train_lora.py

# Model will be saved to: checkpoints/final_adapter/
# Intermediate checkpoints saved every 100 steps
```

### Inference & Evaluation
```bash
# Run inference with trained model
python inference.py

# Evaluate model on test set (Pass@1 metric)
python evaluate.py
```

### Assembly Solver
```bash
# Test assembly solver (combines generated parts)
python assembly_solver.py

# Output: assembly_demo.step, assembly_demo.gltf
```

### CadQuery Examples
```bash
# Run Hello World example
python examples/hello_world.py

# View in CQ-editor (if installed) or exports to STEP format
```

## Code Architecture

### Data Pipeline (`data_generation/generate_data.py`)

The synthetic data factory generates training pairs of (natural language instruction → CadQuery code). Key design:

**Three parametric part types:**
- **Flanges**: Circular plates with bolt hole patterns (polar array)
- **Shafts**: Multi-segment stepped cylinders with optional keyways
- **Housing/Boxes**: Rectangular shells with wall thickness

**Generation strategy:**
1. Randomly sample geometric parameters within valid ranges
2. Fill code templates with parameters
3. Generate diverse natural language prompts (4 styles per type, including Chinese)
4. Output as JSONL: `{"instruction": "...", "input": "", "output": "..."}`

**Critical implementation detail**: Prompts use multiple phrasings (imperative, descriptive, minimal, Chinese) to improve model generalization.

### Training Script (`train_lora.py`)

Fine-tunes DeepSeek Coder using LoRA (Low-Rank Adaptation):

**Key configuration:**
- Base model: `models/deepseek-coder-6.7b-instruct`
- LoRA targets: `["q_proj", "k_proj", "v_proj", "o_proj"]` (attention layers only)
- LoRA rank: r=16, alpha=32, dropout=0.1
- Precision: bfloat16 (for RTX 4090D)

**Critical fix applied**: Data masking via label manipulation
```python
# User prompt part: labels = -100 (no loss)
# Model output part: labels = token_ids (compute loss)
```
This prevents the model from trying to predict user instructions, focusing loss only on code generation. Before this fix, loss was stuck at 9.6; after fix, converged to 0.09.

**Training format:**
```
<|user|>
{instruction}
<|assistant|>
{code}
```

### Inference (`inference.py` and `evaluate.py`)

**Inference pipeline:**
1. Load base model + LoRA adapter from `checkpoints/final_adapter/`
2. Construct prompt in exact training format
3. Generate with `max_new_tokens=512`, greedy decoding
4. Extract code after `<|assistant|>` token

**Evaluation methodology:**
1. Generate code from test prompts
2. Execute in sandboxed environment with `exec()`
3. Validate that `result` variable is a valid CadQuery object
4. Track: syntax errors, runtime errors, missing result, success count
5. Report Pass@1 metric (currently 100% on 50 samples)

### Assembly System Phase 2 (`assembly_schema.py`, `assembly_solver_v2.py`, `generate_assembly_data_v2.py`)

**Status: ✅ Core implementation complete (Tasks 2.1-2.3)**

**JSON Schema (`assembly_schema.py`):**
- Pydantic V2 models for `Part`, `Constraint`, `AssemblyPlan`
- Validates: unique part IDs, constraint references, circular dependencies
- Test coverage: 21/21 tests passed

**Intelligent Constraint Solver (`assembly_solver_v2.py`):**
- Computes transformations symbolically from bounding boxes
- Supported constraints: `align` with `center/min/max` methods on X/Y/Z/XY/XZ/YZ/XYZ axes
- Sequential constraint resolution (no hardcoded positions)
- Test coverage: 24/24 tests passed
- Exports to STEP and glTF formats

**Training Data Generation (`generate_assembly_data_v2.py`):**
- **2400 total samples** (2000 train, 400 test)
- Three configurations: Shaft-Hub (60%), Flange-Shaft-Hub (30%), Box-Shaft-Bearing (10%)
- 4 prompt styles per sample (English imperative/technical/minimal + Chinese)
- 100% validation success rate
- Auto-validates all samples (code execution + constraint solving)

**Assembly workflow:**
1. User prompt → (will be) LLM generates JSON
2. JSON validated by Pydantic schema
3. Part codes executed to generate CadQuery objects
4. Constraints solved to compute transformations
5. Assembly built and exported

**Next steps (Phase 2.4-2.5):**
- Train model with curriculum learning (Stage 1: mixed, Stage 2: assemblies only)
- Comprehensive evaluation system (4-level validation)
- Target: >70% Pass@1_full on test set

## File Structure

```
src/
  phase1/                           # Phase 1: Single parts generation
    train_lora.py                   # LoRA fine-tuning script
    inference.py                    # Single inference test
    evaluate.py                     # Batch evaluation (Pass@1)
    __init__.py
  phase2/                           # Phase 2: Assembly generation
    assembly_schema.py              # JSON schema definition (Pydantic V2)
    assembly_solver_v2.py           # Intelligent constraint solver
    generate_assembly_data_v2.py    # Assembly training data generation
    train_lora_assembly.py          # Two-stage training script
    evaluate_assembly.py            # 4-level evaluation system
    __init__.py
  phase3/                           # Phase 3: Agentic architecture (planned)
    architect_agent.py              # Complex assembly planning agent
    validation_agent.py             # Geometric validation agent
    correction_agent.py             # Self-correction agent
    __init__.py
  shared/                           # Shared utilities
    logging_utils.py                # Unified logging system
    __init__.py

scripts/                            # All executable scripts
  training/
    run_training.bat                # Main training pipeline
    run_stage2_only.bat             # Stage 2 only training
    run_stage2_only.py              # Stage 2 Python script
  evaluation/
    run_evaluation.bat              # Run evaluation
    check_evaluation_progress.bat   # Check progress
  utils/
    check_environment.py            # Environment checker
    quick_test.bat                  # Quick test script
  automation/
    auto_train_eval.bat             # Automatic training + evaluation (planned)

data/                               # All training/test data
  phase1/
    generate_data.py                # Data generator for single parts
    verify_data.py                  # Data validation utilities
    train_dataset.jsonl             # Training data (1000 samples)
    dataset_test.jsonl              # Test data (200 samples)
  phase2/
    v2/                             # Version 2 datasets
      train_dataset_assembly_v2.jsonl   # Training (2000 samples)
      test_dataset_assembly_v2.jsonl    # Test (400 samples)
      mini_dataset_assembly_v2.jsonl    # Mini (50 samples)
    v3/                             # Version 3 datasets (planned)
      train_dataset_assembly_v3.jsonl   # Training (4000 samples)
      test_dataset_assembly_v3.jsonl    # Test (800 samples)
      mini_dataset_assembly_v3.jsonl    # Mini (100 samples)
    generate_assembly_data_v3.py    # V3 data generator (planned)

docs/                               # Documentation
  phase1/
    TRAINING_COMPLETE_REPORT.md     # Phase 1 training report
  phase2/
    README_PHASE2.md                # Phase 2 implementation guide
    PHASE2_IMPLEMENTATION_SUMMARY.md
    PHASE2_FINAL_SUMMARY.md
    PHASE2_EVALUATION_REPORT.md
  phase3/                           # Phase 3 documentation (planned)
    PHASE3_DESIGN.md
  guides/
    QUICKSTART.md                   # Quick start guide
    COMMANDS.md                     # Command reference
  status/
    TRAINING_STATUS.md              # Training status
    EVALUATION_STATUS.md            # Evaluation status
    EVALUATION_PROGRESS.md          # Evaluation progress
    AUTO_RUN_SUMMARY.md             # Auto-run summary

logs/                               # Runtime logs
  training/
    phase2_stage1_YYYYMMDD_HHMMSS.log
    phase2_stage2_YYYYMMDD_HHMMSS.log
  evaluation/
    phase2_v3_YYYYMMDD_HHMMSS.log

checkpoints/                        # Model checkpoints
  phase1/
    checkpoint-100/
    checkpoint-189/
    final_adapter/                  # Final Phase 1 model
  phase2/
    v2/                             # Version 2 checkpoints
      stage1_adapter/
      final_adapter/
    v3/                             # Version 3 checkpoints (planned)
      stage1_adapter/
      final_adapter/

evaluation_results/                 # Evaluation results
  phase2_v2/
    evaluation_20260119_181455.json
    failures_20260119_181455.json
  phase2_v3/                        # V3 results (planned)

tests/                              # Unit tests
  test_schema.py                    # Schema validation tests (21 tests)
  test_solver.py                    # Solver unit tests (24 tests)

models/                             # Pretrained models
  deepseek-coder-6.7b-instruct/     # Base model

examples/                           # Example code
  hello_world.py                    # Basic CadQuery tutorial

artifacts/                          # Build artifacts
legacy/                             # Legacy code
```

## 文件组织规范

### 创建新文件前的检查清单

1. **确定文件类型**:
   - 核心代码 (.py) → `src/phaseX/`
   - 执行脚本 (.bat, .sh) → `scripts/类别/`
   - 文档 (.md) → `docs/类别/`
   - 数据 (.jsonl) → `data/phaseX/`
   - 日志 (.log) → `logs/类别/`
   - 测试 (.py) → `tests/`

2. **查找归属目录**:
   - Phase 1相关 → `src/phase1/` 或 `docs/phase1/`
   - Phase 2相关 → `src/phase2/` 或 `docs/phase2/`
   - Phase 3相关 → `src/phase3/` 或 `docs/phase3/`
   - 跨阶段共享 → `src/shared/`

3. **创建子目录原则**:
   - 3个以上同类文件 → 创建专用子目录
   - 临时状态文件 → `docs/status/`
   - 历史版本文件 → 添加版本子目录 (如 `v2/`, `v3/`)

4. **禁止操作**:
   - ❌ 禁止在根目录创建新的.py文件
   - ❌ 禁止在根目录创建新的.bat/.sh脚本
   - ❌ 禁止在根目录创建新的.md文档（README.md/CLAUDE.md除外）
   - ❌ 禁止创建无意义的临时文件名（如test123.py）

### 文件命名规范

- **代码文件**: 小写+下划线 (`assembly_solver_v3.py`)
- **脚本文件**: 动词开头 (`run_training.bat`, `check_environment.py`)
- **文档文件**: 大写+下划线 (`PHASE2_DESIGN.md`, `QUICKSTART.md`)
- **数据文件**: 功能+版本 (`train_dataset_assembly_v3.jsonl`)
- **日志文件**: 时间戳结尾 (`training_20260119_143022.log`)

### 目录用途说明

| 目录 | 用途 | 示例 |
|------|------|------|
| `src/phaseX/` | 核心源代码 | `assembly_solver_v3.py` |
| `scripts/` | 所有可执行脚本 | `run_training.bat` |
| `docs/` | 所有文档 | `PHASE2_DESIGN.md` |
| `data/` | 所有数据集 | `train_dataset_v3.jsonl` |
| `logs/` | 运行时日志 | `training_20260119.log` |
| `tests/` | 单元测试 | `test_solver_v3.py` |
| `checkpoints/` | 模型检查点 | `final_adapter/` |
| `models/` | 预训练模型 | `deepseek-coder-6.7b/` |

## CadQuery Modeling Pattern

CadQuery uses sketch-based parametric modeling (similar to SolidWorks):

```python
result = (
    cq.Workplane("XY")           # Select work plane
    .rect(10, 10)                # Sketch 2D shape
    .extrude(5)                  # Create 3D solid
    .faces(">Z")                 # Select top face
    .hole(2)                     # Add feature
)
```

**Common operations:**
- `.circle(r)`, `.rect(w, h)`: 2D primitives
- `.extrude(h)`, `.revolve()`: 3D operations
- `.faces(selector)`: Face selection (`">Z"` = top, `"<X"` = left, etc.)
- `.polarArray(radius, start, end, count)`: Circular patterns
- `.shell(thickness)`: Hollow out solid

**Critical requirement**: All scripts must assign final result to variable named `result`.

## Model & Hardware

**Base Model**: DeepSeek Coder 6.7B Instruct
- Chosen for: Code generation capabilities, instruction following, manageable size
- Alternative for <12GB VRAM: `deepseek-coder-1.3b-instruct`

**Hardware**: NVIDIA RTX 4090D (48GB VRAM)
- Training batch size: 4 per device
- Gradient accumulation: 4 steps
- Effective batch size: 16

## Development Notes

**Prompt engineering for data generation:**
- Include unit specifications (mm) explicitly
- Vary sentence structure (imperative/descriptive/technical)
- Mix English and Chinese to improve multilingual capability
- Specify both dimensions AND feature descriptions

**Training insights:**
- Label masking is critical for instruction-tuning format
- LoRA is sufficient (no need for full fine-tuning)
- 3 epochs on 1000 samples achieves 100% Pass@1
- Loss convergence to <0.1 indicates successful training

**Assembly constraint design philosophy:**
- Avoid asking LLM to compute numeric coordinates directly
- Instead, have LLM output semantic constraints (`"center"`, `"align"`)
- Let deterministic solver compute actual positions from bounding boxes
- This neuro-symbolic split leverages strengths of both systems

## Development Status & Next Steps

### ✅ Phase 2.1-2.3 Complete (January 2026)

**Completed:**
1. ✅ JSON schema for assembly instructions (`assembly_schema.py`)
2. ✅ Intelligent constraint solver (`assembly_solver_v2.py`)
3. ✅ Large-scale training data generation (2400 samples)
4. ✅ Comprehensive unit tests (45 tests, 100% pass rate)
5. ✅ Documentation (`README_PHASE2.md`)

**Achievements:**
- Neuro-symbolic architecture fully designed
- 100% data validation success rate
- Support for 3 assembly configurations (2-part and 3-part)
- Coaxial alignment, face mating implemented
- ~87 samples/second generation speed

### 🔄 Phase 2.4-2.5 Pending (Next Steps)

**Requires:**
- DeepSeek Coder 6.7B base model download (~13GB)
- GPU for training (tested on RTX 4090D 48GB)
- ~3 hours training time

**Tasks:**
1. **Model Retraining** (`train_lora_assembly.py` - to be implemented)
   - Stage 1: 70% Phase 1 + 30% Phase 2 (warm-up, 1 epoch)
   - Stage 2: 100% Phase 2 (focus, 3 epochs)
   - Curriculum learning to prevent catastrophic forgetting

2. **Comprehensive Evaluation** (`evaluate_assembly.py` - to be implemented)
   - Level 1: Syntax validity (JSON parseable) - target >90%
   - Level 2: Execution validity (code runs) - target >85%
   - Level 3: Constraint satisfaction - target >85%
   - Level 4: Full correctness - target >70%

**Target capabilities (already implemented in solver):**
- ✅ Model outputs: part codes + assembly constraints as JSON
- ✅ Solver interprets constraints symbolically
- ✅ Support: coaxial alignment, face mating (center/min/max)
- ✅ Generalize beyond shaft-hub (3 configurations tested)

### 🔮 Phase 3-4 (Future Work)

**Phase 3: Agentic Architecture**
- Self-correction loop (generate → validate → fix)
- Geometric validator (interference detection)
- Architect agent (complex assembly planning)

**Phase 4: Reinforcement Learning**
- Physical simulation feedback
- Reward function (geometry + assembly + stress)
- GRPO training with self-generated data
