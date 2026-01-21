# Text-to-CadQuery（DeepAssembly）

本仓库是一个研究型项目：用大语言模型从自然语言生成 **可执行的 CadQuery Python 代码**，并进一步生成 **装配体（Assembly）**。整体采用 **Neuro-Symbolic（神经-符号）** 思路：LLM 负责输出“语义计划/约束”，确定性的几何内核与求解器负责把约束落到精确几何位置。

> 注意：`CLAUDE.md` 是给 Claude Code 的“工作记忆/操作指南”，**请不要修改它**。本文档（`README.md`）面向人类读者，使用中文重新整理项目入口与结构。

## 当前状态（以代码为准）

- **Phase 1（单零件生成）**：数据工厂 + LoRA 训练/推理/评估脚本齐全（见“Phase 1 快速开始”）。
- **Phase 2（装配体生成，V2 实现）**：已完成 **2.1-2.3 + 2.6**（JSON Schema、智能约束求解器、2400 条装配数据、单元测试），详见 `README_PHASE2.md`（已中文化）。
- **Phase 2 V1 原型**：存在一套早期的“pair 数据 + 硬编码装配”脚本，用于验证可行性（见“V1 原型归档说明”）。

## 推荐入口（你现在应该从这里开始）

- **Phase 2（装配体 V2）主入口文档**：`README_PHASE2.md`
- **核心实现文件**：
  - `assembly_schema.py`：装配 JSON Schema（Pydantic）
  - `assembly_solver_v2.py`：智能约束求解器（基于包围盒的符号求解）
  - `generate_assembly_data_v2.py`：装配训练数据生成（2400 样本）
  - `tests/test_schema.py`、`tests/test_solver.py`：单元测试

## 快速开始

### 环境依赖

建议 Python >= 3.11，并安装（最小集合）：

```bash
pip install cadquery pydantic pytest tqdm
```

### Phase 2（V2）快速验证

```bash
# 1) 运行 schema 自检
python -m src.phase2.assembly_schema

# 2) 运行求解器自检（会生成示例装配并导出 STEP/glTF）
python -m src.phase2.assembly_solver_v2

# 3) 跑单测
python -m pytest tests/ -v
```

### Phase 2（V2）生成装配训练数据

```bash
python -m src.phase2.generate_assembly_data_v2 --mode mini   # 50 条，快速验收
python -m src.phase2.generate_assembly_data_v2 --mode train  # 2000 条
python -m src.phase2.generate_assembly_data_v2 --mode test   # 400 条
```

生成的数据在：
- `data_generation/train_dataset_assembly_v2.jsonl`
- `data_generation/test_dataset_assembly_v2.jsonl`
- `data_generation/mini_dataset_assembly_v2.jsonl`

### Phase 1（单零件）快速开始（仍保留）

```bash
# 生成 Phase 1 数据
python data_generation/generate_data.py

# 验证生成数据
python data_generation/verify_data.py

# 训练 / 推理 / 评估
python -m src.phase1.train_lora
python -m src.phase1.inference
python -m src.phase1.evaluate
```

## 目录与文件“整理后的语义”

由于项目从 V1 原型迭代到 V2 实现，历史产物与当前实现共存。下面是**建议的理解方式**（不强制你立刻重构/移动代码）：

- **当前可用（V2/Phase2）**：
  - `src/phase2/assembly_schema.py` / `src/phase2/assembly_solver_v2.py` / `src/phase2/generate_assembly_data_v2.py`
  - `data_generation/*_dataset_assembly_v2.jsonl`
  - `tests/`
  - `README_PHASE2.md`

- **Phase 1（单零件）**：
  - `data_generation/generate_data.py`、`data_generation/verify_data.py`
  - `src/phase1/train_lora.py`、`src/phase1/inference.py`、`src/phase1/evaluate.py`

- **V1 原型（建议视为 archive，不再作为主入口）**：
  - `legacy/assembly_v1/generate_assembly_data.py`（生成 `dataset_assembly_pair_v1.jsonl`）
  - `legacy/assembly_v1/assembly_solver.py`（硬编码：`target_z = shaft_length / 2`）
  - `legacy/assembly_v1/dataset_assembly_pair_v1.jsonl`

- **输出产物（建议后续集中到 artifacts/ 之类目录）**：
  - `assembly_demo.*`、`test_assembly_v2.*`、`verify_test.step`、`examples/hello_world.step`

你可以通过环境变量自定义输出目录（默认 `artifacts/`）：

```bash
# Windows (PowerShell)
$env:TTCQ_OUTPUT_DIR="artifacts"

# Windows (cmd)
set TTCQ_OUTPUT_DIR=artifacts
```

## 文档导航

仓库内文档主要位于 `docs/`，并包含阶段性研究记录、调研与日志。建议从 `docs/README.md` 开始阅读。

