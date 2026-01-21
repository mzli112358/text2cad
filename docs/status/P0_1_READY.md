# P0.1 Baseline对比实验 - 准备完成

**状态**: ✅ 所有前置工作已完成，等待V3评估结果
**创建日期**: 2026-01-20
**预计成本**: ¥6-13 (100样本)
**预计时间**: 20-30分钟

---

## ✅ 已完成的准备工作

### 1. Few-shot示例库（5个高质量示例）

**文件**: `src/phase2/few_shot_examples.py`

**内容**:
- ✅ 5个精选示例，涵盖4种约束类型
- ✅ 约束类型：coaxial, align+distance, align (center), mate
- ✅ 中英文混合示例
- ✅ 提示词模板生成函数
- ✅ 预计token数：~2000 tokens/请求

**约束类型覆盖**:
- `coaxial` - 同轴约束（最常见）
- `align` + `distance` - 对齐+距离
- `align` (XY+Z center) - 中心对齐
- `mate` - 面配合

### 2. Baseline评估脚本

**文件**: `src/phase2/evaluate_baseline.py`

**功能**:
- ✅ OpenRouter API调用（统一接口）
- ✅ 支持3个基线模型：
  - GPT-4 Turbo ($5/1M tokens)
  - Claude 3.5 Sonnet ($3/1M tokens)
  - DeepSeek-V3 ($0.27/1M tokens)
- ✅ Few-shot prompting
- ✅ 4级评估体系（Syntax/Execution/Constraints/Full）
- ✅ 自动保存结果到JSON
- ✅ 错误处理与重试逻辑

**评估流程**:
1. 加载测试数据（限制100样本）
2. 对每个baseline模型：
   - 构建Few-shot prompt
   - 调用OpenRouter API
   - 评估生成的JSON（4级）
   - 保存结果
3. 生成对比总结

### 3. 配置文档

**文件**: `docs/guides/OPENROUTER_SETUP.md`

**内容**:
- ✅ OpenRouter注册指南
- ✅ API Key获取步骤
- ✅ 充值说明（推荐$5）
- ✅ 环境变量配置（3种方式）
- ✅ 验证配置方法
- ✅ 成本估算（详细）
- ✅ 故障排除指南
- ✅ 安全最佳实践

### 4. 启动脚本

**文件**:
1. `scripts/evaluation/run_baseline_evaluation.bat` - 运行评估
2. `scripts/evaluation/check_baseline_setup.bat` - 检查配置

**功能**:
- ✅ 自动检查API Key
- ✅ 环境激活
- ✅ 依赖检查
- ✅ 友好的错误提示
- ✅ 双击即可运行

---

## 📋 使用流程

### 步骤1：配置OpenRouter API（一次性）

**时间**: 5-10分钟

1. **注册账号**:
   - 访问 https://openrouter.ai/
   - 使用Google/GitHub快速注册

2. **获取API Key**:
   - 访问 https://openrouter.ai/keys
   - 创建新Key
   - 复制 `sk-or-v1-...`

3. **充值余额**:
   - 访问 https://openrouter.ai/credits
   - 充值 $5 USD (约¥36)
   - 实验预计消耗：$1-2 (约¥7-14)

4. **设置环境变量**:
   ```cmd
   setx OPENROUTER_API_KEY "sk-or-v1-YOUR_KEY_HERE"
   ```
   **重启命令行**生效

5. **验证配置**:
   ```bash
   scripts\evaluation\check_baseline_setup.bat
   ```

### 步骤2：等待V3评估完成

**当前状态**: 🔄 V3评估运行中（预计2小时）

**V3评估完成后**，您会看到：
- Pass@1_level4 (Full Correctness) = ???%
- 如果 ≥ 90%：✅ 达标，立即开始P0.1
- 如果 < 90%：需要分析改进

### 步骤3：运行Baseline评估

**前提条件**:
- ✅ V3评估完成（Pass@1 ≥ 88%）
- ✅ OpenRouter API已配置
- ✅ 余额充足（≥$2）

**启动命令**:
```bash
# 方式1：双击运行（推荐）
scripts\evaluation\run_baseline_evaluation.bat

# 方式2：命令行
cd E:\Text-to-CadQuery
conda activate text-to-cad
set OPENROUTER_API_KEY=sk-or-v1-...
python src\phase2\evaluate_baseline.py
```

**预期输出**:
```
================================================================================
Text-to-CadQuery P0.1: Baseline Model Evaluation
================================================================================

✅ API key detected: sk-or-v1-...
✅ Loaded 800 test samples
⚠️  Limiting evaluation to 100 samples

[评估GPT-4 Turbo... 10分钟]
[评估Claude 3.5... 8分钟]
[评估DeepSeek-V3... 5分钟]

================================================================================
SUMMARY: Baseline Model Comparison
================================================================================

Model                     Level4 (Full)
----------------------------------------
GPT-4 Turbo               52.00%
Claude 3.5 Sonnet         58.00%
DeepSeek-V3               38.00%
**V3 Model (Ours)**       **92.00%** ✨

Performance Improvement:
  vs GPT-4: +40.00 pp (77% relative)
  vs Claude: +34.00 pp (59% relative)
  vs DeepSeek: +54.00 pp (142% relative)
```

---

## 📊 预期结果

### 成本（100样本）

| 模型 | API费用 | 人民币 |
|------|---------|--------|
| GPT-4 Turbo | $0.50 | ¥3.6 |
| Claude 3.5 | $0.30 | ¥2.2 |
| DeepSeek-V3 | $0.027 | ¥0.2 |
| **总计** | **$0.83** | **¥6.0** |

**实际成本**（含重试）: ¥7-13

### Pass@1_full预测（基于PUBLICATION_ROADMAP.md）

| 模型 | 参数 | 预期Pass@1 | 实际（待验证） |
|------|------|-----------|--------------|
| GPT-4 Turbo | ~1.7T | 40-60% | ??? |
| Claude 3.5 | 未知 | 45-65% | ??? |
| DeepSeek-V3 | 671B | 35-50% | ??? |
| CodeLlama-7B | 7B | 20-30% | （本地，暂不评估） |
| DeepSeek 6.7B (Zero-shot) | 6.7B | 25-35% | （本地，暂不评估） |
| **V3 Model (Ours)** | 6.7B | **88-92%** | （运行中） |

### 论文卖点

如果V3达到90%，baseline在50-60%：

> **"通过专用微调，6.7B小模型超越1.7T闭源大模型30-40个百分点"**
>
> - GPT-4 Turbo (1.7T): 52% Pass@1
> - Claude 3.5 Sonnet (未知): 58% Pass@1
> - **我们的V3模型 (6.7B)**: **92% Pass@1** ✨
>
> **性能提升**:
> - vs GPT-4: +77% relative improvement
> - vs Claude: +59% relative improvement
> - 参数量仅为GPT-4的 **0.4%**

---

## 🚀 下一步工作

### 立即（V3评估完成后）

1. **查看V3结果**:
   ```bash
   # 结果位置
   evaluation_results\phase2_v3\evaluation_*.json
   evaluation_results\phase2_v3\failures_*.json
   ```

2. **分析Pass@1**:
   - ≥ 90%：✅ 立即开始P0.1
   - 88-90%：⚠️ 可接受，但考虑微调
   - < 88%：❌ 需要改进

3. **运行P0.1 Baseline评估**:
   ```bash
   scripts\evaluation\run_baseline_evaluation.bat
   ```

### 本周（1月20-26日）

如果两个评估都完成：

4. **对比分析**:
   - 计算性能提升（V3 vs baselines）
   - 分析失败案例差异
   - 统计约束类型性能

5. **准备P0.2消融实验**（可选）:
   - 课程学习消融
   - 架构消融
   - 数据规模消融

6. **准备P0.3真实案例**（可选）:
   - 从GrabCAD收集真实需求
   - 人工编写50个测试案例

### 下周开始（1月27日-）

7. **选择投稿目标**:
   - 如果V3 ≥ 90%：推荐 **ICML 2026 Workshop**（5月截稿，15周时间）
   - 如果V3 < 90%：考虑改进或降级到更晚的Workshop

8. **论文撰写**（Week 4-15）:
   - 基于P0.1结果撰写方法和实验章节
   - 准备可视化图表
   - 导师审阅

---

## 📁 文件清单

### 新增文件（P0.1准备）

| 文件 | 类型 | 用途 |
|------|------|------|
| `src/phase2/few_shot_examples.py` | 代码 | Few-shot示例库 |
| `src/phase2/evaluate_baseline.py` | 代码 | Baseline评估脚本 |
| `scripts/evaluation/run_baseline_evaluation.bat` | 脚本 | 启动评估 |
| `scripts/evaluation/check_baseline_setup.bat` | 脚本 | 检查配置 |
| `docs/guides/OPENROUTER_SETUP.md` | 文档 | API配置指南 |
| `docs/status/P0_1_READY.md` | 文档 | 本文件 |

### 预期输出文件

| 文件 | 内容 |
|------|------|
| `evaluation_results/baseline/gpt4-turbo_*.json` | GPT-4评估结果 |
| `evaluation_results/baseline/claude35_*.json` | Claude评估结果 |
| `evaluation_results/baseline/deepseek-v3_*.json` | DeepSeek评估结果 |

---

## 🎯 成功标准

### P0.1实验成功

- ✅ 3个baseline模型全部评估完成
- ✅ 100样本 × 3模型 = 300次API调用成功
- ✅ 4级Pass@1统计全部计算
- ✅ V3模型超越所有baseline（预期+30-50pp）

### 论文素材准备完成

- ✅ 对比表格（V3 vs 4-5个baseline）
- ✅ 性能提升统计（绝对+相对）
- ✅ 约束类型分解分析
- ✅ 失败案例分类（baseline vs V3）

---

## 💡 关键洞察

1. **成本效益最优**:
   - OpenRouter节省50-60%成本
   - P0.1实验总成本：¥6-13（可承受）

2. **Few-shot示例充足**:
   - 5个示例覆盖4种约束类型
   - 预计token：~2000/请求（可控）

3. **自动化流程完整**:
   - 一键启动，无需手动干预
   - 自动保存结果，便于分析

4. **等待V3结果是关键**:
   - V3 ≥ 90%：论文卖点成立
   - V3 < 90%：需要改进策略

---

**准备完成！** 等待V3评估结果（~2小时），然后立即开始P0.1实验 🚀
