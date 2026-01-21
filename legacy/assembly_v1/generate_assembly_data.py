import random
import json
import os

OUTPUT_FILE = "dataset_assembly_pair_v1.jsonl"
TOTAL_PAIRS = 50  # 先生成 50 对做测试

# === 模板 1: 轴 (Shaft) ===
# 这是一个带有倒角和两段式的轴
SHAFT_TEMPLATE = """
import cadquery as cq
# 参数定义
d_shaft = {d_nominal}
length = {l_total}

# 建模
result = (
    cq.Workplane("XY")
    .circle(d_shaft / 2)
    .extrude(length)
    .faces(">Z").chamfer({chamfer}) # 端部倒角
)
"""

# === 模板 2: 轮毂/孔 (Hub) ===
# 这是一个要套在轴上的零件，关键在于孔径 = 轴径 + 间隙
HUB_TEMPLATE = """
import cadquery as cq
# 参数定义
d_hole = {d_nominal} + {clearance}  # 关键逻辑：配合间隙
d_outer = d_hole * 2 + 10
thickness = {l_hub}

# 建模
result = (
    cq.Workplane("XY")
    .circle(d_outer / 2)
    .extrude(thickness)
    .faces(">Z").workplane()
    .hole(d_hole)
)
"""

def generate_pairs():
    print(f"正在生成 {TOTAL_PAIRS} 对装配体数据...")
    
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        for i in range(TOTAL_PAIRS):
            # 1. 定义公用的"配合参数" (Interface Parameters)
            d_nominal = random.randint(10, 50)  # 公称直径
            
            # 2. 定义各自的参数
            l_total = random.randint(50, 100)
            l_hub = random.randint(10, 30)
            clearance = random.choice([0.1, 0.2, 0.5]) # 间隙
            chamfer = random.uniform(0.5, 2.0)
            
            # 3. 生成 Shaft 数据
            shaft_params = {
                "d_nominal": d_nominal, 
                "l_total": l_total, 
                "chamfer": round(chamfer, 2)
            }
            shaft_code = SHAFT_TEMPLATE.format(**shaft_params)
            shaft_prompt = f"Design a drive shaft with {d_nominal}mm diameter and {l_total}mm length, featuring a {shaft_params['chamfer']}mm chamfer."
            
            # 4. 生成 Hub 数据 (注意 Prompt 的写法)
            # 我们在 Prompt 里故意制造"依赖"，让 AI 学会理解"Fit"（配合）
            hub_params = {
                "d_nominal": d_nominal, 
                "clearance": clearance, 
                "l_hub": l_hub
            }
            hub_code = HUB_TEMPLATE.format(**hub_params)
            hub_prompt = f"Create a hub with {l_hub}mm thickness. It must fit a {d_nominal}mm shaft with a {clearance}mm clearance gap."
            
            # 5. 写入 JSONL (作为两条独立的数据写入，但它们逻辑上是关联的)
            # 训练时，模型会分别学会：
            # A. 听到 "shaft 20mm" -> 画 d=20
            # B. 听到 "fit 20mm shaft with 0.1 gap" -> 画 d=20.1
            
            # 写入轴
            f.write(json.dumps({
                "instruction": shaft_prompt,
                "input": "",
                "output": shaft_code.strip(),
                "type": "shaft_pair", 
                "pair_id": i
            }) + "\n")
            
            # 写入孔
            f.write(json.dumps({
                "instruction": hub_prompt,
                "input": "",
                "output": hub_code.strip(),
                "type": "hub_pair",
                "pair_id": i
            }) + "\n")

    print(f"生成完成: {OUTPUT_FILE}")

if __name__ == "__main__":
    generate_pairs()