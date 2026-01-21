# Phase 3 快速开始指南

## 前置要求

1. **Phase 2模型已训练**
   - 模型路径：`checkpoints/phase2/v3/final_adapter`
   - 基础模型：`models/deepseek-coder-6.7b-instruct`

2. **环境已配置**
   ```bash
   conda activate text-to-cad
   ```

3. **数据集已准备**
   - Mini: `data/phase2/v3/mini_dataset_assembly_v3.jsonl` (50样本)
   - Test: `data/phase2/v3/test_dataset_assembly_v3.jsonl` (400样本)

## 运行步骤

### Step 1: 快速测试（5分钟）

验证pipeline基本功能（2个样本）：

```bash
# Windows
scripts\evaluation\test_phase3_quick.bat

# Linux/Mac
python src/phase3/self_correction_pipeline.py
```

**预期输出**：
```
[Pipeline] Initializing validation agent...
[Pipeline] Initializing correction agent...
[Pipeline] Loading generation model...
[Pipeline] Pipeline ready!

Test 1/2: Generate assembly: 30x100mm shaft, 20mm hub coaxially mounted.
[Attempt 1/3] Generating initial JSON...
[Attempt 1/3] ✅ Success on first attempt!

Result Summary:
  Success: True
  Attempts: 1
  Time: 12.5s
```

### Step 2: Mini评估（10-15分钟）

在50个样本上评估：

```bash
# Windows
scripts\evaluation\run_phase3_evaluation.bat mini 3

# Linux/Mac
python src/phase3/evaluate_self_correction.py \
    --dataset data/phase2/v3/mini_dataset_assembly_v3.jsonl \
    --max-attempts 3 \
    --limit 50
```

**预期输出**：
```
============================================================================
Evaluation Complete
============================================================================
  Total samples: 50
  Total time: 10.5 minutes
  Avg time/sample: 12.6s

Performance Metrics:
  Pass@1: 45/50 (90.0%)
  Pass@2: 47/50 (94.0%)
  Pass@3: 48/50 (96.0%)

Improvement Analysis:
  Pass@1 → Pass@2: +4.0%
  Pass@1 → Pass@3: +6.0%

Efficiency:
  Average attempts: 1.15
  Average time (success): 12.3s

Target Achievement:
  Pass@3 >95%: ✅ (96.0%)
  Avg attempts <1.2: ✅ (1.15)
============================================================================

Detailed results saved to: evaluation_results/phase3/evaluation_YYYYMMDD_HHMMSS.json
```

### Step 3: 完整评估（2-3小时）

在400个样本上完整评估：

```bash
# Windows
scripts\evaluation\run_phase3_evaluation.bat test 3

# Linux/Mac
python src/phase3/evaluate_self_correction.py \
    --dataset data/phase2/v3/test_dataset_assembly_v3.jsonl \
    --max-attempts 3 \
    --limit 400
```

## 查看结果

### 评估结果文件

```bash
# 查看最新评估结果
ls -lt evaluation_results/phase3/

# Windows
dir /o-d evaluation_results\phase3\
```

文件说明：
- `evaluation_YYYYMMDD_HHMMSS.json` - 完整评估结果
- `failures_YYYYMMDD_HHMMSS.json` - 失败样本分析（如果有）

### 解析结果

```python
import json

# 读取评估结果
with open('evaluation_results/phase3/evaluation_YYYYMMDD_HHMMSS.json', 'r') as f:
    data = json.load(f)

# 查看指标
metrics = data['metrics']
print(f"Pass@1: {metrics['pass_at_1']['rate']:.1f}%")
print(f"Pass@2: {metrics['pass_at_2']['rate']:.1f}%")
print(f"Pass@3: {metrics['pass_at_3']['rate']:.1f}%")
print(f"Avg attempts: {metrics['average_attempts']:.2f}")

# 查看失败样本
samples = data['samples']
failed = [s for s in samples if not s['result']['success']]
print(f"\nFailed samples: {len(failed)}")
```

## 故障排查

### 问题1: 模型加载失败

```
FileNotFoundError: checkpoints/phase2/v3/final_adapter
```

**解决**：
1. 检查Phase 2模型是否已训练
2. 确认路径正确：
   ```bash
   ls checkpoints/phase2/v3/final_adapter/
   # 应该看到: adapter_config.json, adapter_model.bin
   ```

### 问题2: CUDA内存不足

```
RuntimeError: CUDA out of memory
```

**解决**：
1. 减少batch size（编辑pipeline代码）
2. 使用模型量化
3. 关闭其他GPU程序
4. 使用CPU推理（慢）：
   ```python
   pipeline = SelfCorrectionPipeline(..., device="cpu")
   ```

### 问题3: CadQuery不可用

```
Warning: CadQuery not available. Level 3 validation will be limited.
```

**解决**：
```bash
conda install -c conda-forge cadquery
```

注意：这只是警告，不影响基本功能。但建议安装以获得完整验证。

### 问题4: 评估很慢

**优化方法**：

1. **先测试小数据集**
   ```bash
   python src/phase3/evaluate_self_correction.py --limit 10
   ```

2. **使用量化加速**
   ```python
   # 编辑 self_correction_pipeline.py
   model = AutoModelForCausalLM.from_pretrained(
       base_model_path,
       load_in_8bit=True  # INT8量化
   )
   ```

3. **降低max_attempts**
   ```bash
   # 只尝试2次而不是3次
   scripts\evaluation\run_phase3_evaluation.bat mini 2
   ```

## 性能预期

### 时间开销

| 数据集 | 样本数 | GPU | 预计时间 |
|--------|--------|-----|---------|
| Quick test | 2 | RTX 4090 | ~30秒 |
| Mini | 50 | RTX 4090 | 10-15分钟 |
| Test | 400 | RTX 4090 | 80-120分钟 |

### 成功率预期

基于Phase 2的90.5% Pass@1：

| 指标 | 预期值 | 说明 |
|------|--------|------|
| Pass@1 | 90-91% | 与Phase 2持平 |
| Pass@2 | 94-95% | 通过1次修正 |
| Pass@3 | 95-96% | 通过2次修正 |
| 平均尝试 | 1.1-1.2 | 大多数首次成功 |

## 下一步

评估完成后：

1. **分析失败样本**
   ```bash
   # 查看失败原因
   python scripts/analyze_failures.py evaluation_results/phase3/failures_*.json
   ```

2. **改进修正策略**
   - 识别常见错误模式
   - 添加新的规则修正
   - 优化LLM修正提示

3. **撰写Phase 3报告**
   - 对比Phase 2性能
   - 分析修正效果
   - 讨论改进方向

4. **考虑Phase 4**
   - 强化学习优化
   - 端到端训练
   - 主动学习策略

## 参考文档

- [Phase 3 README](README_PHASE3.md) - 完整文档
- [Phase 2 报告](../phase2/PHASE2_FINAL_SUMMARY.md) - 基线性能
- [自我修正设计](SELF_CORRECTION_DESIGN.md) - 架构设计

## 支持

遇到问题？

1. 检查日志输出
2. 查看故障排查部分
3. 阅读完整README
4. 提交Issue（如果是bug）
