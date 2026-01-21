# verify_data.py
import json
import cadquery as cq
import os

# 建议将导出产物集中到 artifacts/，避免根目录堆积大量二进制文件
OUTPUT_DIR = os.environ.get("TTCQ_OUTPUT_DIR", "artifacts")

# 读取第一行数据
with open("dataset_flange_v1.jsonl", "r") as f:
    first_line = f.readline()
    data = json.loads(first_line)

print("正在验证第一条数据的代码...")
print("Prompt:", data["instruction"])

# 提取代码
code = data["output"]

# 这里的 exec 是危险的，但在我们自己生成的受控环境下是安全的
# 我们需要捕获 result 变量
local_vars = {}
try:
    exec(code, {}, local_vars)
    if "result" in local_vars:
        # 尝试导出
        os.makedirs(OUTPUT_DIR, exist_ok=True)
        out_step = os.path.join(OUTPUT_DIR, "verify_test.step")
        local_vars["result"].val().exportStep(out_step)
        print(f"✅ 验证成功！成功生成 {out_step}")
    else:
        print("❌ 失败：代码没有生成 'result' 变量")
except Exception as e:
    print(f"❌ 代码执行报错: {e}")