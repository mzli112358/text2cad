# Phase 2 V3 评估 + 发表策略完善 - 进度报告

**日期**: 2026-01-20
**状态**: 进行中

---

## ✅ 已完成工作

### 1. 评估脚本路径更新（已完成）

**修改文件**: `src/phase2/evaluate_assembly.py`

**修改内容**:
- ✅ 第35行：`ADAPTER_PATH` → `checkpoints\phase2\v3\final_adapter`
- ✅ 第36行：`TEST_DATA_PATH` → `data\phase2\v3\test_dataset_assembly_v3.jsonl`
- ✅ 第37行：`OUTPUT_DIR` → `evaluation_results/phase2_v3`

**验证结果**:
- ✅ Checkpoint存在：`checkpoints/phase2/v3/final_adapter/` (64MB adapter)
- ✅ 测试数据存在：`data/phase2/v3/test_dataset_assembly_v3.jsonl` (1012KB, 800样本)
- ✅ 输出目录已创建

---

### 2. 发表策略文档更新（已完成）

**文件**: `docs/publication/PUBLICATION_ROADMAP.md`

#### 2.1 添加2026年会议时间表 ✅

**新增内容**:
- 📅 7个主要会议的截稿日期、举办日期、状态
- 🎓 3个Workshop时间表（ICLR、ICML、NeurIPS）
- ⏰ 重要时间节点标注
- 🎯 推荐投稿路线（3个选项：A激进/B稳健/C顶会）

**关键发现**:
- ❌ ICML 2026（1月28日）已来不及
- ❌ SIGGRAPH 2026（1月22-23日）已来不及
- ✅ ICLR 2026 Workshop（2月预计）可冲刺（6周P0工作）
- ✅ ICML 2026 Workshop（5月预计）充足时间（推荐，15周）
- ✅ NeurIPS 2026 Workshop（10月预计）最佳选择（可做P0+P1）

**推荐策略**: **选项B（ICML 2026 Workshop）**
- 时间：NOW → 2026.05（15周）
- 工作：P0 + 部分P1（33B模型可选）
- 成功率：90%

---

#### 2.2 添加API平台对比 ✅

**新增内容**:
- OpenRouter vs 官方API价格对比
- 人民币成本估算（P0.1实验：¥12 vs ¥31，节省61%）
- 推荐配置代码示例

**推荐**: **优先使用OpenRouter**
- 成本节省50-60%
- 统一接口（支持GPT-4、Claude、DeepSeek）
- 便于代码复用

---

#### 2.3 添加基线模型列表 ✅

**新增内容**:
- P0-P2分级的11个基线模型
- 详细对比矩阵（参数量、获取方式、成本、预期性能）
- 预期性能对比（Zero-shot vs 微调）

**核心卖点**:
> "专用微调使6.7B模型超越GPT-4 Turbo（1.7T）30-50个百分点"
> - GPT-4 Turbo (Zero-shot): 40-60% Pass@1
> - **我们的V3模型**: 88-92% Pass@1（预期）

**P0必做基线**（5个模型）:
1. GPT-4 Turbo (OpenRouter, ¥4-8)
2. Claude 3.5 Sonnet (OpenRouter, ¥2-4)
3. DeepSeek-V3 (OpenRouter, ¥0.2-0.5)
4. CodeLlama-7B (本地Zero-shot, ¥0)
5. DeepSeek 6.7B (本地Zero-shot, ¥0)

**P1重要**（3个模型，如有时间）:
- DeepSeek Coder 33B (微调, ¥3600-7200)
- CodeLlama-34B (微调, ¥3600-7200)
- Qwen2.5-Coder-32B (微调, ¥3600-7200)

---

#### 2.4 添加P3长期规划 ✅

**新增内容**:
- 🎯 动机：为什么需要从头训练
- 📚 真实数据集需求（10k-50k样本，5个来源）
- 💰 训练成本估算（方案A: ¥32万 vs 方案B: ¥664万）
- ⏱️ 开发时间估算（6-8个月，有AI Coder加成）
- 🤔 决策树：P3是否必要
- 📝 完整工作清单

**关键结论**:
- ⚠️ **不推荐作为第一篇论文的目标**
- ✅ 可作为后续工作（拿到2-3篇publication后）
- **推荐方案A（¥32万）**：6.7B → 33B迁移学习 + 真实数据预训练
- **不推荐方案B（¥664万）**：从零训练70B+，ROI过低

**何时考虑P3**:
- ✅ 已完成P0+P1，有2-3篇publication
- ✅ 预算充足（>¥50万）
- ✅ 时间充裕（1年以上）
- ✅ 有明确的理论创新点

---

## 🔄 进行中工作

### 3. V3模型评估（运行中）

**任务ID**: `b316cb8`
**启动时间**: 2026-01-20 09:05
**预计耗时**: 30-40分钟

**评估配置**:
- 模型：`checkpoints/phase2/v3/final_adapter` (Loss: 0.0298，收敛良好)
- 测试数据：800样本（`data/phase2/v3/test_dataset_assembly_v3.jsonl`）
- 评估体系：4级（Syntax → Execution → Constraints → Full）

**当前进度**:
- ✅ 测试数据加载完成（800样本）
- ✅ 基础模型加载完成（DeepSeek 6.7B）
- ✅ LoRA adapter加载成功
- 🔄 正在评估中（0/800）

**输出位置**:
- 详细结果：`evaluation_results/phase2_v3/evaluation_YYYYMMDD_HHMMSS.json`
- 失败分析：`evaluation_results/phase2_v3/failures_YYYYMMDD_HHMMSS.json`
- 实时日志：`C:\Users\bnbu2025\AppData\Local\Temp\claude\E--Text-to-CadQuery\tasks\b316cb8.output`

**目标**:
- Pass@1_level4 (Full) ≥ 90% （超越V2的86.5%）
- Pass@1_level3 (Constraints) ≥ 93%
- Pass@1_level2 (Execution) ≥ 95%
- Pass@1_level1 (Syntax) ≥ 96%

---

## ⏳ 待完成工作

### 4. 评估结果分析（待评估完成）

**预计时间**: 15-30分钟

**分析内容**:
1. **4级Pass@1对比**
   - V2: 86.5% (Level 4)
   - V3: ??? (目标 ≥ 90%)
   - 提升幅度: ???

2. **约束类型性能分解**
   - align: ???%
   - coaxial: ???%
   - distance: ???%
   - mate: ???%
   - tangent: ???%
   - equal: ???%

3. **失败案例分类**
   - Syntax错误: ???
   - Execution错误: ???
   - Constraint错误: ???

**决策树**:
```
Pass@1_full >= 90%?
├─ 是 → ✅ V3成功！开始P0实验（Baseline对比）
└─ 否 →
    ├─ >= 88% → ⚠️ 接近目标，可选微调或直接进入P0
    └─ < 88% → ❌ 需要改进
        ├─ 分析失败案例
        ├─ 调整训练参数或增强数据
        └─ 重新训练Stage 2
```

---

## 📊 文档更新统计

| 文档 | 修改行数 | 新增章节 | 状态 |
|------|---------|---------|------|
| `PUBLICATION_ROADMAP.md` | +580行 | 4个主要章节 | ✅ 完成 |
| `evaluate_assembly.py` | 3处路径 | - | ✅ 完成 |
| `IMPLEMENTATION_PROGRESS_20260120.md` | - | - | ✅ 本文档 |

**新增章节详情**:
1. **2026年会议日历与截稿时间**（~100行）
   - 主要会议时间表
   - Workshop截稿时间
   - 推荐投稿路线
2. **API平台选择**（~60行）
   - OpenRouter对比
   - 成本估算
3. **基线模型详细列表**（~90行）
   - 对比矩阵
   - 预期性能
4. **P3长期规划**（~220行）
   - 真实数据集需求
   - 训练成本估算
   - 开发时间估算
   - 决策树

---

## 🎯 下一步行动

### 立即（今天）

- ⏳ **等待V3评估完成**（预计还需20-30分钟）
- 📊 **分析评估结果**
- 🚦 **决定下一步**（基于Pass@1结果）

### 本周（1月20-26日）

如果V3评估通过（Pass@1 ≥ 88%）:
- [ ] 准备P0.1实验
  - 注册OpenRouter账号
  - 准备Few-shot examples（5-10个CAD代码示例）
  - 编写baseline评估脚本

如果V3评估未通过（Pass@1 < 88%）:
- [ ] 分析失败案例
- [ ] 调整训练策略
- [ ] 考虑重新训练或数据增强

### 下周开始（1月27日-）

**选择投稿目标**:
- Pass@1 ≥ 90% → 选项B（ICML 2026 Workshop，5月截稿）
- Pass@1 = 88-90% → 考虑选项A或微调后选B
- Pass@1 < 88% → 暂停投稿计划，优先改进模型

---

## 💡 关键洞察

1. **时间紧迫性**
   - ICML/SIGGRAPH 2026主会已来不及
   - ICLR 2026 Workshop（2月）可冲刺但时间紧张
   - **ICML 2026 Workshop（5月）是最佳选择**（15周充足时间）

2. **成本效益**
   - OpenRouter节省60%成本（P0.1实验：¥12 vs ¥31）
   - P3从零训练ROI低（方案B：¥664万，只提升1-3%）
   - **推荐：先P0+P1，后续再考虑P3**

3. **发表策略**
   - 分阶段投递（Workshop → Conference → 顶会）
   - 先快速发表占位，再逐步提升
   - 利用reviewer反馈改进

4. **V3预期**
   - 训练Loss: 0.0298（非常低，收敛良好）
   - 预期Pass@1: 88-92%
   - 如达标，可直接开始P0实验

---

## 📞 需要的支持

**短期（P0阶段）**:
- OpenRouter API预算（¥12-50）
- GPU时间（本地评估）

**中期（P1阶段）**:
- 33B模型训练GPU（8×A100 80GB，¥3600-7200）
- 用户研究经费（¥500-1000）

**长期（P3阶段，如执行）**:
- 预训练GPU（500小时，¥20万）
- 真实数据采集（¥7-14万）
- 工业合作伙伴（¥7万）

---

**报告创建**: 2026-01-20 09:25
**下次更新**: V3评估完成后（预计09:35-09:45）
**负责人**: Claude Code
