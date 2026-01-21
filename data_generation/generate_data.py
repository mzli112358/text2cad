import random
import json
import os

# ============================================================================
# 类别 1: 法兰盘 (Flange)
# ============================================================================

def get_flange_params():
    """生成法兰盘的随机参数"""
    outer_radius = random.randint(20, 100)
    # 内径必须比外径小，至少留5mm壁厚
    inner_radius = random.randint(5, outer_radius - 5)
    thickness = random.randint(2, 20)
    
    # 孔的数量，随机 3, 4, 6, 8
    bolt_count = random.choice([3, 4, 6, 8])
    # 螺栓孔分布圆直径 (PCD)，位于内径和外径中间
    bolt_circle_radius = (inner_radius + outer_radius) / 2
    # 螺栓孔直径，大概是 M3 到 M10
    hole_diameter = random.choice([3.2, 4.2, 6.2, 8.2, 10.2])
    
    return {
        "ro": outer_radius,
        "ri": inner_radius,
        "th": thickness,
        "bc": bolt_count,
        "bcr": bolt_circle_radius,
        "hd": hole_diameter
    }

FLANGE_TEMPLATE = """
import cadquery as cq

result = (
    cq.Workplane("XY")
    .circle({ro})                 # 外圆
    .circle({ri})                 # 内圆
    .extrude({th})                # 拉伸
    .faces(">Z")                  # 选择顶面
    .workplane()
    .polarArray({bcr}, 0, 360, {bc})  # 极坐标阵列 (孔位置)
    .hole({hd})                   # 打孔
)
"""

def generate_flange_prompt(params):
    """生成法兰盘的提示词（多样化表达）"""
    templates = [
        # 句式 A: 祈使句，详细参数
        f"Create a flange with outer radius {params['ro']}mm, inner radius {params['ri']}mm, and thickness {params['th']}mm. It should have {params['bc']} bolt holes of {params['hd']}mm diameter.",
        
        # 句式 B: 描述性，参数顺序打乱
        f"Design a circular plate with {params['th']}mm thickness. The outer radius is {params['ro']} and the bore radius is {params['ri']}. Add a bolt pattern with {params['bc']} holes.",
        
        # 句式 C: 极简风格
        f"Generate a CadQuery script for a flange: R_out={params['ro']}, R_in={params['ri']}, H={params['th']}, Holes={params['bc']} (dia {params['hd']}).",
        
        # 句式 D: 中文描述
        f"创建一个法兰盘，外径 {params['ro']*2}mm，内径 {params['ri']*2}mm，厚度 {params['th']}mm，带有 {params['bc']} 个直径为 {params['hd']}mm 的螺栓孔。"
    ]
    return random.choice(templates)

def generate_flange_sample():
    """生成一个法兰盘样本"""
    params = get_flange_params()
    code = FLANGE_TEMPLATE.format(**params)
    prompt = generate_flange_prompt(params)
    return {"instruction": prompt, "input": "", "output": code.strip()}

# ============================================================================
# 类别 2: 轴 (Shaft)
# ============================================================================

def get_shaft_params():
    """生成多段轴的参数"""
    return {
        "d1": random.randint(20, 50),
        "l1": random.randint(30, 80),
        "d2": random.randint(15, 40),
        "l2": random.randint(20, 60),
        "d3": random.randint(10, 30),
        "l3": random.randint(10, 40),
        "has_keyway": random.choice([True, False]),
        "key_w": random.randint(3, 8),
        "key_d": random.randint(2, 5),
        "key_pos": random.randint(5, 20)
    }

SHAFT_TEMPLATE_WITH_KEYWAY = """
import cadquery as cq

result = (
    cq.Workplane("XY")
    .circle({d1}/2).extrude({l1})  # 第一段轴
    .faces(">Z").workplane()
    .circle({d2}/2).extrude({l2})  # 第二段轴
    .faces(">Z").workplane()
    .circle({d3}/2).extrude({l3})  # 第三段轴
)
# 键槽 (Keyway)
result = result.faces("<Z").workplane().transformed(offset=(0,0,{key_pos})).rect({key_w}, {l1}/2).cutBlind(-{key_d})
"""

SHAFT_TEMPLATE_NO_KEYWAY = """
import cadquery as cq

result = (
    cq.Workplane("XY")
    .circle({d1}/2).extrude({l1})  # 第一段轴
    .faces(">Z").workplane()
    .circle({d2}/2).extrude({l2})  # 第二段轴
    .faces(">Z").workplane()
    .circle({d3}/2).extrude({l3})  # 第三段轴
)
"""

def generate_shaft_prompt(params):
    """生成轴的提示词"""
    templates = [
        f"Design a stepped shaft with three sections. Diameters: {params['d1']}, {params['d2']}, {params['d3']} mm. Lengths: {params['l1']}, {params['l2']}, {params['l3']} mm.",
        f"Create a multi-stage shaft. First section: diameter {params['d1']}mm, length {params['l1']}mm. Second section: diameter {params['d2']}mm, length {params['l2']}mm. Third section: diameter {params['d3']}mm, length {params['l3']}mm.",
        f"生成一个阶梯轴，三段直径分别为 {params['d1']}mm、{params['d2']}mm、{params['d3']}mm，长度分别为 {params['l1']}mm、{params['l2']}mm、{params['l3']}mm。"
    ]
    prompt = random.choice(templates)
    
    if params['has_keyway']:
        keyway_templates = [
            f" It should have a keyway on the first section with width {params['key_w']}mm and depth {params['key_d']}mm.",
            f" Add a keyway to the first section: width {params['key_w']}mm, depth {params['key_d']}mm, positioned at {params['key_pos']}mm from the bottom.",
            f" 第一段轴上需要加工键槽，键槽宽度 {params['key_w']}mm，深度 {params['key_d']}mm。"
        ]
        prompt += random.choice(keyway_templates)
    
    return prompt

def generate_shaft_sample():
    """生成一个轴样本"""
    params = get_shaft_params()
    
    # 根据是否有键槽选择不同的模板
    if params['has_keyway']:
        code = SHAFT_TEMPLATE_WITH_KEYWAY.format(**params)
    else:
        code = SHAFT_TEMPLATE_NO_KEYWAY.format(**params)
    
    prompt = generate_shaft_prompt(params)
    return {"instruction": prompt, "input": "", "output": code.strip()}

# ============================================================================
# 类别 3: 壳体/盒子 (Housing/Box)
# ============================================================================

def get_box_params():
    """生成壳体的参数"""
    return {
        "L": random.randint(50, 150),
        "W": random.randint(30, 100),
        "H": random.randint(20, 60),
        "wall_th": random.randint(2, 5)
    }

BOX_TEMPLATE = """
import cadquery as cq

result = (
    cq.Workplane("XY")
    .box({L}, {W}, {H})
    .faces(">Z").shell(-{wall_th})  # 抽壳
)
"""

def generate_box_prompt(params):
    """生成壳体的提示词"""
    templates = [
        f"Create a rectangular housing box with dimensions {params['L']}x{params['W']}x{params['H']} mm and a wall thickness of {params['wall_th']} mm.",
        f"Design a box-shaped housing. Length: {params['L']}mm, width: {params['W']}mm, height: {params['H']}mm. Wall thickness: {params['wall_th']}mm.",
        f"创建一个矩形壳体，尺寸为 {params['L']}x{params['W']}x{params['H']}mm，壁厚 {params['wall_th']}mm。",
        f"生成一个长 {params['L']}mm、宽 {params['W']}mm、高 {params['H']}mm 的盒子，壁厚 {params['wall_th']}mm。"
    ]
    return random.choice(templates)

def generate_box_sample():
    """生成一个壳体样本"""
    params = get_box_params()
    code = BOX_TEMPLATE.format(**params)
    prompt = generate_box_prompt(params)
    return {"instruction": prompt, "input": "", "output": code.strip()}

# ============================================================================
# 混合数据集生成
# ============================================================================

def generate_mixed_dataset(filename, count):
    """生成混合数据集（法兰、轴、壳体）"""
    print(f"正在生成 {count} 条混合数据...")
    
    # 统计各类型数量
    type_counts = {"flange": 0, "shaft": 0, "box": 0}
    
    with open(filename, "w", encoding="utf-8") as f:
        for i in range(count):
            # 随机选择类型
            type_choice = random.choice(["flange", "shaft", "box"])
            type_counts[type_choice] += 1
            
            # 根据类型生成样本
            if type_choice == "flange":
                sample = generate_flange_sample()
            elif type_choice == "shaft":
                sample = generate_shaft_sample()
            elif type_choice == "box":
                sample = generate_box_sample()
            else:
                # 理论上不会到达这里，但为了代码完整性
                continue
            
            # 写入 JSONL
            f.write(json.dumps(sample, ensure_ascii=False) + "\n")
            
            # 显示进度
            if (i + 1) % 100 == 0:
                print(f"  已生成 {i + 1}/{count} 条数据...")
    
    print(f"\n完成！数据已保存到 {filename}")
    print(f"统计信息:")
    print(f"  法兰盘: {type_counts['flange']} 条")
    print(f"  轴: {type_counts['shaft']} 条")
    print(f"  壳体: {type_counts['box']} 条")
    print(f"  总计: {sum(type_counts.values())} 条")

# ============================================================================
# 主程序
# ============================================================================

if __name__ == "__main__":
    import sys
    
    # 根据命令行参数决定生成训练集还是测试集
    if len(sys.argv) > 1 and sys.argv[1] == "test":
        # 生成测试数据集
        OUTPUT_FILE = "dataset_test.jsonl"
        TOTAL_SAMPLES = 200  # 测试集通常较小
        print("=" * 60)
        print("生成测试数据集")
        print("=" * 60)
    else:
        # 生成训练数据集
        OUTPUT_FILE = "train_dataset.jsonl"
        TOTAL_SAMPLES = 1000
        print("=" * 60)
        print("生成训练数据集")
        print("=" * 60)
    
    generate_mixed_dataset(OUTPUT_FILE, TOTAL_SAMPLES)
