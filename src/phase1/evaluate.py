import torch
from transformers import AutoTokenizer, AutoModelForCausalLM
from peft import PeftModel
import json
from tqdm import tqdm
import cadquery as cq

# 1. 设置路径
BASE_MODEL_PATH = r"models\deepseek-coder-6.7b-instruct"
ADAPTER_PATH = r"checkpoints\final_adapter"

# 2. 加载 Tokenizer
print("正在加载 Tokenizer...")
tokenizer = AutoTokenizer.from_pretrained(BASE_MODEL_PATH, trust_remote_code=True)
tokenizer.pad_token = tokenizer.eos_token

# 3. 加载基座模型
print("正在加载基座模型...")
model = AutoModelForCausalLM.from_pretrained(
    BASE_MODEL_PATH,
    dtype=torch.bfloat16,  # 使用 dtype 替代已弃用的 torch_dtype
    device_map="auto",
    trust_remote_code=True
)

# 4. 加载 LoRA 适配器
print(f"正在挂载 LoRA Adapter: {ADAPTER_PATH} ...")
try:
    model = PeftModel.from_pretrained(model, ADAPTER_PATH)
    print("LoRA Adapter 加载成功")
except Exception as e:
    print(f"警告: 无法加载 LoRA Adapter ({e})，将使用基础模型")

# 5. 准备推理函数
def generate_code(prompt_text):
    """生成代码"""
    # 构造与训练时完全一致的 Prompt 格式
    full_prompt = f"<|user|>\n{prompt_text}\n<|assistant|>\n"
    
    inputs = tokenizer(full_prompt, return_tensors="pt").to(model.device)
    
    with torch.no_grad():
        outputs = model.generate(
            **inputs,
            max_new_tokens=512,
            do_sample=False,        # 贪婪搜索，保证确定性
            eos_token_id=tokenizer.eos_token_id,
            pad_token_id=tokenizer.pad_token_id
        )
    
    # 解码
    response = tokenizer.decode(outputs[0], skip_special_tokens=True)
    
    # 截取 <|assistant|> 之后的部分
    if "<|assistant|>" in response:
        return response.split("<|assistant|>")[1].strip()
    return response

# 6. 加载测试数据
print("\n正在加载测试数据...")
test_data = []
test_file = "data_generation/dataset_test.jsonl"
try:
    with open(test_file, "r", encoding="utf-8") as f:
        for line in f:
            test_data.append(json.loads(line))
    print(f"成功加载 {len(test_data)} 条测试数据")
except FileNotFoundError:
    print(f"警告: 未找到 {test_file}，尝试使用备用文件...")
    test_file = "data_generation/dataset_flange_v1.jsonl"
    with open(test_file, "r", encoding="utf-8") as f:
        for line in f:
            test_data.append(json.loads(line))
    print(f"从备用文件加载了 {len(test_data)} 条数据")

# 限制测试数量（可选）
MAX_TEST_SAMPLES = 50
if len(test_data) > MAX_TEST_SAMPLES:
    print(f"限制测试样本数量为 {MAX_TEST_SAMPLES}")
    test_data = test_data[:MAX_TEST_SAMPLES]

success_count = 0
syntax_error_count = 0
runtime_error_count = 0
no_result_count = 0
error_details = []

print(f"\n开始评估 {len(test_data)} 个样本...")
print("="*60)

for sample in tqdm(test_data, desc="评估进度"):
    prompt = sample['instruction']
    expected_code = sample.get('output', '')
    
    try:
        # 1. 生成代码
        generated_code = generate_code(prompt)
        
        # 清理生成的代码（移除可能的 markdown 标记）
        if "```python" in generated_code:
            generated_code = generated_code.split("```python")[1].split("```")[0].strip()
        elif "```" in generated_code:
            generated_code = generated_code.split("```")[1].split("```")[0].strip()
        
        # 2. 验证代码有效性
        try:
            # 创建沙盒环境
            exec_globals = {"cq": cq}
            exec(generated_code, exec_globals)
            
            # 检查是否生成了 result 对象
            if "result" in exec_globals:
                result_obj = exec_globals["result"]
                if isinstance(result_obj, (cq.Workplane, cq.Shape, cq.Assembly)):
                    success_count += 1
                else:
                    no_result_count += 1
                    error_details.append({
                        "prompt": prompt[:50] + "...",
                        "error": "生成了 result 但类型不正确",
                        "type": str(type(result_obj))
                    })
            else:
                no_result_count += 1
                error_details.append({
                    "prompt": prompt[:50] + "...",
                    "error": "代码执行成功但未生成 result 变量"
                })
                
        except SyntaxError as e:
            syntax_error_count += 1
            error_details.append({
                "prompt": prompt[:50] + "...",
                "error": f"语法错误: {str(e)}"
            })
        except Exception as e:
            runtime_error_count += 1
            error_details.append({
                "prompt": prompt[:50] + "...",
                "error": f"运行时错误: {str(e)}"
            })
            
    except Exception as e:
        syntax_error_count += 1
        error_details.append({
            "prompt": prompt[:50] + "...",
            "error": f"生成代码时出错: {str(e)}"
        })

# 7. 输出评估结果
print("\n" + "="*60)
print("评估结果")
print("="*60)
print(f"总样本数: {len(test_data)}")
print(f"成功运行 (Pass@1): {success_count}")
print(f"语法错误: {syntax_error_count}")
print(f"运行时错误: {runtime_error_count}")
print(f"无 result 变量: {no_result_count}")
print(f"成功率: {success_count / len(test_data) * 100:.2f}%")
print("="*60)

# 显示部分错误详情
if error_details:
    print(f"\n错误详情 (显示前 5 个):")
    for i, detail in enumerate(error_details[:5]):
        print(f"\n{i+1}. 提示词: {detail['prompt']}")
        print(f"   错误: {detail['error']}")