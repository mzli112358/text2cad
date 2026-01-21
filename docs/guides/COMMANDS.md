# 常用命令速查

## Windows 批处理脚本（推荐）

```bash
# 快速测试（1分钟）
quick_test.bat

# 完整训练（3小时）
run_training.bat

# 完整评测（1小时）
run_evaluation.bat
```

---

## Python 命令

### 环境检查
```bash
conda activate text-to-cad
python check_environment.py
```

### 训练
```bash
# 两阶段训练
python -m src.phase2.train_lora_assembly
```

### 评测
```bash
# 完整评测（400样本）
python -m src.phase2.evaluate_assembly
```

### 测试
```bash
# 运行所有单元测试
python -m pytest tests/ -v

# 测试 schema
python -m pytest tests/test_schema.py -v

# 测试 solver
python -m pytest tests/test_solver.py -v
```

### 手动测试求解器
```bash
python -m src.phase2.assembly_solver_v2
```

---

## 快速修改配置

### 使用 mini 数据集评测（5分钟）

编辑 `src/phase2/evaluate_assembly.py`:
```python
TEST_DATA_PATH = r"data_generation\mini_dataset_assembly_v2.jsonl"
```

### 限制评测样本数

编辑 `src/phase2/evaluate_assembly.py`:
```python
results = run_evaluation(model, tokenizer, test_data, max_samples=50)
```

### 降低显存占用

编辑 `src/phase2/train_lora_assembly.py`:
```python
"per_device_train_batch_size": 2,  # 从 4 降到 2
"gradient_accumulation_steps": 8,  # 从 4 增到 8
```

### 使用小模型

编辑 `src/phase2/train_lora_assembly.py`:
```python
MODEL_PATH = r"models\deepseek-coder-1.3b-instruct"
```

---

## 文件位置

### 输入
- 模型: `models/deepseek-coder-6.7b-instruct/`
- Phase 1 数据: `data_generation/train_dataset.jsonl`
- Phase 2 数据: `data_generation/train_dataset_assembly_v2.jsonl`
- 测试数据: `data_generation/test_dataset_assembly_v2.jsonl`

### 输出
- Stage 1 模型: `checkpoints_assembly/stage1_adapter/`
- 最终模型: `checkpoints_assembly/final_adapter/`
- 评测结果: `evaluation_results/evaluation_*.json`
- 失败分析: `evaluation_results/failures_*.json`

---

## 常见操作

### 只运行 Stage 1
```python
# 修改 train_lora_assembly.py 的 main()
stage1_checkpoint = train_stage1()
# 注释掉下面这行
# final_checkpoint = train_stage2(stage1_checkpoint)
```

### 从检查点恢复训练
```python
# 在 train_stage2() 中修改
model = PeftModel.from_pretrained(model, "checkpoints_assembly/checkpoint-XXX")
```

### 查看训练日志
训练时在终端会实时显示：
```
Step: 10  Loss: 2.345
Step: 20  Loss: 1.876
...
```

### 查看评测进度
评测时会显示进度条：
```
Evaluating: 100%|██████████| 400/400 [1:00:00<00:00,  6.67it/s]
```

---

## 预期输出示例

### 训练完成
```
================================================================================
🎉 TWO-STAGE TRAINING COMPLETE!
================================================================================

Stage 1 checkpoint: ./checkpoints_assembly/stage1_adapter
Final checkpoint: ./checkpoints_assembly/final_adapter

You can now run evaluate_assembly.py to test the model.
```

### 评测完成
```
================================================================================
EVALUATION REPORT
================================================================================

Total Samples: 400

--------------------------------------------------------------------------------
Level                          Pass       Rate       Target     Status
--------------------------------------------------------------------------------
Level 1: Syntax Validity       360        90.00%     90%        ✅
Level 2: Execution Validity    340        85.00%     85%        ✅
Level 3: Constraint Satisfaction 340      85.00%     85%        ✅
Level 4: Full Correctness      280        70.00%     70%        ✅
--------------------------------------------------------------------------------

✅ Detailed results saved to: evaluation_results/evaluation_20260119_143000.json
✅ Failure analysis saved to: evaluation_results/failures_20260119_143000.json
```

---

## 故障排查

### CUDA Out of Memory
```python
# 降低批大小
per_device_train_batch_size = 2
```

### 训练太慢
```python
# 使用小模型
MODEL_PATH = r"models\deepseek-coder-1.3b-instruct"
```

### 评测太慢
```python
# 限制样本数
max_samples = 50
```

### 检查点太多占用空间
```python
# 增加保存间隔
save_steps = 200  # 从 100 改成 200
```

---

## 下一步

1. **立即开始** → `run_training.bat`
2. **快速验证** → `quick_test.bat`
3. **查看文档** → `QUICKSTART.md`
4. **了解详情** → `PHASE2_IMPLEMENTATION_SUMMARY.md`
