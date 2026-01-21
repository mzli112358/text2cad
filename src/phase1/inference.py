import torch
from transformers import AutoTokenizer, AutoModelForCausalLM
from peft import PeftModel

# 1. 设置路径
BASE_MODEL_PATH = r"models\deepseek-coder-6.7b-instruct" #deepseek-ai/deepseek-coder-6.7b-instruct"
ADAPTER_PATH = r"checkpoints\final_adapter" # 或者 checkpoint-189

# 2. 加载 Tokenizer
print("正在加载 Tokenizer...")
tokenizer = AutoTokenizer.from_pretrained(BASE_MODEL_PATH, trust_remote_code=True)

# 3. 加载基座模型
print("正在加载基座模型...")
model = AutoModelForCausalLM.from_pretrained(
    BASE_MODEL_PATH,
    torch_dtype=torch.bfloat16, # 4090D 支持 bf16，比 fp16 更稳
    device_map="auto",
    trust_remote_code=True
)

# 4. 加载 LoRA 适配器 (关键步骤)
print(f"正在挂载 LoRA Adapter: {ADAPTER_PATH} ...")
model = PeftModel.from_pretrained(model, ADAPTER_PATH)

# 5. 准备推理函数
def generate_code(prompt_text):
    # 构造与训练时完全一致的 Prompt 格式
    full_prompt = f"<|user|>\n{prompt_text}\n<|assistant|>\n"
    
    inputs = tokenizer(full_prompt, return_tensors="pt").to(model.device)
    
    with torch.no_grad():
        outputs = model.generate(
            **inputs,
            max_new_tokens=512,
            do_sample=False,        # 贪婪搜索，保证确定性
            # temperature=0.1,    # 如果做多样性生成可以打开
            eos_token_id=tokenizer.eos_token_id
        )
    
    # 解码
    response = tokenizer.decode(outputs[0], skip_special_tokens=True)
    
    # 截取 <|assistant|> 之后的部分 (根据你的数据格式调整)
    if "<|assistant|>" in response:
        return response.split("<|assistant|>")[1].strip()
    return response

# 6. 测试用例
test_cases = [
    # 测试集里的类似指令
    "Create a flange with outer radius 80mm, inner radius 30mm, and thickness 10mm. It should have 6 bolt holes of 8mm diameter.",
    # 稍微泛化一点的指令
    "Generate a code for a simple box housing: 100x50x30 mm with 3mm wall thickness."
]

print("="*50)
print("开始推理测试")
print("="*50)

for i, prompt in enumerate(test_cases):
    print(f"\n[测试 {i+1}] 输入: {prompt}")
    print("-" * 20)
    try:
        code = generate_code(prompt)
        print("[模型输出]:")
        print(code)
    except Exception as e:
        print(f"推理出错: {e}")

print("\n测试结束。")