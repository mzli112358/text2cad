# Phase 2 V3 训练指南

**版本**: Phase 2 V3
**更新日期**: 2026-01-20

---

## 📋 训练前检查清单

在开始训练前，请确认以下所有项目：

### 硬件要求
- [ ] NVIDIA GPU (推荐 RTX 4090D 48GB 或同等)
- [ ] 至少 30GB VRAM (Stage 1需要 ~20GB, Stage 2需要 ~30GB)
- [ ] 至少 30GB 磁盘空间用于checkpoints
- [ ] 足够的系统内存 (推荐 32GB+)

### 软件环境
- [ ] Conda已安装
- [ ] 环境 `text-to-cad` 已创建并包含以下包：
  - PyTorch (with CUDA support)
  - transformers
  - peft
  - datasets
  - tqdm
- [ ] CUDA和cuDNN已正确安装

### 数据和模型
- [ ] DeepSeek Coder 6.7B 模型已下载到 `models/deepseek-coder-6.7b-instruct/`
- [ ] Phase 1 数据存在: `data/phase1/train_dataset.jsonl` (428KB)
- [ ] Phase 2 V3 数据存在: `data/phase2/v3/train_dataset_assembly_v3.jsonl` (5.0MB)

---

## 🚀 快速启动

### 方法1: 使用批处理脚本（推荐）

```batch
# 在 Windows 命令提示符中
E:\Text-to-CadQuery\scripts\training\start_v3_training.bat
```

### 方法2: 手动命令

```bash
# 1. 激活环境
conda activate text-to-cad

# 2. 切换到项目目录
cd E:\Text-to-CadQuery

# 3. 启动训练
python src/phase2/train_lora_assembly_v3.py --version v3
```

### 方法3: 分阶段训练

```bash
# 只训练 Stage 1 (预计 30-60分钟)
python src/phase2/train_lora_assembly_v3.py --version v3 --stage 1

# 稍后训练 Stage 2 (预计 2-5小时)
python src/phase2/train_lora_assembly_v3.py --version v3 --stage 2
```

---

## ⏱️ 预计时间

| 阶段 | 任务 | 数据 | Epochs | 预计时间 | 显存需求 |
|------|------|------|--------|---------|---------|
| Stage 1 | 混合训练 | 70% Phase1 + 30% Phase2 | 1 | 30-60分钟 | ~20GB |
| Stage 2 | 专注训练 | 100% Phase2 | 3 | 2-5小时 | ~30GB |
| **总计** | | | **4 epochs** | **3-6小时** | ~30GB |

**注**: 实际时间取决于GPU性能和系统配置。

---

## 📊 监控训练进度

### 实时监控日志

```batch
# 运行监控脚本（会显示最新的20行日志）
scripts\training\monitor_training.bat
```

### 手动查看日志

日志文件位置：
```
logs/training/
├── phase2_stage1_v3_20260120_HHMMSS.log  # Stage 1 日志
└── phase2_stage2_v3_20260120_HHMMSS.log  # Stage 2 日志
```

查看最新日志：
```bash
# Windows PowerShell
Get-Content logs\training\phase2_stage1_v3_*.log -Tail 30

# 或使用 tail (如果安装了 Git Bash)
tail -f logs/training/phase2_stage1_v3_*.log
```

### 检查Checkpoints

```bash
# Stage 1 checkpoint
dir checkpoints\phase2\v3\stage1_adapter

# Final checkpoint
dir checkpoints\phase2\v3\final_adapter
```

---

## 📈 训练过程详解

### Stage 1: 混合训练（Warm-up）

**目标**: 防止灾难性遗忘
**策略**: 70% Phase 1 数据 + 30% Phase 2 数据
**Epochs**: 1

**预期行为**:
- 初始Loss: ~2.0-3.0
- 结束Loss: ~0.5-1.0
- Checkpoint保存: 每100步

**输出**:
```
checkpoints/phase2/v3/stage1_adapter/
├── adapter_config.json
├── adapter_model.safetensors
├── config.json
└── tokenizer files...
```

### Stage 2: 专注训练（Focus）

**目标**: 强化装配生成能力
**策略**: 100% Phase 2 数据
**Epochs**: 3

**预期行为**:
- 初始Loss: ~0.5-1.0 (继承自Stage 1)
- 结束Loss: ~0.05-0.15
- Checkpoint保存: 每100步

**输出**:
```
checkpoints/phase2/v3/final_adapter/
├── adapter_config.json
├── adapter_model.safetensors
├── config.json
└── tokenizer files...
```

---

## 🔧 故障排查

### 问题1: CUDA Out of Memory

**错误信息**: `RuntimeError: CUDA out of memory`

**解决方案**:
1. 减小batch size:
   ```python
   # 在 train_lora_assembly.py 中修改
   TRAINING_CONFIG["per_device_train_batch_size"] = 2  # 从4改为2
   ```

2. 启用gradient checkpointing:
   ```python
   TRAINING_CONFIG["gradient_checkpointing"] = True
   ```

3. 减小模型尺寸（不推荐，会影响性能）:
   ```bash
   # 使用1.3B模型
   python src/phase2/train_lora_assembly_v3.py --model models/deepseek-coder-1.3b-instruct
   ```

### 问题2: 训练进程意外终止

**可能原因**:
- 系统崩溃
- 电源问题
- 内存不足

**恢复方法**:
```bash
# 从最新checkpoint继续训练
# 检查哪个stage已完成
dir checkpoints\phase2\v3\

# 如果只有stage1_adapter，运行stage 2
python src/phase2/train_lora_assembly_v3.py --version v3 --stage 2

# 如果两个都不存在，重新开始
python src/phase2/train_lora_assembly_v3.py --version v3
```

### 问题3: Loss不下降

**可能原因**:
- 学习率过高/过低
- 数据问题
- 模型问题

**检查步骤**:
1. 查看日志中的loss曲线
2. 验证数据加载正常:
   ```python
   from datasets import load_dataset
   ds = load_dataset('json', data_files='data/phase2/v3/train_dataset_assembly_v3.jsonl')
   print(ds['train'][0])
   ```

3. 调整学习率:
   ```python
   # 在 train_lora_assembly.py 中
   TRAINING_CONFIG["learning_rate"] = 5e-5  # 降低学习率
   ```

### 问题4: ImportError

**错误信息**: `ModuleNotFoundError: No module named 'xxx'`

**解决方案**:
```bash
# 激活环境
conda activate text-to-cad

# 安装缺失的包
pip install transformers peft datasets torch

# 或重新创建环境
conda create -n text-to-cad python=3.10
conda activate text-to-cad
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
pip install transformers peft datasets tqdm accelerate
```

---

## ✅ 训练完成后

### 1. 验证Checkpoints

```bash
# 检查文件是否存在
dir checkpoints\phase2\v3\final_adapter

# 预期文件:
# - adapter_config.json
# - adapter_model.safetensors (约 200MB)
# - config.json
# - tokenizer files
```

### 2. 运行评估

```bash
# 使用新训练的模型进行评估
python src/phase2/evaluate_assembly.py --version v3

# 评估结果将保存到:
# evaluation_results/phase2_v3/evaluation_YYYYMMDD_HHMMSS.json
```

### 3. 对比性能

| 指标 | V2 | V3目标 |
|------|----|----|
| Pass@1_full | 86.5% | 90%+ |
| Pass@1_level3 | 90%+ | 93%+ |
| Syntax Valid | 95%+ | 96%+ |

### 4. 生成报告

查看详细评估报告:
```
evaluation_results/phase2_v3/evaluation_YYYYMMDD_HHMMSS.json
```

---

## 📝 日志分析

### 正常训练日志示例

```
2026-01-20 10:15:32 - phase2_stage1_v3_training - INFO - ============================================================
2026-01-20 10:15:32 - phase2_stage1_v3_training - INFO - Training Configuration
2026-01-20 10:15:32 - phase2_stage1_v3_training - INFO - ============================================================
2026-01-20 10:15:32 - phase2_stage1_v3_training - INFO -   version: v3
2026-01-20 10:15:32 - phase2_stage1_v3_training - INFO -   stage: 1
2026-01-20 10:15:32 - phase2_stage1_v3_training - INFO -   batch_size: 4
2026-01-20 10:15:32 - phase2_stage1_v3_training - INFO -   learning_rate: 0.0001
...
{'loss': 1.2345, 'learning_rate': 9.5e-05, 'epoch': 0.1}
{'loss': 0.8234, 'learning_rate': 9.0e-05, 'epoch': 0.2}
...
```

### 异常日志示例

```
# CUDA错误
RuntimeError: CUDA out of memory. Tried to allocate 2.00 GiB...

# 数据加载错误
FileNotFoundError: [Errno 2] No such file or directory: 'data/phase2/v3/...'

# 数值不稳定
RuntimeError: Loss is NaN, stopping training.
```

---

## 🎯 优化建议

### 提高训练速度

1. **使用更大的batch size**（如果显存允许）:
   ```python
   per_device_train_batch_size = 8  # 从4增加到8
   ```

2. **使用混合精度训练**:
   ```python
   bf16 = True  # 已默认启用
   ```

3. **减少logging频率**:
   ```python
   logging_steps = 50  # 从10增加到50
   ```

### 提高模型质量

1. **增加训练epochs**:
   ```bash
   # 修改 TRAINING_CONFIG
   num_train_epochs = 5  # Stage 2 从3增加到5
   ```

2. **使用更大的LoRA rank**:
   ```python
   LORA_CONFIG = LoraConfig(
       r=32,  # 从16增加到32
       lora_alpha=64  # 相应调整alpha
   )
   ```

3. **调整学习率schedule**:
   ```python
   lr_scheduler_type = "cosine"  # 使用cosine schedule
   ```

---

## 📞 获取帮助

如果遇到问题，请：

1. **检查日志**: `logs/training/phase2_stage*_v3_*.log`
2. **查看本指南**的故障排查部分
3. **查看项目文档**:
   - `docs/phase2/PHASE2_V3_DATA_GENERATION_REPORT.md`
   - `docs/phase2/PHASE2_V3_IMPLEMENTATION_SUMMARY.md`
4. **检查GitHub Issues**: https://github.com/deepseek-ai/DeepSeek-Coder/issues

---

## 附录: 完整配置参数

### LoRA配置

```python
LORA_CONFIG = {
    "task_type": "CAUSAL_LM",
    "target_modules": ["q_proj", "k_proj", "v_proj", "o_proj"],
    "r": 16,
    "lora_alpha": 32,
    "lora_dropout": 0.1
}
```

### 训练配置

```python
TRAINING_CONFIG = {
    "per_device_train_batch_size": 4,
    "gradient_accumulation_steps": 4,  # 有效batch size = 16
    "logging_steps": 10,
    "save_steps": 100,
    "learning_rate": 1e-4,
    "bf16": True,
    "optim": "adamw_torch"
}
```

### 课程学习策略

| Stage | Phase 1 | Phase 2 | Epochs | 目的 |
|-------|---------|---------|--------|------|
| 1 | 70% | 30% | 1 | 防止遗忘 |
| 2 | 0% | 100% | 3 | 强化装配 |

---

**文档版本**: 1.0
**最后更新**: 2026-01-20
**作者**: Claude Code (claude.ai/code)
