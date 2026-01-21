# 快速开始指南

## Phase 2.4-2.5 实现完成

已实现内容：
- ✅ `src/phase2/train_lora_assembly.py` - 两阶段课程学习训练
- ✅ `src/phase2/evaluate_assembly.py` - 四级评测系统
- ✅ 环境检查和运行脚本

## 运行步骤

### 1. 快速测试（推荐先运行）

验证环境、求解器和单元测试是否正常：

```bash
quick_test.bat
```

这将：
- 检查环境配置
- 测试装配求解器
- 运行 45 个单元测试（应该全部通过）

**预计时间：** < 1 分钟

---

### 2. 完整训练（两阶段）

运行两阶段课程学习训练：

```bash
run_training.bat
```

**训练配置：**

| 阶段 | 数据组成 | Epoch | 样本数 | 预计时间 |
|------|----------|-------|--------|----------|
| Stage 1 | 70% Phase 1 + 30% Phase 2 | 1 | ~3400 | ~1 小时 |
| Stage 2 | 100% Phase 2 (装配体) | 3 | 2000 × 3 | ~2 小时 |

**预计总时间：** ~3 小时（RTX 4090D）

**输出：**
- `checkpoints_assembly/stage1_adapter/` - 阶段 1 适配器
- `checkpoints_assembly/final_adapter/` - 最终模型

---

### 3. 模型评测

对训练好的模型进行四级评测：

```bash
run_evaluation.bat
```

**评测指标：**

| Level | 指标 | 说明 | 目标 |
|-------|------|------|------|
| 1 | Syntax Validity | JSON 可解析 | >90% |
| 2 | Execution Validity | 代码可执行 | >85% |
| 3 | Constraint Satisfaction | 约束可求解 | >85% |
| 4 | Full Correctness | 全部通过 | >70% |

**预计时间：** ~1 小时（400 个测试样本）

**输出：**
- `evaluation_results/evaluation_YYYYMMDD_HHMMSS.json` - 详细结果
- `evaluation_results/failures_YYYYMMDD_HHMMSS.json` - 失败案例分析

---

## 使用 Python 命令

如果你更喜欢使用命令行：

```bash
# 激活 conda 环境
conda activate text-to-cad

# 环境检查
python check_environment.py

# 运行训练
python -m src.phase2.train_lora_assembly

# 运行评测
python -m src.phase2.evaluate_assembly

# 运行单元测试
python -m pytest tests/ -v
```

---

## 训练参数说明

如需调整训练参数，编辑 `src/phase2/train_lora_assembly.py`：

```python
# LoRA 配置
LORA_CONFIG = LoraConfig(
    r=16,              # LoRA 秩（降低可减少显存）
    lora_alpha=32,     # LoRA 缩放
    lora_dropout=0.1   # Dropout 率
)

# 训练配置
TRAINING_CONFIG = {
    "per_device_train_batch_size": 4,  # 批大小（降低可减少显存）
    "gradient_accumulation_steps": 4,  # 梯度累积
    "learning_rate": 1e-4,             # 学习率
    ...
}
```

---

## 评测参数说明

如需调整评测范围，编辑 `src/phase2/evaluate_assembly.py`：

```python
# 在 run_evaluation() 函数中
results = run_evaluation(model, tokenizer, test_data, max_samples=50)  # 限制样本数
```

或修改测试数据路径：

```python
TEST_DATA_PATH = r"data_generation\mini_dataset_assembly_v2.jsonl"  # 使用 mini 数据集
```

---

## 故障排查

### 训练中断

如果训练中断，可以从检查点恢复：

```python
# 在 train_stage2() 中修改
model = PeftModel.from_pretrained(model, "checkpoints_assembly/checkpoint-XXX")
```

### 显存不足

如果遇到 CUDA Out of Memory：

1. 降低批大小：`per_device_train_batch_size = 2`
2. 使用小模型：`MODEL_PATH = "models/deepseek-coder-1.3b-instruct"`
3. 启用梯度检查点：`gradient_checkpointing = True`

### 评测速度慢

如果评测太慢：

1. 使用 mini 数据集：50 个样本（~5 分钟）
2. 限制样本数：`max_samples=100`
3. 降低 `max_new_tokens=512`

---

## 下一步

训练和评测完成后：

1. **查看评测报告** - 检查各级通过率
2. **分析失败案例** - 查看 `failures_*.json`
3. **导出模型** - 将适配器合并到基础模型
4. **生成演示** - 使用训练好的模型生成装配体

参考文档：
- `README_PHASE2.md` - Phase 2 完整说明
- `CLAUDE.md` - 项目架构和开发指南

---

**准备好了吗？** 先运行 `quick_test.bat` 验证环境！
