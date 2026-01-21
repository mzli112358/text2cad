import torch
from datasets import load_dataset
from transformers import (
    AutoTokenizer, 
    AutoModelForCausalLM, 
    TrainingArguments, 
    Trainer,
    DataCollatorForSeq2Seq
)
from peft import LoraConfig, get_peft_model, TaskType

# 1. 配置路径
MODEL_PATH = r"models\deepseek-coder-6.7b-instruct"  # 你本地的路径
DATA_PATH = r"data_generation\train_dataset.jsonl"
OUTPUT_DIR = "./checkpoints"

# 2. 加载 Tokenizer
tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH, trust_remote_code=True)
tokenizer.pad_token = tokenizer.eos_token # 补齐

# 3. 数据处理函数（带 Masking，只对输出部分计算 Loss）
def process_func(example):
    MAX_LENGTH = 512
    
    instruction = example["instruction"]
    output = example["output"]
    
    # 构造 Prompt
    # 注意：确保这里换行符和 tokenizer 行为一致
    user_prompt = f"<|user|>\n{instruction}\n<|assistant|>\n"
    full_text = user_prompt + output + tokenizer.eos_token
    
    # Tokenize
    # 1. 先把 User Prompt 变成 token（使用 add_special_tokens=True 以保持一致性）
    user_tokens = tokenizer(user_prompt, add_special_tokens=True)["input_ids"]
    # 2. 把整句话变成 token
    full_tokens = tokenizer(full_text, add_special_tokens=True, max_length=MAX_LENGTH, truncation=True)["input_ids"]
    
    # 构造 Labels
    # 核心逻辑：User 部分设为 -100 (不计算 Loss)，Output 部分保留原样
    len_user = len(user_tokens)
    len_full = len(full_tokens)
    
    # 初始化 labels 全为 -100
    labels = [-100] * len_full
    
    # 将 Output 部分填回去 (注意：如果被截断了，要防止越界)
    # 我们只关心 user_tokens 之后的部分
    if len_full > len_user:
        for i in range(len_user, len_full):
            labels[i] = full_tokens[i]
            
    return {
        "input_ids": full_tokens,
        "attention_mask": [1] * len_full,
        "labels": labels
    }

# 4. 加载数据
dataset = load_dataset("json", data_files=DATA_PATH, split="train")
tokenized_id = dataset.map(process_func, remove_columns=dataset.column_names)

# 5. 加载模型 (以 bfloat16 加载节省显存)
model = AutoModelForCausalLM.from_pretrained(
    MODEL_PATH, 
    dtype=torch.bfloat16,  # 使用 dtype 替代已弃用的 torch_dtype
    device_map="auto",
    trust_remote_code=True
)

# 6. 配置 LoRA（在加载模型后立即应用）
config = LoraConfig(
    task_type=TaskType.CAUSAL_LM, 
    target_modules=["q_proj", "k_proj", "v_proj", "o_proj"], # 针对 Attention 层微调
    inference_mode=False, 
    r=16,           # LoRA 秩
    lora_alpha=32,  # LoRA 缩放
    lora_dropout=0.1
)
model = get_peft_model(model, config)

# 确保模型处于训练模式（LoRA 模型会自动处理基础模型的冻结）
model.train()

# 验证可训练参数
model.print_trainable_parameters() # 打印一下有多少参数需要训练

# 7. 训练参数
args = TrainingArguments(
    output_dir=OUTPUT_DIR,
    per_device_train_batch_size=4, # 4090D 显存大，可以试着开大点，比如 8 或 16
    gradient_accumulation_steps=4,
    logging_steps=10,
    num_train_epochs=3,
    save_steps=100,
    learning_rate=1e-4,
    save_on_each_node=True,
    gradient_checkpointing=False,  # 先禁用梯度检查点，避免与 LoRA 冲突
    bf16=True,  # 使用 bfloat16 精度训练（如果 GPU 支持）
    dataloader_pin_memory=False,  # 在某些情况下可以避免问题
    remove_unused_columns=False,  # 保留所有列
    optim="adamw_torch"  # 使用标准的 AdamW 优化器
)

# 8. 开始训练
trainer = Trainer(
    model=model,
    args=args,
    train_dataset=tokenized_id,
    data_collator=DataCollatorForSeq2Seq(tokenizer=tokenizer, padding=True),
)

print("开始训练...")
trainer.train()

# 9. 保存微调后的适配器 (Adapter)
trainer.save_model(OUTPUT_DIR + "/final_adapter")
print("训练完成，Adapter 已保存！")