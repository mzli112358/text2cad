# Phase 3: Self-Correction Loop Implementation

## 概述

Phase 3 实现了自我修正循环（Self-Correction Loop），通过多次尝试和错误修正来提高模型的生成成功率。

**目标**:
- Pass@1: 90.5% (Phase 2 baseline)
- Pass@2: >94%
- Pass@3: >95%
- 平均尝试次数: <1.2

## 架构

```
┌─────────────────────────────────────────────────────────┐
│                   Self-Correction Loop                  │
└─────────────────────────────────────────────────────────┘
                            │
                ┌───────────┴───────────┐
                ▼                       ▼
        ┌─────────────┐         ┌─────────────┐
        │  Generator  │         │  Validator  │
        │   (LLM)     │────────▶│   Agent     │
        └─────────────┘         └─────────────┘
                │                       │
                │                  ┌────▼────┐
                │                  │ Valid?  │
                │                  └────┬────┘
                │                       │
                │                   Yes │ No
                │                       │
                │                       ▼
                │               ┌─────────────┐
                └───────────────│  Corrector  │
                                │   Agent     │
                                └─────────────┘
```

### 核心组件

1. **Validation Agent** (`validation_agent.py`)
   - 4层验证：Syntax → Schema → Execution → Geometric
   - 详细的错误定位和建议
   - 与Phase 2的评估系统兼容

2. **Correction Agent** (`correction_agent.py`)
   - 规则修正（快速，确定性）
   - LLM修正（智能，灵活）
   - 错误特定的修正策略

3. **Self-Correction Pipeline** (`self_correction_pipeline.py`)
   - 完整的生成-验证-修正循环
   - 最多3次尝试
   - 记录所有尝试历史

4. **Evaluation System** (`evaluate_self_correction.py`)
   - Pass@k 指标计算
   - 失败样本分析
   - 性能改进统计

## 快速开始

### 1. 快速测试（2分钟）

测试pipeline是否正常工作：

```bash
scripts\evaluation\test_phase3_quick.bat
```

这将在2个样本上测试自我修正循环。

### 2. Mini评估（10-15分钟）

在50个样本上评估：

```bash
scripts\evaluation\run_phase3_evaluation.bat mini 3
```

参数说明：
- `mini`: 使用mini数据集（50样本）
- `3`: 最多3次尝试

### 3. 完整评估（2-3小时）

在400个样本上评估：

```bash
scripts\evaluation\run_phase3_evaluation.bat test 3
```

## 使用方式

### Python API

```python
from src.phase3.self_correction_pipeline import SelfCorrectionPipeline

# 初始化pipeline
pipeline = SelfCorrectionPipeline(
    base_model_path="models/deepseek-coder-6.7b-instruct",
    adapter_path="checkpoints/phase2/v3/final_adapter"
)

# 生成带修正的装配体
result = pipeline.generate_with_correction(
    prompt="Generate assembly: 30x100mm shaft, 20mm hub coaxially mounted.",
    max_attempts=3,
    verbose=True
)

if result.success:
    print(f"Success in {result.num_attempts} attempts!")
    print(result.final_json)
else:
    print("Failed after 3 attempts")
```

### 命令行

```bash
# Mini数据集（50样本）
python src/phase3/evaluate_self_correction.py \
    --dataset data/phase2/v3/mini_dataset_assembly_v3.jsonl \
    --max-attempts 3 \
    --limit 50

# 完整测试集（400样本）
python src/phase3/evaluate_self_correction.py \
    --dataset data/phase2/v3/test_dataset_assembly_v3.jsonl \
    --max-attempts 3 \
    --limit 400
```

## 修正策略

### 规则修正（Rule-based Correction）

快速修正常见错误：

1. **缺少约束字段**
   - `mate` 约束缺 `target_face`/`reference_face` → 添加默认值 `"top"`
   - `align` 约束缺 `axis`/`method` → 添加默认值 `"Z"`/`"center"`

2. **类型错误**
   - 字段类型不匹配 → 自动转换

### LLM修正（LLM-based Correction）

智能修正复杂错误：

1. **语法错误** - 修复JSON格式问题
2. **逻辑错误** - 修正代码逻辑
3. **约束冲突** - 解决几何约束冲突

## 评估指标

### Pass@k

- **Pass@1**: 第1次尝试成功的比例
- **Pass@2**: 前2次尝试中至少1次成功的比例
- **Pass@3**: 前3次尝试中至少1次成功的比例

### 效率指标

- **平均尝试次数**: 成功样本的平均尝试次数
- **平均成功时间**: 成功样本的平均耗时
- **修正成功率**: 通过修正成功的比例

## 输出文件

评估完成后生成：

```
evaluation_results/phase3/
├── evaluation_YYYYMMDD_HHMMSS.json  # 完整结果
└── failures_YYYYMMDD_HHMMSS.json    # 失败样本分析
```

### 结果文件格式

```json
{
  "metrics": {
    "total_samples": 50,
    "pass_at_1": {"count": 45, "rate": 90.0},
    "pass_at_2": {"count": 47, "rate": 94.0},
    "pass_at_3": {"count": 48, "rate": 96.0},
    "average_attempts": 1.15,
    "average_success_time": 12.5,
    "improvement": {
      "pass1_to_pass2_gain": 4.0,
      "pass1_to_pass3_gain": 6.0
    }
  },
  "samples": [...]
}
```

## 性能优化

### 加速推理

1. **模型量化**
   ```python
   # 使用INT8量化
   model = AutoModelForCausalLM.from_pretrained(
       base_model_path,
       load_in_8bit=True
   )
   ```

2. **批量处理**
   ```python
   # 批量生成（需修改pipeline代码）
   results = pipeline.batch_generate(prompts, batch_size=4)
   ```

3. **缓存验证结果**
   - 避免重复验证相同的JSON

### 减少尝试次数

1. **改进初始生成**
   - 更多训练数据
   - 更好的few-shot示例

2. **智能修正策略**
   - 分析失败模式
   - 添加更多规则修正

## 故障排查

### 常见问题

1. **模型加载失败**
   ```
   Error: No such file or directory: 'checkpoints/phase2/v3/final_adapter'
   ```
   解决：检查模型路径是否正确

2. **CUDA内存不足**
   ```
   RuntimeError: CUDA out of memory
   ```
   解决：
   - 使用更小的batch size
   - 启用模型量化
   - 使用CPU推理（慢）

3. **CadQuery导入失败**
   ```
   ImportError: No module named 'cadquery'
   ```
   解决：
   ```bash
   conda install -c conda-forge cadquery
   ```

### 调试模式

启用详细日志：

```python
pipeline = SelfCorrectionPipeline(...)
result = pipeline.generate_with_correction(
    prompt="...",
    max_attempts=3,
    verbose=True  # 启用详细输出
)
```

## 实验结果

### 预期结果（基于Phase 2）

| 指标 | Phase 2 | Phase 3目标 | 改进 |
|------|---------|------------|------|
| Pass@1 | 90.5% | 90.5% | - |
| Pass@2 | - | >94% | +3.5% |
| Pass@3 | - | >95% | +4.5% |
| 平均尝试 | 1.0 | <1.2 | +0.2 |

### 失败根因分析（Phase 2的76个失败样本）

1. **缺少字段** (47.4%)
   - `mate`约束缺`target_face`
   - `align`约束缺`axis`/`method`

2. **代码错误** (52.6%)
   - 语法错误
   - 运行时错误
   - 约束求解失败

## 未来改进

### Phase 3.5: 高级修正策略

1. **错误模式学习**
   - 从失败样本中学习
   - 自动发现修正规则

2. **多轮对话**
   - 支持用户交互式修正
   - 增量式改进

3. **并行尝试**
   - 同时尝试多种修正策略
   - 选择最佳结果

### Phase 4: 强化学习

1. **RLHF训练**
   - 使用验证结果作为奖励信号
   - 端到端优化生成质量

2. **主动学习**
   - 识别困难样本
   - 针对性数据增强

## 参考资料

- [Phase 2 完成报告](../phase2/PHASE2_FINAL_SUMMARY.md)
- [Validation Agent设计](./VALIDATION_AGENT_DESIGN.md)
- [Correction Agent设计](./CORRECTION_AGENT_DESIGN.md)
- [Self-Correction评估方法](./EVALUATION_METHODOLOGY.md)

## 贡献

Phase 3的开发由以下组件组成：

- `validation_agent.py` (460行) - 4层验证系统
- `correction_agent.py` (450行) - 智能修正系统
- `self_correction_pipeline.py` (350行) - 集成pipeline
- `evaluate_self_correction.py` (400行) - 评估系统

总计：~1660行核心代码
