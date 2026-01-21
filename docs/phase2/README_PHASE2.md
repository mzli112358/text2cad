# Text-to-CadQuery 第二阶段：装配体生成

## 概览

第二阶段将单零件代码生成系统扩展为 **神经-符号（Neuro-Symbolic）装配体生成系统**。核心创新点是通过 JSON 接口，将**语义理解（LLM）**与**几何计算（符号求解器）**解耦。

### 架构

```
用户提示词 → LLM → JSON（语义约束） → 求解器 → CadQuery 装配体
```

**关键组件：**
- **LLM**：将自然语言装配需求生成高层装配计划（JSON）
- **JSON Schema**：校验结构与一致性
- **约束求解器**：计算精确的几何变换
- **CadQuery**：渲染最终 3D 装配体

## 已实现内容（Phase 2.1-2.3）

### ✅ 任务 2.1：JSON Schema 定义（`assembly_schema.py`）

使用 Pydantic V2 定义并校验装配计划：

```python
from assembly_schema import AssemblyPlan, validate_assembly_json

# Example assembly JSON
json_data = {
    "parts": [
        {
            "id": "shaft_1",
            "type": "generated",
            "instruction": "Create a shaft with diameter 20mm and length 100mm",
            "code": "import cadquery as cq\nresult = cq.Workplane('XY').circle(10).extrude(100)"
        },
        {
            "id": "hub_1",
            "type": "generated",
            "instruction": "Create a hub for 20mm shaft with 0.2mm clearance",
            "code": "..."
        }
    ],
    "constraints": [
        {"type": "align", "target": "hub_1", "reference": "shaft_1", "axis": "XY", "method": "center"},
        {"type": "align", "target": "hub_1", "reference": "shaft_1", "axis": "Z", "method": "center"}
    ]
}

# Validate
plan = validate_assembly_json(json.dumps(json_data))
```

**校验特性：**
- 零件 ID 唯一
- 约束引用必须指向已存在的零件
- 循环依赖检测
- 基于 Pydantic 的类型安全

**测试覆盖：** 21/21 通过

### ✅ 任务 2.2：智能约束求解器（`assembly_solver_v2.py`）

通过计算包围盒（bounding box）来符号化求解装配约束，并得到几何变换：

```python
from assembly_solver_v2 import solve_assembly_from_json

# Solve assembly from JSON
assembly = solve_assembly_from_json(json_str, debug=True)

# Export to STEP/glTF
assembly.save("output.step")
assembly.save("output.gltf")
```

**支持的约束：**
- `align` + `center`：在指定轴上做中心对齐（X、Y、Z、XY、XZ、YZ、XYZ）
- `align` + `min`：最小面（底/左/前）对齐
- `align` + `max`：最大面（顶/右/后）对齐

**求解器算法：**
1. 解析并校验 JSON schema
2. 执行零件代码生成 CadQuery 对象
3. 在原点查询包围盒
4. 迭代求解约束（计算平移）
5. 累积变换
6. 生成带颜色的最终装配体

**关键创新点：** 不写死位置——所有变换均由几何信息计算得到

**测试覆盖：** 24/24 通过

### ✅ 任务 2.3：大规模训练数据生成（`generate_assembly_data_v2.py`）

生成合成训练数据，包含三类装配配置：

| 配置 | 零件数 | 约束数 | 数量 | 占比 |
|--------------|-------|-------------|-------|------------|
| Shaft-Hub | 2 | 2 | 1440 | 60% |
| Flange-Shaft-Hub | 3 | 4 | 720 | 30% |
| Box-Shaft-Bearing | 3 | 5 | 240 | 10% |

**生成总量：**
- 训练集：2000 条（2.9 MB）
- 测试集：400 条（592 KB）
- Mini：50 条（74 KB，用于快速测试）

**生成策略：**
- 在合理范围内随机采样参数化尺寸
- 每条样本 4 种提示词风格（命令式、技术规格、极简、中文）
- 自动校验（成功率 100%）
- 多样的几何配置

**运行生成：**
```bash
# Generate training data (2000 samples)
python generate_assembly_data_v2.py --mode train

# Generate test data (400 samples)
python generate_assembly_data_v2.py --mode test

# Generate mini data (50 samples) for quick testing
python generate_assembly_data_v2.py --mode mini
```

**数据质量：**
- 校验通过率 100%
- 所有样本均验证可执行且能正确装配
- 三类配置分布合理

### ✅ 任务 2.6：完整单元测试

**Schema 测试（`tests/test_schema.py`）：**
- 零件校验（3 个）
- 约束校验（5 个）
- AssemblyPlan 校验（8 个）
- JSON 序列化（5 个）
- **结果：21/21 通过**

**求解器测试（`tests/test_solver.py`）：**
- Vector3 工具（5 个）
- BoundingBox 工具（4 个）
- GeometryQuery（3 个）
- ConstraintSolver（5 个）
- 零件代码执行（3 个）
- 端到端装配求解（4 个）
- **结果：24/24 通过**

**运行测试：**
```bash
# Run all tests
python -m pytest tests/ -v

# Run specific test file
python -m pytest tests/test_schema.py -v
python -m pytest tests/test_solver.py -v
```

## 目录结构

```
E:\Text-to-CadQuery\
├── assembly_schema.py              # JSON schema 定义（Pydantic 模型）
├── assembly_solver_v2.py           # 智能约束求解器
├── generate_assembly_data_v2.py    # 训练数据生成
│
├── data_generation/
│   ├── train_dataset_assembly_v2.jsonl   # 2000 条训练样本
│   ├── test_dataset_assembly_v2.jsonl    # 400 条测试样本
│   └── mini_dataset_assembly_v2.jsonl    # 50 条 mini 样本
│
├── tests/
│   ├── test_schema.py              # Schema 单元测试（21 个）
│   └── test_solver.py              # 求解器单元测试（24 个）
│
├── test_assembly_v2.step           # 示例输出（STEP）
├── test_assembly_v2.gltf           # 示例输出（glTF）
│
└── README_PHASE2.md                # 本文档
```

## 快速开始

### 1. 环境准备

```bash
# Activate conda environment
conda activate text-to-cad

# Install dependencies
pip install pydantic pytest
```

### 2. 测试系统

```bash
# Test schema validation
python -m src.phase2.assembly_schema

# Test constraint solver
python -m src.phase2.assembly_solver_v2

# Run unit tests
python -m pytest tests/ -v
```

### 3. 生成训练数据

```bash
# Generate mini dataset for testing (50 samples, ~1 second)
python -m src.phase2.generate_assembly_data_v2 --mode mini

# Generate full training dataset (2000 samples, ~30 seconds)
python -m src.phase2.generate_assembly_data_v2 --mode train

# Generate test dataset (400 samples, ~6 seconds)
python -m src.phase2.generate_assembly_data_v2 --mode test
```

### 4. 直接调用求解器

```python
import json
from src.phase2.assembly_solver_v2 import solve_assembly_from_json

# Create assembly JSON
json_data = {
    "parts": [...],
    "constraints": [...]
}

# Solve and export
assembly = solve_assembly_from_json(json.dumps(json_data), debug=True)
assembly.save("my_assembly.step")
assembly.save("my_assembly.gltf")
```

## 示例输出

### 轴-轮毂装配（Shaft-Hub）

**提示词：** "Design an assembly: 20mm diameter shaft (100mm long) with a centered hub (30mm thick, 0.2mm clearance)."

**生成的 JSON：**
```json
{
  "parts": [
    {
      "id": "shaft_1",
      "instruction": "Create a drive shaft with diameter 20mm and length 100mm",
      "code": "import cadquery as cq\nresult = cq.Workplane('XY').circle(10).extrude(100).faces('>Z').chamfer(1.0)"
    },
    {
      "id": "hub_1",
      "instruction": "Create a hub to fit a 20mm shaft with 0.2mm clearance, thickness 30mm",
      "code": "import cadquery as cq\nd_hole = 20.2\nd_outer = 50\nresult = cq.Workplane('XY').circle(d_outer/2).extrude(30).faces('>Z').workplane().hole(d_hole)"
    }
  ],
  "constraints": [
    {"type": "align", "target": "hub_1", "reference": "shaft_1", "axis": "XY", "method": "center"},
    {"type": "align", "target": "hub_1", "reference": "shaft_1", "axis": "Z", "method": "center"}
  ]
}
```

**结果：** 轮毂在 z=50mm（轴的中心）处居中，并实现同轴对齐

## 技术细节

### 约束求解算法

求解器采用 **顺序式（sequential）约束解析**：

1. **初始化：** 所有零件从原点开始，变换为单位阵
2. **迭代约束：** 对每条约束：
   - 查询当前包围盒（考虑已累积的变换）
   - 计算满足约束所需的平移向量
   - 将增量变换应用到目标零件
   - 更新目标零件的包围盒
3. **构建装配体：** 用最终变换把所有零件加入装配体

**示例（Z 方向中心对齐）：**
```
Shaft bbox: z ∈ [0, 100], center_z = 50
Hub bbox:   z ∈ [0, 30], center_z = 15
Translation: Δz = 50 - 15 = 35mm (move hub up)
```

### 数据格式规范

**JSONL 训练格式：**
```json
{
  "instruction": "Natural language prompt",
  "input": "",
  "output": "<Assembly JSON as string>"
}
```

`output` 字段包含完整的装配 JSON（零件 + 约束）。该格式兼容常见指令微调框架（例如 Axolotl、transformers）。

### 提示词多样性

每条样本会使用 4 种提示词风格之一：
1. **命令式（详细）**： "Design an assembly: 20mm shaft (100mm long) with hub..."
2. **技术规格**： "Create shaft-hub assembly. Shaft: D=20mm, L=100mm..."
3. **极简**： "Generate 20x100mm shaft with 30mm hub centered"
4. **中文**： "设计轴-轮毂装配：轴直径20mm长100mm，轮毂..."

这种多样性可以提升模型对不同语言与不同表述方式的泛化能力。

## 性能指标

### 数据生成
- **速度：** ~87 条/秒
- **校验通过率：** 100%（全部合法）
- **总耗时：**
  - 2000 条训练样本：~23 秒
  - 400 条测试样本：~5 秒
  - 50 条 mini：<1 秒

### 测试覆盖
- **测试总数：** 45（schema 21 + solver 24）
- **通过率：** 100%
- **测试耗时：** <2 秒

### 文件大小
- `train_dataset_assembly_v2.jsonl`：2.9 MB（2000 条）
- `test_dataset_assembly_v2.jsonl`：592 KB（400 条）
- `assembly_schema.py`：~10 KB
- `assembly_solver_v2.py`：~13 KB

## 已实现内容（Phase 2.4-2.5）✅

### ✅ 任务 2.4：模型再训练（`train_lora_assembly.py`）

**两阶段课程学习训练系统：**

**阶段 1（热身）：**
- 数据：70% Phase 1（单零件）+ 30% Phase 2（装配体）
- Epochs：1
- 目的：保持单零件生成能力，防止灾难性遗忘
- 输出：`checkpoints_assembly/stage1_adapter/`

**阶段 2（聚焦）：**
- 数据：100% Phase 2（装配体）
- Epochs：3
- 目的：强化装配体生成能力
- 输出：`checkpoints_assembly/final_adapter/`

**训练配置：**
- LoRA：r=16, alpha=32, dropout=0.1
- 批大小：4 × 4（梯度累积）= 16 有效批大小
- 学习率：1e-4
- 精度：bfloat16
- 预计时间：~3 小时（RTX 4090D）

**运行方式：**
```bash
# Windows 批处理
run_training.bat

# 或 Python 命令
python -m src.phase2.train_lora_assembly
```

### ✅ 任务 2.5：综合评测（`evaluate_assembly.py`）

**四级评测指标系统：**

| Level | 指标 | 说明 | 目标 |
|-------|------|------|------|
| 1 | Syntax Validity | JSON 可解析 | >90% |
| 2 | Execution Validity | 代码可执行 | >85% |
| 3 | Constraint Satisfaction | 约束可求解 | >85% |
| 4 | Full Correctness | 全部通过 | >70% |

**输出报告：**
- 详细评测结果 JSON（每个样本的表现）
- 失败案例分析 JSON（按级别分类）
- 统计摘要（通过率、目标达成情况）

**运行方式：**
```bash
# Windows 批处理
run_evaluation.bat

# 或 Python 命令
python -m src.phase2.evaluate_assembly
```

### ✅ 辅助工具

**环境检查脚本（`check_environment.py`）：**
- 检查 Python 版本、依赖、模型、数据、GPU
- 提供友好的状态报告

**快速测试脚本（`quick_test.bat`）：**
- 环境检查 + 求解器测试 + 单元测试
- 快速验证系统完整性（<1 分钟）

**文档：**
- `QUICKSTART.md` - 快速开始指南
- `COMMANDS.md` - 常用命令速查
- `PHASE2_IMPLEMENTATION_SUMMARY.md` - 实现总结

## 已知限制

1. **约束类型：** 仅支持 `align`（Phase 3 会加入 `mate`、`tangent`）
2. **变换类型：** 仅支持平移（无旋转）
3. **包围盒近似：** 变换应用目前假设只有平移
4. **无干涉检测：** 零件可能重叠/穿插（Phase 3 计划加入）
5. **顺序求解：** 约束按给定顺序求解（无全局优化）

## 依赖

```
python >= 3.11
cadquery >= 2.1
pydantic >= 2.12
pytest >= 9.0
tqdm >= 4.0
```

## 引用

如使用本工作，请引用：

```
@software{text_to_cadquery_phase2,
  title = {Text-to-CadQuery Phase 2: Neuro-Symbolic Assembly Generation},
  year = {2025},
  note = {GitHub: https://github.com/your-repo/text-to-cadquery}
}
```

## 贡献指南

这是一个研究原型，欢迎贡献：
- 新的约束类型（mate、tangent、perpendicular）
- 求解器旋转支持
- 更多装配配置的数据生成
- 干涉检测
- 更完善的测试覆盖

## 许可证

[在此指定许可证]

## 致谢

基于以下项目构建：
- **CadQuery**：参数化 CAD 库
- **DeepSeek Coder**：基础 LLM（计划在 Phase 2.4 接入）
- **Pydantic**：数据校验

---

**状态：** 第二阶段 Phase 2 全部完成 ✅✅✅
- ✅ 任务 2.1-2.3：Schema + 求解器 + 数据生成
- ✅ 任务 2.4-2.5：训练脚本 + 评测系统
- ✅ 任务 2.6：完整单元测试（45/45 通过）

**下一步：** 运行 `run_training.bat` 开始训练，或查看 `QUICKSTART.md`
**日期：** 2026 年 1 月 19 日
