# OpenRouter API Setup Guide

**目的**: 配置OpenRouter API用于P0.1 Baseline对比实验
**创建日期**: 2026-01-20
**预计成本**: ¥6-13 (100样本)

---

## 📋 快速开始

### 1. 注册OpenRouter账号

1. 访问 [https://openrouter.ai/](https://openrouter.ai/)
2. 点击 "Sign Up" 注册账号（支持Google/GitHub登录）
3. 完成邮箱验证

### 2. 获取API Key

1. 登录后访问 [https://openrouter.ai/keys](https://openrouter.ai/keys)
2. 点击 "Create New Key"
3. 命名Key（例如：`text-to-cad-baseline`）
4. 复制生成的API Key（格式：`sk-or-v1-...`）
5. **重要**: 立即保存到安全位置（关闭后无法再次查看）

### 3. 充值余额

1. 访问 [https://openrouter.ai/credits](https://openrouter.ai/credits)
2. 点击 "Add Credits"
3. **推荐充值**: $5 USD (约¥36)
   - P0.1实验预计消耗：$1.65 (约¥12)
   - 留有余地应对重试

**支持的支付方式**:
- 信用卡（Visa/Mastercard）
- PayPal
- 加密货币

---

## 🔧 配置API Key

### 方式1：临时设置（本次会话）

**Windows CMD**:
```cmd
set OPENROUTER_API_KEY=sk-or-v1-YOUR_KEY_HERE
```

**PowerShell**:
```powershell
$env:OPENROUTER_API_KEY="sk-or-v1-YOUR_KEY_HERE"
```

**Linux/Mac**:
```bash
export OPENROUTER_API_KEY=sk-or-v1-YOUR_KEY_HERE
```

### 方式2：永久设置（推荐）

**Windows**:
1. 右键"此电脑" → "属性"
2. "高级系统设置" → "环境变量"
3. 在"用户变量"中新建：
   - 变量名：`OPENROUTER_API_KEY`
   - 变量值：`sk-or-v1-YOUR_KEY_HERE`
4. 点击"确定"
5. **重启命令行**生效

**或使用命令行**（需管理员权限）:
```cmd
setx OPENROUTER_API_KEY "sk-or-v1-YOUR_KEY_HERE"
```

**Linux/Mac**:
添加到 `~/.bashrc` 或 `~/.zshrc`:
```bash
echo 'export OPENROUTER_API_KEY=sk-or-v1-YOUR_KEY_HERE' >> ~/.bashrc
source ~/.bashrc
```

### 方式3：使用.env文件

1. 在项目根目录创建 `.env` 文件
2. 添加以下内容：
   ```
   OPENROUTER_API_KEY=sk-or-v1-YOUR_KEY_HERE
   ```
3. 确保 `.env` 已添加到 `.gitignore`（避免泄露）

---

## ✅ 验证配置

### 方式1：命令行验证

**Windows**:
```cmd
echo %OPENROUTER_API_KEY%
```

**Linux/Mac**:
```bash
echo $OPENROUTER_API_KEY
```

应输出：`sk-or-v1-...`

### 方式2：Python测试脚本

创建 `test_openrouter.py`：
```python
import os
from openai import OpenAI

# 检查API Key
api_key = os.getenv("OPENROUTER_API_KEY")
if not api_key:
    print("❌ OPENROUTER_API_KEY not set!")
    exit(1)

print(f"✅ API Key detected: {api_key[:20]}...")

# 测试API调用
client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=api_key
)

try:
    completion = client.chat.completions.create(
        model="openai/gpt-4-turbo",
        messages=[
            {"role": "user", "content": "Say hello!"}
        ],
        max_tokens=10
    )

    response = completion.choices[0].message.content
    print(f"✅ API Test Success: {response}")

except Exception as e:
    print(f"❌ API Test Failed: {e}")
```

运行：
```bash
python test_openrouter.py
```

---

## 💰 成本估算

### P0.1 Baseline实验（100样本）

| 模型 | 价格 | 预计token | 成本 | 人民币（¥） |
|------|------|----------|------|-------------|
| **GPT-4 Turbo** | $5/1M tokens | ~100k | $0.50 | ¥3.6 |
| **Claude 3.5 Sonnet** | $3/1M tokens | ~100k | $0.30 | ¥2.2 |
| **DeepSeek-V3** | $0.27/1M tokens | ~100k | $0.027 | ¥0.2 |
| **总计** | - | ~300k | **$0.827** | **¥6.0** |

**实际可能略高**（重试、错误处理）:
- 保守估计：$1.0-1.5 (¥7-11)
- 建议充值：$5 (¥36)

### 成本优势（vs 官方API）

| 模型 | 官方API | OpenRouter | 节省 |
|------|---------|-----------|------|
| GPT-4 Turbo | $10/1M | $5/1M | **50%** |
| Claude 3.5 | $3/1M | $3/1M | 0% (相同) |
| DeepSeek-V3 | $0.14/1M | $0.27/1M | -93% (略贵但统一接口) |

**总节省**: ~40-50%

---

## 🚀 运行Baseline评估

### 前置条件

1. ✅ OpenRouter账号已注册
2. ✅ API Key已配置（环境变量）
3. ✅ 余额充足（≥$2）
4. ✅ Conda环境已激活

### 启动评估

**方式1：双击BAT脚本**（推荐）
```
E:\Text-to-CadQuery\scripts\evaluation\run_baseline_evaluation.bat
```

**方式2：命令行运行**
```bash
cd E:\Text-to-CadQuery
conda activate text-to-cad
python src\phase2\evaluate_baseline.py
```

### 预期输出

```
================================================================================
Text-to-CadQuery P0.1: Baseline Model Evaluation
================================================================================

✅ API key detected: sk-or-v1-...

Loading test data from data\phase2\v3\test_dataset_assembly_v3.jsonl...
✅ Loaded 800 test samples
⚠️  Limiting evaluation to 100 samples

================================================================================
Evaluating Baseline Model: GPT-4 Turbo
================================================================================

Evaluating GPT-4 Turbo: 100%|████████████| 100/100 [10:25<00:00,  6.25s/it]

--------------------------------------------------------------------------------
Results for GPT-4 Turbo:
--------------------------------------------------------------------------------

Total Samples: 100

Level                          Pass       Rate       Target     Status
--------------------------------------------------------------------------------
Level 1: Syntax Validity       95         95.00%     90%        ✅
Level 2: Execution Validity    78         78.00%     85%        ❌
Level 3: Constraint Satisfaction 65       65.00%     85%        ❌
Level 4: Full Correctness      52         52.00%     70%        ❌
--------------------------------------------------------------------------------

✅ Results saved to: evaluation_results\baseline\gpt4-turbo_20260120_103045.json

[继续评估Claude 3.5和DeepSeek-V3...]

================================================================================
SUMMARY: Baseline Model Comparison
================================================================================

Model                     Level1 (Syntax)      Level2 (Execution)   Level3 (Constraint)  Level4 (Full)
---------------------------------------------------------------------------------------------------------
GPT-4 Turbo               95.00%               78.00%               65.00%               52.00%
Claude 3.5 Sonnet         96.00%               82.00%               70.00%               58.00%
DeepSeek-V3               88.00%               68.00%               52.00%               38.00%
---------------------------------------------------------------------------------------------------------

🎉 BASELINE EVALUATION COMPLETE!
```

---

## 🔍 故障排除

### 问题1：API Key未检测到

**症状**:
```
❌ ERROR: OPENROUTER_API_KEY not set!
```

**解决方案**:
1. 检查环境变量是否设置：`echo %OPENROUTER_API_KEY%`
2. 如果使用永久设置，需重启命令行
3. 如果使用临时设置，确保在同一会话中运行

### 问题2：API调用失败

**症状**:
```
❌ API Error: 401 Unauthorized
```

**解决方案**:
1. 检查API Key是否正确（访问 https://openrouter.ai/keys）
2. 确认余额充足（访问 https://openrouter.ai/credits）
3. 重新生成API Key并更新

### 问题3：Rate Limit错误

**症状**:
```
❌ API Error: 429 Too Many Requests
```

**解决方案**:
1. 等待1-2分钟后重试
2. OpenRouter免费层限制：10 requests/min
3. 考虑升级到付费计划（移除限制）

### 问题4：余额不足

**症状**:
```
❌ API Error: 402 Payment Required
```

**解决方案**:
1. 访问 https://openrouter.ai/credits
2. 充值至少$2
3. 等待充值生效（通常1-2分钟）

### 问题5：网络连接问题

**症状**:
```
❌ API Error: Connection timeout
```

**解决方案**:
1. 检查网络连接
2. 尝试使用VPN（如果OpenRouter在某些地区被限制）
3. 检查防火墙设置

---

## 📊 监控使用情况

### 查看API使用统计

1. 访问 [https://openrouter.ai/activity](https://openrouter.ai/activity)
2. 查看：
   - Total requests
   - Total cost
   - Cost per model
   - Request timeline

### 设置预算警报

1. 访问 [https://openrouter.ai/settings](https://openrouter.ai/settings)
2. 设置 "Budget Alert":
   - 例如：当消耗超过$3时发送邮件
3. 保存设置

---

## 🔒 安全最佳实践

1. **永不提交API Key到Git**
   - 确保 `.env` 在 `.gitignore` 中
   - 检查：`git status` 不应显示API Key文件

2. **定期轮换API Key**
   - 建议每月更换一次
   - 删除旧Key：https://openrouter.ai/keys

3. **限制API Key权限**
   - OpenRouter支持设置单个Key的预算限制
   - 推荐：P0.1实验使用专用Key，限制$5预算

4. **监控异常使用**
   - 定期检查 https://openrouter.ai/activity
   - 异常高消耗立即撤销Key

---

## 🆘 需要帮助？

### OpenRouter官方支持

- 文档：https://openrouter.ai/docs
- Discord社区：https://discord.gg/openrouter
- Email：support@openrouter.ai

### 项目相关问题

- 查看 `docs/publication/PUBLICATION_ROADMAP.md` (P0.1章节)
- 查看 `src/phase2/few_shot_examples.py` (Few-shot示例)
- 查看 `src/phase2/evaluate_baseline.py` (评估脚本代码)

---

**配置完成！** 现在可以运行 `scripts/evaluation/run_baseline_evaluation.bat` 开始P0.1实验。
