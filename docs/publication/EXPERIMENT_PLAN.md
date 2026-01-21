# 实验计划详细方案

**文档目的**: 详细列出发表所需的每个实验的具体步骤
**状态**: Phase 2 V3训练中，准备启动P0实验
**更新日期**: 2026-01-20

---

## P0.1: 基线对比实验

### 实验1.1: GPT-4 Turbo对比

**目的**: 对比本方法 vs 最强闭源模型

**步骤**:

1. **准备测试数据** (半天)
   ```python
   # 使用Phase 2 V3测试集的前100个样本
   test_samples = load_jsonl("data/phase2/v3/test_dataset_assembly_v3.jsonl")[:100]
   ```

2. **设计Prompt** (1天)
   ```python
   # Few-shot prompt设计
   SYSTEM_PROMPT = """
   You are an expert CAD programmer. Generate CadQuery Python code for assemblies.
   Output format:
   {
     "parts": [...],
     "constraints": [...]
   }
   """

   # 包含3-5个few-shot示例
   FEW_SHOT_EXAMPLES = [...]
   ```

3. **批量调用API** (1-2天，取决于rate limit)
   ```python
   from openai import OpenAI

   client = OpenAI(api_key="...")
   results = []

   for sample in tqdm(test_samples):
       response = client.chat.completions.create(
           model="gpt-4-turbo-2024-04-09",
           messages=[
               {"role": "system", "content": SYSTEM_PROMPT},
               *few_shot_messages,
               {"role": "user", "content": sample["instruction"]}
           ],
           temperature=0.0,  # 确定性生成
           max_tokens=2048
       )
       results.append({
           "instruction": sample["instruction"],
           "ground_truth": sample["output"],
           "gpt4_output": response.choices[0].message.content
       })

   save_jsonl(results, "results/gpt4_comparison.jsonl")
   ```

4. **评估** (1天)
   ```python
   from src.phase2.evaluate_assembly import evaluate_sample

   stats = {
       "syntax_valid": 0,
       "execution_success": 0,
       "constraint_valid": 0,
       "full_correct": 0
   }

   for result in results:
       level = evaluate_sample(result["gpt4_output"])
       stats[level] += 1

   pass_at_1 = stats["full_correct"] / len(results)
   ```

5. **分析** (1天)
   - 对比本方法 vs GPT-4的Pass@1
   - 分析失败案例的差异
   - 统计显著性检验（McNemar's test）

**产出**:
- `results/gpt4_comparison.jsonl` (原始结果)
- `results/gpt4_analysis.md` (分析报告)
- 论文表格：对比表

**预算**: $50-$100 (100样本 x $0.03/样本 x 多次尝试)

---

### 实验1.2: Claude 3.5 Sonnet对比

**步骤**: 同实验1.1，使用Anthropic API

**关键差异**:
```python
from anthropic import Anthropic

client = Anthropic(api_key="...")
response = client.messages.create(
    model="claude-3-5-sonnet-20241022",
    max_tokens=2048,
    temperature=0.0,
    system=SYSTEM_PROMPT,
    messages=[...]
)
```

**预算**: $50-$100

---

### 实验1.3: CodeLlama对比

**目的**: 对比开源代码生成模型

**步骤**:

1. **下载模型** (1天，如果本地没有)
   ```bash
   # CodeLlama 7B或13B
   huggingface-cli download codellama/CodeLlama-7b-Instruct-hf
   ```

2. **推理** (1天)
   ```python
   from transformers import AutoTokenizer, AutoModelForCausalLM

   model = AutoModelForCausalLM.from_pretrained("codellama/CodeLlama-7b-Instruct-hf")
   tokenizer = AutoTokenizer.from_pretrained("codellama/CodeLlama-7b-Instruct-hf")

   # 与本方法相同的推理流程
   ```

3. **评估**: 同实验1.1

**产出**: 对比表一行

---

### 实验1.4: 无课程学习基线

**目的**: 证明课程学习的有效性

**步骤**:

1. **重新训练** (3-6小时)
   ```python
   # 直接在Phase 2 V3数据上训练，无Phase 1预热
   # 修改 train_lora_assembly_v3.py:
   # - 移除Stage 1
   # - Stage 2直接训练3 epochs
   ```

2. **对比**:
   - Loss曲线对比
   - 收敛速度
   - 最终Pass@1

**产出**:
- 训练曲线图
- 对比表

---

## P0.2: 消融实验

### 实验2.1: 课程学习消融

#### 2.1a: 不同混合比例

**假设**: 70% Phase1 + 30% Phase2 是最优的

**实验组**:
1. **Baseline**: 70/30 (已有)
2. **Variant 1**: 50/50
3. **Variant 2**: 80/20
4. **Variant 3**: 100/0 (纯Phase 1) → 0/100 (Phase 2)

**步骤**:
```python
# 修改 train_lora_assembly_v3.py 中的数据混合比例
def load_and_mix_datasets(phase1_path, phase2_path, phase1_ratio=0.5):
    ...
```

**训练**: 每个variant训练1次，3-6小时/次
**总时间**: 2-3天（可部分并行，如果有多GPU）

**评估**: 在相同测试集上评估Pass@1

**产出**:
- 表格：不同比例的性能对比
- 图表：学习曲线对比

#### 2.1b: 单阶段 vs 两阶段

**对比**:
- **两阶段** (当前): Stage 1 (1 epoch) → Stage 2 (3 epochs)
- **单阶段**: 直接训练4 epochs

**步骤**: 修改训练脚本，移除阶段划分

**产出**: 性能对比表

---

### 实验2.2: Neuro-Symbolic消融

**目的**: 证明Constraint Solver的价值

#### 2.2a: Pure LLM Baseline

**实验设计**:
- 让LLM直接生成最终装配代码（包含绝对坐标）
- 移除Constraint Solver

**数据准备**:
```python
# 将约束解算结果展平为坐标
# 例如:
# 原始: {"type": "align", "target": "hub_1", "reference": "shaft_1", ...}
# 展平: result_hub = (...).translate((x, y, z))

def flatten_constraints_to_code(assembly_json):
    # 执行约束求解
    final_positions = solve_constraints(assembly_json)

    # 生成包含坐标的代码
    code = generate_code_with_positions(final_positions)
    return code
```

**训练**: 在展平数据上训练1次

**评估**: 对比几何准确性（坐标误差）

**产出**:
- 性能对比：Pure LLM vs Neuro-Symbolic
- 误差分析：坐标误差分布图

#### 2.2b: 端到端神经网络

**实验设计**:
- 直接生成完整装配代码（一次生成，无两阶段）

**数据**: 合并零件代码和装配代码为单个target

**训练**: 1次

**产出**: 性能对比表

---

### 实验2.3: 约束类型消融

**目的**: 分析每种约束类型的重要性

**实验设计**:
- 逐个移除约束类型，观察性能下降

**实验组**:
1. Full model (7种约束)
2. w/o coaxial
3. w/o distance
4. w/o mate
5. w/o tangent
6. w/o equal
7. Minimal (只有align)

**步骤**:
```python
# 过滤数据集，移除特定约束类型的样本
def filter_dataset(samples, excluded_constraint_types):
    return [s for s in samples
            if not any(c["type"] in excluded_constraint_types
                      for c in json.loads(s["output"])["constraints"])]
```

**训练**: 每个variant 1次（可复用部分checkpoint）

**评估**: 在**所有约束类型**的测试集上评估（不过滤）

**产出**:
- 表格：移除每种约束后的性能下降
- 图表：约束类型重要性排序

---

### 实验2.4: 数据规模消融

**目的**: 分析数据量对性能的影响

**实验组**:
1. 25% 数据 (1000样本)
2. 50% 数据 (2000样本)
3. 75% 数据 (3000样本)
4. 100% 数据 (4000样本)

**步骤**:
```python
# 随机采样不同比例的数据
import random
random.seed(42)

full_data = load_jsonl("data/phase2/v3/train_dataset_assembly_v3.jsonl")
for ratio in [0.25, 0.50, 0.75]:
    subset = random.sample(full_data, int(len(full_data) * ratio))
    save_jsonl(subset, f"data/phase2/v3/train_subset_{ratio}.jsonl")
```

**训练**: 每个subset 1次

**评估**: 相同测试集

**产出**:
- 学习曲线（数据量 vs 性能）
- 拟合曲线预测饱和点

---

## P0.3: 真实案例测试

### 实验3.1: 真实需求收集

**目标**: 50-100个真实CAD需求

**来源1: 工程论坛爬取** (2-3天)

**网站**:
- GrabCAD Community
- Eng-Tips Forums
- Reddit r/SolidWorks, r/Fusion360

**爬虫脚本**:
```python
import requests
from bs4 import BeautifulSoup

def scrape_grabcad_questions():
    base_url = "https://grabcad.com/questions"
    questions = []

    for page in range(1, 10):  # 10页
        response = requests.get(f"{base_url}?page={page}")
        soup = BeautifulSoup(response.text, 'html.parser')

        for question in soup.find_all('div', class_='question'):
            title = question.find('h3').text.strip()
            description = question.find('div', class_='body').text.strip()

            questions.append({
                "source": "grabcad",
                "title": title,
                "description": description
            })

    return questions
```

**人工筛选**:
- 过滤无关问题（软件使用、非设计问题）
- 提取装配需求（至少2个零件）
- 标准化描述

**来源2: GitHub开源项目** (2-3天)

**方法**:
```bash
# 搜索CadQuery项目
gh search repos "cadquery" --language Python --stars ">10"

# 分析README和代码注释
# 提取设计需求描述
```

**来源3: 人工编写** (2-3天)

**参考**:
- 机械设计手册
- 经典装配案例（齿轮箱、泵、阀门）
- 工程师访谈

**产出**:
- `data/real_world/real_requirements.jsonl` (50-100个)
- 每个需求包含：
  - 原始描述
  - 标准化描述
  - 来源
  - 难度标签
  - 预期零件数

---

### 实验3.2: 真实数据评估

**步骤**:

1. **模型推理** (1天)
   ```python
   real_samples = load_jsonl("data/real_world/real_requirements.jsonl")

   for sample in real_samples:
       output = model.generate(sample["description"])
       sample["model_output"] = output

   save_jsonl(real_samples, "results/real_world_predictions.jsonl")
   ```

2. **自动评估** (半天)
   ```python
   # Level 1-3自动评估
   for sample in real_samples:
       try:
           plan = validate_assembly_json(sample["model_output"])
           sample["level1"] = "pass"

           assembly = execute_assembly(plan)
           sample["level2"] = "pass"

           if verify_constraints(assembly, plan):
               sample["level3"] = "pass"
       except Exception as e:
           sample["error"] = str(e)
   ```

3. **人工评估** (3-5天)
   - 招募2-3名机械工程师
   - 评估每个生成结果的质量（1-5分）
   - 评估维度：
     - 是否满足需求
     - 几何合理性
     - 参数合理性
     - 代码可读性

4. **失败模式分析** (1天)
   ```python
   # 分类错误类型
   error_types = {
       "parsing_error": [],
       "constraint_error": [],
       "geometry_error": [],
       "requirement_misunderstanding": []
   }

   for sample in failed_samples:
       error_type = categorize_error(sample)
       error_types[error_type].append(sample)
   ```

**产出**:
- 真实数据Pass@1: XX%
- 失败模式分类统计
- 真实 vs 合成数据性能gap分析

---

### 实验3.3: 案例研究 (可选)

**选择标准**:
- 代表性强（覆盖不同装配类型）
- 难度分层（简单、中等、困难各2个）
- 有对比价值（基线方法也能尝试）

**案例**:
1. 简单：轴承座装配
2. 简单：法兰连接
3. 中等：齿轮减速器
4. 中等：柱塞泵
5. 困难：汽车悬挂系统
6. 困难：机械臂关节

**每个案例**:
- 需求描述
- 本方法生成结果
- GPT-4生成结果
- Claude生成结果
- 人类设计（如果有）
- 3D渲染对比图
- 详细分析（1-2页）

**产出**:
- 6个案例研究（论文附录或独立技术报告）
- 高质量3D可视化图

---

## P0.4: 人类评估

### 实验4.1: 招募评估者

**需求**: 10-20名机械工程师或CAD用户

**招募渠道**:
1. 校内：机械工程系学生/教师
2. 在线平台：Prolific, MTurk (需筛选CAD经验)
3. 社交媒体：LinkedIn, 工程师社群

**筛选标准**:
- 至少1年CAD使用经验
- 熟悉装配设计
- 通过资格测试（识别5个CAD模型）

**奖励**: $20-$50/小时

---

### 实验4.2: 评估任务设计

**任务**: 评估30个装配生成结果

**来源**:
- 10个来自测试集（合成数据）
- 10个来自真实需求
- 10个由多个方法生成（盲测）

**评估界面**:
```
需求描述: [文本]
生成的代码: [可折叠显示]
3D可视化: [交互式查看器]

请评估：
1. 几何准确性 (1-5): ☆☆☆☆☆
   （是否正确实现了描述的几何特征？）

2. 装配合理性 (1-5): ☆☆☆☆☆
   （零件之间的装配关系是否合理？）

3. 参数合理性 (1-5): ☆☆☆☆☆
   （尺寸参数是否符合工程常理？）

4. 代码可读性 (1-5): ☆☆☆☆☆
   （代码是否清晰易懂？）

5. 整体可用性 (1-5): ☆☆☆☆☆
   （是否可以直接使用或仅需小修改？）

6. 自由评论: [文本框]
```

---

### 实验4.3: 对比评估

**任务**: A/B测试本方法 vs 基线

**设计**:
- 每个需求，展示2个生成结果（随机顺序，盲测）
- 评估者选择更好的一个
- 20个需求 x 10名评估者 = 200次对比

**分析**:
```python
# 胜率统计
win_rate = count(prefer_ours) / count(total)

# Cohen's Kappa (评估者一致性)
from sklearn.metrics import cohen_kappa_score
kappa = cohen_kappa_score(rater1_scores, rater2_scores)
```

**产出**:
- 本方法 vs GPT-4: 胜率 XX%
- 本方法 vs Claude: 胜率 XX%
- 评估者间一致性: Kappa = XX

---

## P1.1: 扩展到更大模型

### 实验5.1: DeepSeek 33B

**环境需求**:
- GPU: 2x A100 80GB 或 4x A100 40GB
- 时间: 1-2天训练

**步骤**:

1. **下载模型** (半天)
   ```bash
   huggingface-cli download deepseek-ai/deepseek-coder-33b-instruct --local-dir models/deepseek-coder-33b-instruct
   ```

2. **修改训练脚本** (半天)
   ```python
   # train_lora_assembly_v3.py
   MODEL_PATH = "models/deepseek-coder-33b-instruct"

   # 可能需要调整LoRA配置
   LORA_CONFIG = LoraConfig(
       r=16,  # 或增加到32
       lora_alpha=32,
       ...
   )

   # 可能需要减小batch size
   TRAINING_CONFIG["per_device_train_batch_size"] = 2  # 从4减到2
   TRAINING_CONFIG["gradient_accumulation_steps"] = 8  # 从4增到8
   ```

3. **训练** (1-2天)
   ```bash
   python src/phase2/train_lora_assembly_v3.py --version v3 --model models/deepseek-coder-33b-instruct
   ```

4. **评估** (半天)
   ```bash
   python src/phase2/evaluate_assembly.py --version v3 --model checkpoints/phase2/v3_33b/final_adapter
   ```

5. **对比分析** (半天)
   - 6.7B vs 33B性能
   - Loss曲线对比
   - 参数效率分析

**产出**:
- 33B模型checkpoint
- 性能对比表
- 论文section: Model Scaling

**预算**: $500-$1000 (云GPU)

---

### 实验5.2: Llama 3 70B (可选)

**目的**: 对比不同base model

**步骤**: 类似5.1，使用Meta Llama 3 70B

**挑战**:
- 需要更多GPU（4-8x A100）
- 可能需要全参数微调（LoRA可能不够）

**产出**: 跨模型对比

**预算**: $1000-$2000

---

## P1.2: 强化学习 (Phase 4)

### 实验6.1: 物理仿真集成

**工具选择**: FEniCS (开源FEM求解器)

**步骤**:

1. **安装FEniCS** (1天)
   ```bash
   conda install -c conda-forge fenics
   ```

2. **实现CAD → FEM转换** (2-3天)
   ```python
   def cad_to_fem(cad_model):
       # 导出为mesh
       mesh = cad_model.exportStl()

       # 转换为FEniCS格式
       fem_mesh = convert_stl_to_fenics(mesh)

       return fem_mesh
   ```

3. **定义仿真任务** (2-3天)
   ```python
   class StressSimulation:
       def __init__(self, mesh):
           self.mesh = mesh

       def apply_load(self, force_vector, point):
           # 定义边界条件
           ...

       def solve(self):
           # FEM求解
           ...
           return stress_distribution

       def get_max_stress(self):
           return max(self.stress_distribution)
   ```

4. **批量测试** (1天)
   ```python
   # 在100个生成的装配上运行仿真
   for assembly in generated_assemblies:
       sim = StressSimulation(assembly)
       max_stress = sim.get_max_stress()

       if max_stress > material_yield_strength:
           print(f"Assembly {assembly.id} fails under stress")
   ```

**产出**:
- CAD-FEM pipeline
- 100个装配的仿真结果
- 失败案例分析

---

### 实验6.2: 奖励函数设计

**目标**: 设计多维度奖励函数

**组件**:

1. **几何正确性奖励**
   ```python
   def geometry_reward(generated, target):
       # Chamfer Distance
       cd = chamfer_distance(generated.points, target.points)
       return -cd  # 距离越小，奖励越高
   ```

2. **装配可行性奖励**
   ```python
   def assembly_reward(assembly):
       # 检查干涉
       interference = check_interference(assembly)
       if interference > 0:
           return -10.0  # 惩罚

       # 检查约束满足
       constraint_satisfied = verify_constraints(assembly)
       if constraint_satisfied:
           return +5.0
       else:
           return -5.0
   ```

3. **结构强度奖励**
   ```python
   def strength_reward(assembly):
       max_stress = simulate_stress(assembly)
       yield_strength = 250  # MPa, steel

       if max_stress > yield_strength:
           return -10.0  # 失效
       else:
           safety_factor = yield_strength / max_stress
           return math.log(safety_factor)  # 安全系数越高，奖励越高
   ```

4. **代码质量奖励**
   ```python
   def code_quality_reward(code):
       # Pylint score
       score = pylint.run(code)
       return score / 10.0
   ```

5. **综合奖励**
   ```python
   def total_reward(generated, target):
       r_geo = geometry_reward(generated, target)
       r_asm = assembly_reward(generated)
       r_str = strength_reward(generated)
       r_code = code_quality_reward(generated.code)

       # 加权组合
       return 0.4 * r_geo + 0.3 * r_asm + 0.2 * r_str + 0.1 * r_code
   ```

**实验**: 在100个样本上测试奖励函数相关性
- 计算奖励 vs 人类评分的相关系数
- 调整权重以最大化相关性

**产出**:
- 奖励函数实现
- 相关性分析报告

---

### 实验6.3: GRPO训练

**算法**: Group Relative Policy Optimization

**步骤**:

1. **实现GRPO** (1周)
   ```python
   class GRPO:
       def __init__(self, policy_model, reward_fn):
           self.policy = policy_model
           self.reward_fn = reward_fn

       def sample_group(self, prompt, group_size=4):
           # 采样多个候选
           candidates = []
           for _ in range(group_size):
               output = self.policy.generate(prompt)
               reward = self.reward_fn(output, prompt)
               candidates.append((output, reward))
           return candidates

       def compute_advantages(self, candidates):
           # 组内相对优势
           rewards = [r for _, r in candidates]
           mean_reward = np.mean(rewards)
           advantages = [r - mean_reward for r in rewards]
           return advantages

       def update_policy(self, prompts, batch_size=16):
           for batch in batched(prompts, batch_size):
               loss = 0
               for prompt in batch:
                   candidates = self.sample_group(prompt)
                   advantages = self.compute_advantages(candidates)

                   for (output, reward), advantage in zip(candidates, advantages):
                       # Policy gradient
                       log_prob = self.policy.log_prob(output, prompt)
                       loss -= log_prob * advantage

               loss.backward()
               self.optimizer.step()
   ```

2. **在线生成训练数据** (1-2周训练)
   ```python
   grpo = GRPO(trained_model, total_reward)

   prompts = generate_diverse_prompts(1000)  # 在线生成新prompts

   for iteration in range(10):  # 10轮迭代
       grpo.update_policy(prompts)

       # 评估
       pass_at_1 = evaluate(grpo.policy)
       print(f"Iteration {iteration}: Pass@1 = {pass_at_1}")
   ```

3. **对比SFT vs RL** (1天)
   - SFT模型 (已有)
   - RL微调后模型
   - 在测试集上对比性能

**产出**:
- GRPO训练代码
- RL训练曲线
- SFT vs RL性能对比表
- 论文section: Reinforcement Learning

**时间**: 3-4周
**预算**: $1000-$2000 (GPU)

---

## 时间表汇总

### 快速发表路线 (6-8周)

```
Week 1:     P0.1 基线对比 (GPT-4, Claude, CodeLlama)
Week 2:     P0.2 消融实验 (课程学习, Neuro-Symbolic)
Week 3:     P0.3 真实案例收集
Week 4:     P0.3 真实案例测试 + P0.4 人类评估启动
Week 5:     P0.4 人类评估完成 + 论文outline
Week 6:     论文初稿撰写 (Method + Experiments)
Week 7:     论文初稿完成 (Results + Discussion)
Week 8:     导师审阅 + 修改 + 提交
```

**可投递**: Workshop (ICLR 2026-02 或 NeurIPS 2026-10)

---

### SIGGRAPH路线 (3-4个月)

在快速路线基础上增加：

```
Month 3:    P1.1 (33B模型) + P1.3 (复杂装配)
            同时进行用户研究 (P2.3)
Month 4:    P1.4 (数据集发布) + Demo视频制作
            论文扩展和润色
```

**可投递**: SIGGRAPH Asia 2026 (2026-05) 或 CVPR 2027 (2026-11)

---

### 顶会路线 (5-6个月)

在SIGGRAPH路线基础上增加：

```
Month 5:    P1.2 (RL) + P2.1/P2.2 (部分自定义架构/理论)
Month 6:    论文多轮审阅和修改
```

**可投递**: NeurIPS 2026 (2026-05) 或 ICLR 2027 (2026-09)

---

## 实验优先级建议

### 必须做 (P0)

无论投哪个会议，都必须完成：
- ✅ P0.1.1: GPT-4对比
- ✅ P0.1.2: Claude对比
- ✅ P0.2.1: 课程学习消融
- ✅ P0.2.2: Neuro-Symbolic消融
- ✅ P0.3: 真实案例测试 (至少50个)

### 高优先级 (强烈推荐)

显著提升论文质量：
- ⭐ P0.1.4: 无课程学习基线
- ⭐ P0.2.3: 约束类型消融
- ⭐ P0.2.4: 数据规模消融
- ⭐ P0.4: 人类评估 (至少10人)

### 中优先级 (加分项)

如果时间允许：
- ⭐ P0.1.3: CodeLlama对比
- ⭐ P0.3.3: 案例研究 (5个)
- ⭐ P1.1: 33B模型
- ⭐ P1.4: 数据集发布

### 低优先级 (可选)

论文可以不包含，但后续工作可以做：
- P1.2: 完整RL (可以用preliminary results)
- P1.3: 更复杂装配
- P2.1: 自定义架构
- P2.2: 理论分析
- P2.3: 用户研究

---

**文档版本**: 1.0
**更新频率**: 每完成一个实验后更新
**下次更新**: Week 2

**作者**: Claude Code
**项目**: Text-to-CadQuery Experiment Plan
