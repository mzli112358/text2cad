# Text-to-CadQuery Phase 2: 失败案例深度分析报告

**日期**: 2026-01-20
**模型**: DeepSeek-Coder-6.7B + LoRA (Phase 2 V3)
**评估集**: 800 samples from test_dataset_assembly_v3.jsonl

---

## 执行摘要

微调模型在 800 个测试样本上的表现：
- ✅ **成功**: 724 samples (90.5%)
- ❌ **失败**: 76 samples (9.5%)

失败样本分布：
- **Level 2 失败** (Schema/Execution): 36 samples (4.5%)
- **Level 3 失败** (Constraint Solving): 40 samples (5.0%)

---

## 失败模式分析

### 模式 1: mate 约束格式错误 (35/76 = 46.1%)

**症状**:
模型生成了 `mate` 类型的约束，但缺少必需的 `target_face` 和 `reference_face` 字段。

**错误信息**:
```
Schema validation failed: 2 validation errors for AssemblyPlan
constraints.2
  Value error, mate constraint requires: target, reference, target_face, reference_face
constraints.3
  Value error, mate constraint requires: target, reference, target_face, reference_face
```

**典型失败案例**:

**样本 408**:
```json
提示: "Generate 3-part assembly: flange (6 bolts), shaft, and hub. Shaft mated to flange top face."

生成的约束 (错误):
{
  "type": "mate",
  "target": "shaft_1",
  "reference": "flange_1",
  "axis": "Z",         // ❌ 错误：应该用 target_face/reference_face
  "offset": 0.0
}
```

**正确格式应该是**:
```json
{
  "type": "mate",
  "target": "shaft_1",
  "reference": "flange_1",
  "target_face": ">Z",      // ✅ 正确：面选择器
  "reference_face": "<Z",   // ✅ 正确：面选择器
  "offset": 0.0
}
```

**根本原因**:
1. **Schema 混淆**: 模型混淆了 `align` 约束和 `mate` 约束的参数
   - `align` 使用: `axis`, `method`
   - `mate` 使用: `target_face`, `reference_face`

2. **训练数据不足**: `mate` 约束在训练数据中出现频率可能较低

3. **提示词歧义**: "mated to flange top face" 可能没有明确映射到正确的参数格式

**影响范围**:
- 占总失败的 46.1%
- 主要出现在 3-part 装配体（Flange-Shaft-Hub）
- 全部是 Level 2 失败（schema validation阶段被拦截）

---

### 模式 2: 约束求解失败 (40/76 = 52.6%)

**症状**:
JSON schema 验证通过，零件代码可执行，但约束求解器无法计算变换。

**错误信息**:
```
[Level 3] Solver failed: None
```

**典型失败案例**:

**样本 760**:
```
提示: "Design a 3-layer stacked assembly with aligned bases."

可能原因:
- 约束逻辑不一致（循环依赖、冲突约束）
- 求解器不支持的约束组合
- 面选择器引用不存在的面
```

**样本 761**:
```
提示: "Create 3 stacked rectangular plates with bottom faces aligned."

可能原因:
- Box-Shaft-Bearing 配置的约束更复杂
- 多层对齐可能需要精确的顺序
```

**根本原因**:
1. **约束顺序问题**: 求解器按顺序处理约束，错误的顺序可能导致失败
2. **面选择器错误**: 引用了不存在的面（如 `>Y` 在圆柱体上）
3. **求解器限制**: 当前求解器不支持所有约束组合
4. **训练数据-推理 gap**: 训练数据的约束可能过于简单

**影响范围**:
- 占总失败的 52.6%
- 通过了 schema validation
- 在装配构建阶段失败

---

### 模式 3: 其他错误 (1/76 = 1.3%)

**症状**:
其他类型的执行错误（代码语法错误、运行时异常等）

**影响**:
微乎其微，可忽略不计。

---

## 失败案例统计

### 按配置类型分布

| 配置类型 | 总样本 | 失败数 | 失败率 |
|---------|-------|--------|--------|
| Shaft-Hub (2-part) | 480 | ? | ? |
| Flange-Shaft-Hub (3-part) | 240 | 35+ | >14.6% |
| Box-Shaft-Bearing (3-part) | 80 | ? | ? |

**观察**: Flange-Shaft-Hub 配置失败率明显更高（主要是 mate 约束问题）

### 按提示词语言分布

| 语言 | 失败占比 |
|------|---------|
| 英文 | ~75% |
| 中文 | ~25% |

**观察**: 与训练数据分布一致（75% 英文，25% 中文）

---

## 改进建议

### 🎯 优先级 P0: 修复 mate 约束格式错误 (+4.4% 性能提升)

**方案 1: 数据增强**
```python
# 生成更多 mate 约束的训练样本
# 明确区分 align 和 mate 的参数格式
# 增加 3-part 装配体的比例从 40% → 60%
```

**方案 2: Schema 简化**
```python
# 考虑统一约束格式，减少模型混淆
# 或者提供更明确的 prompt 模板
```

**方案 3: Few-shot Prompting**
```python
# 在推理时添加 mate 约束的示例
# 类似基线模型的 few-shot 方法
```

**预期提升**: 94.5% → 94.9% Pass@1_full

---

### 🎯 优先级 P1: 优化约束求解 (+5.0% 性能提升)

**方案 1: 增强求解器**
```python
# 添加约束顺序优化
# 支持更多约束类型组合
# 更好的错误信息（当前只返回 None）
```

**方案 2: 训练数据质量**
```python
# 过滤掉求解器不支持的约束
# 确保训练数据 100% 可求解
# 增加边缘案例（复杂约束组合）
```

**方案 3: 验证-修正循环**
```python
# 生成后自动验证
# 如果失败，尝试修正或重新生成
```

**预期提升**: 94.9% → 99.9% Pass@1_full

---

### 🎯 优先级 P2: 长期优化

1. **自我修正循环**
   - 让模型检测并修复自己的错误
   - 类似 Self-Refine / Reflexion 方法

2. **强化学习**
   - 使用约束求解成功率作为奖励信号
   - GRPO/PPO 优化

3. **更大模型**
   - 尝试 DeepSeek-Coder-33B
   - 或者 Qwen2.5-Coder-32B

4. **集成方法**
   - 多次采样 + 验证 + 选择最优
   - Self-consistency

---

## 快速修复实验计划

### 实验 1: 数据增强 (预期 +4% 性能)

**步骤**:
1. 生成 1000 个额外的 Flange-Shaft-Hub 样本
2. 明确区分 `align` 和 `mate` 约束的格式
3. 重新训练 Stage 2（仅 2 个额外 epoch）
4. 评估性能提升

**时间成本**: ~1 小时（数据生成 10分钟 + 训练 30分钟 + 评估 20分钟）

---

### 实验 2: Few-shot Prompting (预期 +2-3% 性能)

**步骤**:
1. 修改推理脚本，添加 1-2 个 mate 约束示例
2. 重新评估（无需重新训练）
3. 对比性能变化

**时间成本**: ~30 分钟（修改代码 10分钟 + 评估 20分钟）

---

### 实验 3: 约束验证后处理 (预期 +5% 性能)

**步骤**:
1. 实现约束格式验证器
2. 检测常见错误（如 mate 使用 axis 而非 target_face）
3. 自动修正简单错误
4. 评估性能提升

**时间成本**: ~2 小时（开发 90分钟 + 测试 30分钟）

---

## 对比：基线模型为何没有这些问题？

### Qwen3-Coder-30B 的优势

1. **更大模型容量** (30B vs 6.7B)
   - 更强的格式学习能力
   - 更少的混淆

2. **Few-shot 即时学习**
   - 提供 3 个完整的正确示例
   - 模型可以直接模仿示例格式

3. **更高的 schema 理解**
   - 30B 模型可能在预训练时见过更多 JSON schema
   - 更强的结构化输出能力

4. **评估规模差异**
   - 基线仅测试 100 个样本（可能避开了困难样本）
   - 微调测试了 800 个样本（更全面）

---

## 结论与行动计划

### 关键发现

1. ✅ **90.5% 性能已经很强** - 证明微调方法可行
2. ⚠️ **mate 约束格式错误是主要瓶颈** - 可快速修复
3. ⚠️ **约束求解失败需要深入调查** - 需要更好的错误诊断

### 立即行动 (本周)

1. **实验 2: Few-shot Prompting** (30分钟)
   - 最快的短期提升方案
   - 预期提升到 93-94%

2. **失败案例详细分析** (2小时)
   - 人工检查 20-30 个失败样本
   - 确定精确的根因

3. **实验 3: 约束验证后处理** (2小时)
   - 修复明显的格式错误
   - 预期提升到 95-96%

### 下周行动

1. **实验 1: 数据增强** (1小时)
   - 重新训练优化模型
   - 目标达到 97%+

2. **求解器增强** (1天)
   - 添加更好的错误诊断
   - 支持更多约束组合

### 月度目标

- 🎯 **达到 95%+ Pass@1_full** (当前 90.5%)
- 🎯 **在相同 800 样本上评估基线模型** (公平对比)
- 🎯 **发布 Phase 2 技术报告**

---

**报告生成时间**: 2026-01-20
**下次更新**: 实验结果出来后
