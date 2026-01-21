# DeepSeek-6.7B 推理加速与部署优化方案（Phase 2）

> 目标：在保持当前精度的前提下，将单样本推理时间从 ~10.9s 降到 3–5s 量级，并支持小批量高吞吐推理，为大规模评测与生产部署做准备。

---

## 1. 现状与瓶颈

- **当前配置**：
  - 模型：DeepSeek Coder 6.7B + LoRA Adapter（Phase 2 V3 最终模型）。
  - 硬件：RTX 4090D 48GB，Windows。
  - 推理方式：Transformers 标准 `generate`，单样本串行推理。
- **观测性能**（来自评测日志与总结）：
  - 单样本推理时间：约 **10.9 s**。
  - 100 样本评测总耗时：18 分 06 秒。
- **瓶颈猜测**：
  - 单批次、无 KV-cache 复用、Python 侧开销大。
  - 未使用高性能推理引擎（vLLM / TensorRT-LLM / AWQ 等）。

---

## 2. 优化目标与优先级

### 2.1 量化目标（短期）

- **P0 目标（低风险）**：
  - 单样本时间：从 10.9 s 降到 ≈ 5–7 s。
  - 小批量推理（batch=4）：平均 < 3 s/样本。
  - 要求：**精度下降 < 1%（绝对值）**。

### 2.2 进阶目标（中期）

- **P1 目标（中等风险）**：
  - 单样本时间：≈ 2–4 s。
  - 批量推理：100 样本 < 3 分钟。
  - 可能需要：vLLM 引擎 + INT4/INT8 量化。

---

## 3. 路线一：基于 Transformers 的轻量级优化（P0）

> 不更换框架，只在现有代码基础上做“低风险改造”，适合作为第一步。

### 3.1 启用 CPU offload 与 torch.compile（可选）

- 针对 4090D 显存充足的情况，主要收益来自 **torch.compile** 与更合理的 `torch.set_grad_enabled(False)` 设置。

基本思路：

1. **推理时彻底关闭梯度**：
   - 确保不再有 LoRA 训练残留配置。
2. 试验 `torch.compile`（仅在 PyTorch 2+，且编译时间可接受时启用）：
   - 对 decoder 部分进行编译加速。

（实现可在 `src/phase2/evaluate_assembly.py` 中封装一个专用的 `load_inference_model()`，并保证只在主进程初始化一次。）

### 3.2 启用 KV Cache 与合理的 `max_new_tokens`

- 确保在 `generate` 中开启 KV-cache（Transformers 默认开启，但需避免无效的 `past_key_values` 清除）。
- 根据装配任务的实际输出长度，将 `max_new_tokens` 从保守值（如 512）收紧到 **合适区间（256–384）**，避免无意义浪费。

### 3.3 小批量推理（batch=4）

- 修改评测脚本，将当前的“逐样本调用”改为“按 batch 组织输入”：
  - 例如每次处理 4 条指令，统一 padding，再调用一次 `generate`。
  - 评估：
    - 吞吐量（samples/sec）显著提升。
    - 单样本平均延迟略有增加但可接受。

预计收益：整体 **1.5–2× 加速**，实现成本很低。

---

## 4. 路线二：量化（INT8 / INT4）（P0–P1）

> 在不明显损伤精度的前提下，通过权重量化降低带宽与显存占用，提升推理速度。

### 4.1 INT8 量化（优先）

- 工具选择：
  - Hugging Face `bitsandbytes`（8-bit quantization）或  
  - Transformers 原生 `load_in_8bit=True`。
- 适用场景：
  - 单机 4090D，显存充足，主要目标是**减轻内存带宽压力**。

实施步骤（高层）：
- 只对 **base model** 做 INT8 量化，LoRA Adapter 仍保留 FP16 / BF16。
- 在加载时使用：
  - `load_in_8bit=True` + `device_map="auto"`。

风险控制：
- 先在 **50 样本 mini 集** 上对比 Level 4 Pass@1，若下降 < 1%，再推广到完整评测。

### 4.2 INT4 / GPTQ / AWQ（可选，中期）

- 若 INT8 提升有限，可尝试更激进的 INT4 方案（如 AWQ / GPTQ），但需要：
  - 额外离线校准过程。
  - 更复杂的部署代码。
- 推荐将此放到 **P1 阶段**，在 P0 方案稳定后再投入时间。

预计收益：视实现方式，**1.5–3× 加速**。

---

## 5. 路线三：高性能推理引擎（vLLM 优先）（P1）

> 替换当前 Transformers 推理为 vLLM（或类似引擎），获得更高并发与吞吐。

### 5.1 vLLM 迁移方案

- 优先考虑在 **Linux 环境** 上部署 vLLM：
  - Windows 支持相对不稳定，可考虑 WSL2 或远程 Linux 服务器。
- 步骤概览：
  1. 将 DeepSeek 6.7B + LoRA 合并导出为一个可直接推理的权重（必要时）。  
  2. 按 vLLM 要求组织模型目录结构。  
  3. 启动 vLLM server（OpenAI 兼容 API）。  
  4. 在现有评测脚本中，改为通过 HTTP 调用本地 vLLM 服务。  

### 5.2 批量与流式生成

- 利用 vLLM 的批量调度，统一管理多请求并发。  
- 可为未来“交互式装配设计助手”预留流式输出能力。  

预计收益：在大批量评测场景下，可再获得 **2–4× 吞吐提升**。

---

## 6. 评估与回归测试计划

为确保优化不破坏当前已经取得的指标，需要一个简单的“性能 + 精度回归”流程。

### 6.1 性能测试

- 数据集：`data/phase2/v3/test_dataset_assembly_v3.jsonl` 的前 100 样本。  
- 指标：
  - 总耗时（wall-clock time）。  
  - 平均每样本耗时。  
  - GPU 利用率（可选，使用 `nvidia-smi` 抽样）。  

### 6.2 精度回归

- 使用现有四级评测工具：
  - Level 1–4 Pass@1。  
- 要求：
  - 任一优化方案在 100 样本上 Level 4 Pass@1 下降 **不超过 1–2 个样本**。  

---

## 7. 时间预估与优先级建议

**阶段划分：**

1. **P0（1–2 天）**  
   - 整理并实现：
     - 批量推理（batch=4）。  
     - 更合理的 `max_new_tokens`。  
   - 在 100 样本上做性能 + 精度回归。  

2. **P0+（2–4 天）**  
   - 尝试 INT8 量化加载。  
   - 在 mini 集与 100 样本上验证精度影响。  

3. **P1（1–2 周，Linux 服务器可用时）**  
   - 搭建 vLLM 环境，迁移模型。  
   - 改造评测脚本为 HTTP 调用。  
   - 完成一次完整 Phase 2 V3 评测的“加速版”运行。  

---

## 8. 产出与论文可写点

- 可以在论文中加入一个“小节”专门讨论：
  - 本地小模型的**吞吐–成本曲线** vs 商业 API。  
  - 简单图表展示：
    - 每样本推理时间（优化前/后，DeepSeek vs Qwen3）。  
    - 10k/100k 样本下的累计成本对比。  
- 论述要点：

> “With careful engineering (batching, quantization, and optimized inference engines), a fine-tuned 6.7B local model not only matches the accuracy of a 30B API model, but also offers competitive latency and essentially zero marginal cost, making it a practical choice for large-scale deployment.”

