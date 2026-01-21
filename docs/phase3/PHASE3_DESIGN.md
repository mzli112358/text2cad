# Phase 3: Agentic Self-Correction Architecture

**目标**: 通过多智能体协作和自我修正循环，将装配生成成功率从90.5%提升至>95%

**创建日期**: 2026-01-20
**当前状态**: 设计中

---

## 动机

### Phase 2 性能分析

**当前成绩** (V3模型，800测试样本):
```
Level 1 (Syntax):     800/800 (100.0%) ✅
Level 2 (Execution):  764/800 (95.5%)  ✅
Level 3 (Constraint): 724/800 (90.5%)  ✅
Level 4 (Full):       724/800 (90.5%)  ✅
```

**失败模式分析** (76个失败样本):
1. **Schema验证错误** (47.4%, 36/76样本)
   - 症状: `mate`约束缺少必需字段
   - 示例: 缺少 `target_face` 和 `reference_face`
   - 根因: 模型在3部件装配时偶尔遗漏字段

2. **执行错误** (剩余40/76样本)
   - 代码语法错误
   - CadQuery运行时错误
   - 约束求解失败

**关键洞察**:
- ❌ 单次生成无法达到100%成功率（即使训练4000样本）
- ✅ 大多数错误都是**可修复的格式问题**
- ✅ 需要**反馈循环**来检测和修正错误

---

## 系统架构

### 核心设计理念

**Neuro-Symbolic + Agentic Reasoning**:
```
1. LLM生成初始解决方案 (神经网络部分)
2. 确定性验证器检测错误 (符号系统部分)
3. LLM基于错误信息修正 (强化学习式反馈)
4. 迭代直到成功或达到最大次数
```

### 三智能体协作

```
┌─────────────────────────────────────────────────────────────┐
│                    User Prompt                              │
│      "Create assembly: flange, shaft, hub"                  │
└──────────────────┬──────────────────────────────────────────┘
                   │
                   ▼
          ┌────────────────────┐
          │  Architect Agent   │  ← 高层规划
          │  (Phase 3 新增)     │
          └────────┬───────────┘
                   │ Assembly Plan (JSON)
                   ▼
          ┌────────────────────┐
          │  Generator Model   │  ← 基于Phase 2训练的模型
          │  (Phase 2 模型)     │
          └────────┬───────────┘
                   │ Generated JSON
                   ▼
          ┌────────────────────┐
          │ Validation Agent   │  ← 多层验证
          │  (Phase 3 新增)     │
          └────────┬───────────┘
                   │
         ┌─────────┴─────────┐
         │                   │
    Valid? ✅              Invalid? ❌
         │                   │
         ▼                   ▼
   ┌──────────┐      ┌────────────────┐
   │  Output  │      │ Correction Agent│ ← 智能修正
   │  STEP    │      │  (Phase 3 新增)  │
   └──────────┘      └────────┬────────┘
                              │ Fixed JSON
                              │
                              └──────┐
                                     │ (循环最多3次)
                                     ▼
                            Validation Agent
```

---

## 智能体详细设计

### 1. Architect Agent (架构师智能体)

**职责**: 将复杂用户需求分解为子任务

**输入**:
```python
user_prompt = "Create a gearbox assembly with input shaft, output shaft, and 3 gears"
```

**输出**:
```json
{
  "plan": {
    "num_parts": 5,
    "part_types": ["shaft", "shaft", "gear", "gear", "gear"],
    "relationships": [
      {"type": "coaxial", "parts": ["input_shaft", "gear1"]},
      {"type": "coaxial", "parts": ["output_shaft", "gear2"]},
      {"type": "mesh", "parts": ["gear1", "gear2"]}
    ]
  },
  "complexity": "medium",
  "decomposed_tasks": [
    "Generate input shaft (diameter 20mm, length 100mm)",
    "Generate output shaft (diameter 25mm, length 120mm)",
    "Generate gear1 (teeth=20, module=2, bore=20mm)",
    "Generate gear2 (teeth=30, module=2, bore=25mm)",
    "Generate gear3 (teeth=25, module=2, bore=20mm)"
  ]
}
```

**实现策略**:
- 使用DeepSeek Coder基座模型（无需额外训练）
- Prompt工程：提供装配设计知识（齿轮啮合、轴承配合等）
- 输出结构化JSON计划

**优先级**: ⭐⭐ (Phase 3后期实现)

---

### 2. Validation Agent (验证器智能体)

**职责**: 四级验证，提供详细错误诊断

**Level 1: Syntax Validation**
```python
def validate_syntax(generated_text: str) -> tuple[bool, str]:
    """
    检查JSON格式正确性

    Returns:
        (is_valid, error_message)
    """
    try:
        json_data = json.loads(generated_text)
        return True, ""
    except json.JSONDecodeError as e:
        return False, f"JSON解析错误: {str(e)}"
```

**Level 2: Schema Validation**
```python
from src.phase2.assembly_schema import AssemblyPlan

def validate_schema(json_data: dict) -> tuple[bool, str]:
    """
    使用Pydantic验证JSON结构

    关键检查:
    - 所有part必须有id, type, code
    - 所有constraint必须有type, target, reference
    - mate约束必须有target_face, reference_face
    - align约束必须有axis, method
    """
    try:
        plan = AssemblyPlan(**json_data)
        return True, ""
    except ValidationError as e:
        return False, format_pydantic_error(e)
```

**Level 3: Execution Validation**
```python
def validate_execution(plan: AssemblyPlan) -> tuple[bool, str]:
    """
    执行零件代码和约束求解

    检查:
    1. 所有part代码能成功运行
    2. 所有result对象是有效CadQuery对象
    3. 约束求解器能计算变换矩阵
    4. 无碰撞干涉
    """
    try:
        parts = {}
        for part in plan.parts:
            exec(part.code, globals())
            parts[part.id] = result  # 假设代码生成result变量

        from src.phase2.assembly_solver_v2 import ConstraintSolver
        solver = ConstraintSolver()
        assembly = solver.solve(parts, plan.constraints)

        # 干涉检测（可选）
        if has_interference(assembly):
            return False, "检测到零件碰撞干涉"

        return True, ""
    except Exception as e:
        return False, f"执行错误: {str(e)}"
```

**Level 4: Geometric Validation** (可选，高级特性)
```python
def validate_geometry(assembly: cq.Assembly) -> tuple[bool, list[str]]:
    """
    几何合理性检查

    检查:
    - 零件尺寸在合理范围
    - 孔/轴配合公差正确
    - 螺栓孔对齐
    """
    warnings = []

    # 示例：检查轴孔配合
    shaft_diameter = get_shaft_diameter(assembly)
    hub_bore = get_hub_bore(assembly)
    clearance = hub_bore - shaft_diameter

    if clearance < 0:
        return False, ["轴径大于孔径，无法装配"]
    elif clearance > 0.5:
        warnings.append(f"间隙过大 ({clearance}mm)，建议使用过盈配合")

    return True, warnings
```

**实现文件**: `src/phase3/validation_agent.py`

**优先级**: ⭐⭐⭐ (Phase 3首要任务)

---

### 3. Correction Agent (修正器智能体)

**职责**: 基于验证错误，智能修正生成的JSON

**核心思想**: 使用LLM作为"代码调试助手"

**输入**:
```python
correction_input = {
    "original_prompt": "Generate 3-part assembly: flange, shaft, hub",
    "generated_json": {...},  # 原始错误JSON
    "validation_errors": [
        {
            "level": 2,
            "type": "schema_validation",
            "message": "mate constraint requires: target_face, reference_face",
            "location": "constraints[2]"
        }
    ],
    "attempt_number": 1  # 第几次尝试
}
```

**输出**:
```json
{
  "parts": [...],  # 保持不变
  "constraints": [
    {
      "type": "align",
      "target": "shaft_1",
      "reference": "origin",
      "axis": "Z",
      "method": "center"
    },
    {
      "type": "mate",
      "target": "shaft_1",
      "reference": "flange_1",
      "target_face": ">Z",      // ✅ 已添加
      "reference_face": ">Z"    // ✅ 已添加
    },
    ...
  ]
}
```

**Prompt工程**:
```python
correction_prompt = f"""
You are an expert CAD assembly debugger. A JSON assembly plan has validation errors.

Original user request: {original_prompt}

Generated JSON (with errors):
{json.dumps(generated_json, indent=2)}

Validation errors:
{format_errors(validation_errors)}

Your task:
1. Identify the root cause of each error
2. Fix ONLY the problematic fields (minimize changes)
3. Ensure the corrected JSON follows this schema:
{schema_documentation}

Output the corrected JSON (valid JSON only, no explanations).
"""
```

**修正策略**:

| 错误类型 | 修正策略 |
|---------|---------|
| 缺少字段 | 根据约束类型补全（mate→添加face字段，align→添加axis/method） |
| 字段类型错误 | 类型转换（字符串→数字，列表→单值） |
| 引用不存在的part | 替换为实际存在的part_id |
| 代码语法错误 | 使用LLM修复Python代码 |
| 约束冲突 | 删除冲突约束或调整参数 |

**实现细节**:
```python
class CorrectionAgent:
    def __init__(self, model_name: str = "deepseek-coder-6.7b-instruct"):
        self.model = load_model(model_name)
        self.tokenizer = load_tokenizer(model_name)
        self.max_attempts = 3

    def correct(self,
                original_prompt: str,
                generated_json: dict,
                errors: list[ValidationError],
                attempt: int) -> str:
        """
        修正JSON

        Returns:
            corrected_json_str: 修正后的JSON字符串
        """
        correction_prompt = self._build_prompt(
            original_prompt, generated_json, errors, attempt
        )

        # 生成修正
        inputs = self.tokenizer(correction_prompt, return_tensors="pt")
        outputs = self.model.generate(
            **inputs,
            max_new_tokens=1024,
            temperature=0.3,  # 低温度，减少随机性
            top_p=0.9
        )
        corrected_text = self.tokenizer.decode(outputs[0])

        # 提取JSON部分
        corrected_json = extract_json(corrected_text)
        return corrected_json

    def _build_prompt(self, prompt, json_data, errors, attempt):
        # 如果是第2+次尝试，添加"previous attempts"信息
        if attempt > 1:
            hint = "Previous attempts failed. Focus on these specific errors."
        else:
            hint = ""

        return f"""..."""  # 完整prompt
```

**实现文件**: `src/phase3/correction_agent.py`

**优先级**: ⭐⭐⭐ (Phase 3核心)

---

### 4. Self-Correction Loop (自我修正循环)

**完整流程**:
```python
def generate_with_correction(user_prompt: str, max_attempts: int = 3) -> dict:
    """
    带自我修正的装配生成

    Args:
        user_prompt: 用户输入
        max_attempts: 最大尝试次数

    Returns:
        {
            "success": bool,
            "result": AssemblyPlan or None,
            "attempts": int,
            "error_history": list[str]
        }
    """
    generator = GeneratorModel()  # Phase 2训练的模型
    validator = ValidationAgent()
    corrector = CorrectionAgent()

    error_history = []

    for attempt in range(1, max_attempts + 1):
        print(f"Attempt {attempt}/{max_attempts}")

        # Step 1: 生成JSON
        if attempt == 1:
            generated_json = generator.generate(user_prompt)
        else:
            # 后续尝试：使用修正器
            generated_json = corrector.correct(
                user_prompt,
                generated_json,
                validation_errors,
                attempt
            )

        # Step 2: 四级验证
        is_valid, errors = validator.validate_all_levels(generated_json)

        if is_valid:
            print(f"✅ Success on attempt {attempt}")
            return {
                "success": True,
                "result": AssemblyPlan(**generated_json),
                "attempts": attempt,
                "error_history": error_history
            }
        else:
            print(f"❌ Validation failed: {errors}")
            error_history.append({
                "attempt": attempt,
                "errors": errors
            })
            validation_errors = errors

    # 所有尝试失败
    print(f"❌ Failed after {max_attempts} attempts")
    return {
        "success": False,
        "result": None,
        "attempts": max_attempts,
        "error_history": error_history
    }
```

**性能预测**:

假设：
- 初次成功率: 90.5% (Phase 2当前水平)
- 修正成功率: 60% (保守估计)
- 最大尝试次数: 3

计算：
```
Pass@1 = 90.5%
Pass@2 = 90.5% + (9.5% × 60%) = 96.2%
Pass@3 = 96.2% + (3.8% × 60%) = 98.5%
```

**目标**: Pass@3 > 95% ✅

---

## 实现计划

### Phase 3.1: Validation Agent ✅ (Week 1)

**任务**:
1. 实现四级验证器
2. 格式化错误信息
3. 单元测试（覆盖所有错误类型）

**交付物**:
- `src/phase3/validation_agent.py`
- `tests/test_validation_agent.py`

**验收标准**:
- 能正确检测Phase 2所有76个失败样本
- 错误信息清晰可读
- 测试覆盖率>90%

---

### Phase 3.2: Correction Agent ✅ (Week 2)

**任务**:
1. 设计修正Prompt模板
2. 实现JSON修正逻辑
3. 测试修正成功率

**交付物**:
- `src/phase3/correction_agent.py`
- `tests/test_correction_agent.py`
- 修正Prompt库

**验收标准**:
- 在76个失败样本上，单次修正成功率>50%
- 生成的JSON保持原有正确部分不变
- 修正时间<5秒/样本

---

### Phase 3.3: Self-Correction Loop ✅ (Week 3)

**任务**:
1. 集成Generator + Validator + Corrector
2. 实现循环逻辑（最大3次尝试）
3. 全量评估800样本

**交付物**:
- `src/phase3/agentic_pipeline.py`
- `scripts/evaluation/run_phase3_evaluation.bat`

**验收标准**:
- Pass@3 > 95% (800测试样本)
- 平均尝试次数<1.2次
- 总运行时间<2小时

---

### Phase 3.4: Architect Agent (可选，Week 4)

**任务**:
1. 设计复杂装配分解策略
2. 实现任务规划器
3. 测试齿轮箱、发动机等复杂案例

**优先级**: 低（仅在Phase 3.1-3.3成功后）

---

## 评估指标

### 定量指标

| 指标 | Phase 2 (Baseline) | Phase 3 (Target) |
|------|-------------------|------------------|
| Pass@1 | 90.5% | 90.5% (不变) |
| Pass@2 | N/A | >94% |
| Pass@3 | N/A | >95% |
| 平均尝试次数 | 1.0 | <1.2 |
| 平均生成时间 | 12.5s | <20s |

### 定性指标

1. **错误修正能力**
   - Schema错误修正率: >80%
   - 代码错误修正率: >50%
   - 约束冲突解决率: >60%

2. **鲁棒性**
   - 对3部件装配的成功率: >95%
   - 对4+部件装配的成功率: >85%
   - 对复杂约束（齿轮啮合、键槽）的成功率: >70%

3. **可解释性**
   - 验证错误信息清晰度: 用户可理解
   - 修正过程可追溯: 记录每次修改

---

## 技术挑战与解决方案

### 挑战1: 修正器可能引入新错误

**问题**: 修正一个错误时，可能破坏原有正确部分

**解决方案**:
- 使用低温度生成（temperature=0.3）
- Prompt中强调"最小化修改"
- 验证修正前后的diff，拒绝过大改动

### 挑战2: 循环可能不收敛

**问题**: 修正器反复修改同一字段，陷入循环

**解决方案**:
- 限制最大尝试次数（3次）
- 记录修改历史，检测循环模式
- 如果检测到循环，切换到规则修正

### 挑战3: 计算成本高

**问题**: 每次修正需要调用LLM，增加延迟

**解决方案**:
- 缓存常见错误的修正模板
- 优先使用规则修正（如缺少字段→直接补全）
- 仅在复杂错误时调用LLM

---

## 未来扩展 (Phase 4)

### 强化学习优化

**思路**: 将验证结果作为奖励信号

```python
reward_function = {
    "level1_pass": +0.2,
    "level2_pass": +0.3,
    "level3_pass": +0.5,
    "geometric_quality": +0.2,  # 基于干涉检测、配合公差
    "attempt_penalty": -0.1 * attempt_number
}
```

**训练策略**:
- 使用GRPO（Group Relative Policy Optimization）
- 自我生成训练数据（成功案例作为正样本）
- 在线学习：持续改进

### 多模态输入

**草图→CAD**:
- 用户绘制装配草图（手绘或CAD软件）
- 视觉编码器提取拓扑关系
- LLM生成对应JSON

**自然语言对话**:
```
User: "Create a motor mount"
Agent: "What motor dimensions?"
User: "NEMA 23, 4 bolt holes"
Agent: [Generates flange with correct dimensions]
```

---

## 总结

**Phase 3核心贡献**:
1. ✅ **Validation Agent**: 详细错误诊断，替代黑盒评估
2. ✅ **Correction Agent**: 智能修正，避免重新训练
3. ✅ **Self-Correction Loop**: 迭代优化，提升成功率至95%+
4. ⭐ **Agentic架构**: 为Phase 4强化学习奠定基础

**预期成果**:
- 在不增加训练数据的情况下，提升5%成功率
- 建立可扩展的多智能体框架
- 为复杂装配（>5部件）铺平道路

**下一步**: 实现Validation Agent →→→
