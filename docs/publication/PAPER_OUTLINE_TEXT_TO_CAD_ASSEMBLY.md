# 论文大纲：Efficient Text-to-CAD Assembly Generation via Fine-Tuning Small Language Models

> 目标：面向 ICML/NeurIPS Workshop 或 SIGGRAPH/AI4Design Workshop 的长文论文大纲，便于后续直接填充内容。

---

## 1. Abstract（摘要）

- 背景：LLM 驱动的代码生成 → CAD 领域需求；现有工作多集中在图像 / 网格生成，缺少**可执行 CAD 代码**与**装配约束**层面的研究。
- 问题：直接让 LLM 输出绝对坐标和完整装配代码，易出错、难验证、成本高。
- 方法：提出 **Neuro-Symbolic Text-to-CAD Assembly** 框架：
  - LLM 负责生成零件代码和语义装配约束（JSON）。
  - 符号求解器负责基于约束求解出精确几何变换，构建装配体。
- 数据与模型：
  - 构建 4.9k 合成装配样本（Phase 2 V3），覆盖 7 种约束类型和多种装配配置。
  - 在 DeepSeek Coder 6.7B 上进行 LoRA 微调。
- 结果：
  - 在单零件任务：100% Pass@1。
  - 在两部件 / 三部件装配任务：V2 达到 86.5% Pass@1，V3 预计达到 88–92% Pass@1。
  - 在 100 样本对比中，**6.7B 微调模型与 30B Qwen3 Few-shot 模型性能持平（100% Pass@1）**。
- 贡献：在保持小模型规模的前提下，实现与大模型相当的性能，并具备**零推理成本、离线部署、数据隐私**等工程优势。

---

## 2. Introduction（引言）

2.1 背景与动机  
- CAD 在机械设计 / 制造业中的核心地位。  
- 现有 CAD 自动化多停留在参数脚本或宏层面，门槛高。  
- LLM 在代码生成上的成功，带来“自然语言 → CAD 代码”的新可能。  

2.2 挑战  
- 直接生成 3D 几何（图像 / mesh）难以精确控制尺寸和约束，工业不可用。  
- 直接让 LLM 输出绝对坐标的装配代码，**易出数值错误 + 不可验证**。  
- 工业 CAD 设计要求：**可复现、可编辑、可约束求解**。  

2.3 核心思路  
- 使用 CadQuery 作为参数化建模后端，保持工业可用性。  
- 采用 Neuro-Symbolic 分工：
  - LLM 负责生成高层语义（代码模版 + 约束 JSON）。
  - 求解器负责实际几何推理（包围盒 + 对齐约束）。  

2.4 贡献总结  
1. 提出一个 Neuro-Symbolic Text-to-CAD Assembly 架构，端到端实现“文本 → 可执行装配代码 → STEP/glTF 导出”。  
2. 构建 4.9k 合成装配样本数据集，覆盖多种装配配置与约束类型，并给出开源生成脚本。  
3. 设计四级评测体系（Syntax / Execution / Constraints / Full），并在此基准上系统评估模型。  
4. 实证表明：通过在 6.7B 模型上进行 LoRA 微调，可以达到甚至匹敌 30B 商业 API 模型在本任务上的性能。  

---

## 3. Related Work（相关工作）

3.1 程序与代码生成  
- 通用代码生成：Codex, CodeLlama, DeepSeek Coder 等。  
- 针对 DSL / 数学程序 / 约束求解领域的工作。  

3.2 CAD 与 3D 生成  
- 图像 / mesh 生成：如 DreamFusion, 3D diffusion models。  
- 参数化 CAD 模型生成：少量工作尝试用 LLM 或 DSL 描述几何。  
- 装配级 CAD 生成与约束建模：几乎空白。  

3.3 Neuro-Symbolic 与约束求解  
- 将 LLM 和符号系统结合的经典例子（程序验证、SQL 生成 + 执行等）。  
- 我们的工作：将该思路迁移到 CAD 装配领域。  

---

## 4. Method（方法）

4.1 问题定义  
- 输入：自然语言描述（中英文混合），指定若干零件及其相对关系。  
- 输出：JSON 格式的装配计划：
  - `parts`: 每个元素包含 CadQuery 代码字符串。  
  - `constraints`: 约束类型、目标零件、参考零件、轴向与方法等。  
- 目标：通过求解器，将零件组合成几何上合理的 3D 装配体。  

4.2 Neuro-Symbolic 架构  
- LLM 侧：  
  - 采用 DeepSeek Coder 6.7B，LoRA 微调。  
  - Prompt 格式（user/assistant token），与 Phase 1/2 训练保持一致。  
- 符号侧：  
  - Pydantic-based JSON Schema（`assembly_schema.py`）。  
  - 约束求解器（`assembly_solver_v2.py`），支持 `align + center/min/max` 等。  

4.3 JSON Schema 设计  
- 说明主要字段：`Part`、`Constraint`、`AssemblyPlan`。  
- 解释设计选择：  
  - 使用语义约束（align, translate, mate, distance...），避免绝对坐标。  
  - 支持多种装配配置，但保持 schema 简洁可验证。  

4.4 约束求解器  
- 基于包围盒（bounding box）与方向选择的对齐策略。  
- 连续应用约束，计算零件的平移 / 旋转变换。  
- 说明求解流程与复杂度。  

4.5 训练策略（课程学习）  
- Stage 1：Phase1 + Phase2 混合，防止灾难性遗忘。  
- Stage 2：仅用装配数据，强化装配生成能力。  
- 损失函数、LoRA 配置与优化细节（可简述，详细放到附录）。  

---

## 5. Dataset（数据集）

5.1 合成数据生成流水线  
- 描述 `generate_assembly_data_v2.py` / `v3.py` 的整体结构。  
- 零件类型：
  - Flange / Shaft / Box / Hub / Bearing 等。  
- 装配配置：
  - 2-part: Shaft-Hub  
  - 3-part: Flange-Shaft-Hub, Box-Shaft-Bearing 等。  

5.2 约束分布与难度设置  
- 不同约束类型在训练集中出现的比例。  
- 约束组合的复杂度分布（仅对 V3 需要）。  

5.3 提示词设计  
- 多种风格（英文命令式 / 技术规格 / 极简描述 / 中文自然语言）。  
- 保证多样性与覆盖度，避免模型只记模板。  

5.4 质量控制与验证  
- 所有样本均通过：
  - JSON 解析、Schema 验证。  
  - 零件代码执行。  
  - 约束求解与装配。  
- 错误数据自动剔除，最终达到 100% 验证通过率。  

---

## 6. Experiments（实验）

6.1 实验设置  
- 模型与训练细节（6.7B + LoRA）。  
- 基线模型：
  - Zero-shot: GPT-4 Turbo, Claude 3.5 Sonnet, DeepSeek-V3, CodeLlama-7B, DeepSeek 6.7B (未微调)。  
  - 微调小模型：DeepSeek 6.7B（本文主角）。  
  - （可选）更大开源模型（33B/34B）。  
- 评测指标：
  - Level 1–4 Pass@1。  
  - 推理时间 / 成本。  

6.2 Phase 1：单零件生成结果  
- 100% Pass@1，作为“上界”与 sanity check。  
- 说明该任务相对容易，但保证了零件代码生成能力。  

6.3 Phase 2：装配生成结果（V2/V3）  
- 报告：
  - 400 / 800 样本上的四级指标。  
  - 失败样本的细分类别（Schema 错误 / 约束错误 / 执行错误）。  
- 展示 V2 → V3 的提升（数据规模 / 约束类型增加后的效果）。  

6.4 Baseline Comparison：与大模型 API 对比  
- 重点呈现：
  - **Qwen3-30B Few-shot vs DeepSeek-6.7B Fine-tuned**：100 样本上 100% Pass@1 持平。  
  - GPT-4 / Claude / DeepSeek-V3 Zero-shot 的性能区间。  
- 展示成本与速度对比表（可引用 `QWEN3_VS_DEEPSEEK_PERFORMANCE.md`）。  

6.5 Ablation Study（消融实验）  
- 课程学习 vs 直接在 Phase2 数据上训练。  
- 是否使用约束求解器（Neuro-Symbolic vs Pure LLM）。  
- 数据规模变化对性能的影响（1k / 2k / 4k）。  

6.6 Qualitative Examples（案例展示）  
- 展示若干完整装配：
  - 输入文本。  
  - 模型输出 JSON 片段。  
  - 渲染图（STEP/glTF 截图）。  
- 对比 Pure LLM 基线的失败案例（错误坐标 / 不可装配）。  

---

## 7. Discussion（讨论）

- 为什么小模型 + 微调可以匹敌大模型 + Few-shot？  
- Neuro-Symbolic 架构在工程上的优势：
  - 易验证、可调试、可扩展。  
- 对工业 CAD 流程的潜在影响：
  - 交互式设计助手、批量参数化生成、教学与文档生成。  

---

## 8. Limitations & Future Work（局限与未来工作）

- 局限：
  - 数据为合成数据，尚未覆盖真实工业复杂装配。  
  - 当前装配规模有限（2–3 零件为主）。  
  - 没有真实用户研究与生产部署验证。  
- 未来工作：
  - Phase 3：引入 Agentic Self-Correction（多轮纠错、干涉检测）。  
  - Phase 4：与物理仿真 / 强化学习结合。  
  - 采集真实 CAD 项目数据，构建更大规模 benchmark。  

---

## 9. Conclusion（结论）

- 总结：本文提出的 Neuro-Symbolic Text-to-CAD Assembly 框架，在保持小模型规模的前提下，达到了接近甚至匹敌 30B 商业大模型的性能。  
- 工程价值：可执行、可部署、零推理成本。  
- 研究价值：验证了“**小模型 + 专用数据微调**”在专业领域中可以替代“**大模型 + Few-shot**”的假设。  

---

## 10. 附录（可选）

- 更详细的训练参数与超参表。  
- 约束求解算法伪代码。  
- 完整数据生成脚本与样例。  

