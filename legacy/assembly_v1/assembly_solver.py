import cadquery as cq
import json
import os

# 建议将导出产物集中到 artifacts/，避免根目录堆积大量二进制文件
OUTPUT_DIR = os.environ.get("TTCQ_OUTPUT_DIR", "artifacts")

# 我们手动提取两条刚刚生成的代码来做实验
# 实际系统中，这些代码是由你的 AI 模型 infer 出来的
def load_test_pair(file_path):
    print("正在读取测试数据...")
    shaft_code = ""
    hub_code = ""
    
    with open(file_path, "r", encoding="utf-8") as f:
        lines = f.readlines()
        # 简单找一对 pair_id = 0 的数据
        for line in lines:
            data = json.loads(line)
            if data.get("pair_id") == 0:
                # 使用 type 字段更可靠，因为 hub 指令中也可能包含 "shaft" 字样
                if data.get("type") == "shaft_pair":
                    shaft_code = data["output"]
                elif data.get("type") == "hub_pair":
                    hub_code = data["output"]
    return shaft_code, hub_code

def execute_cad_script(code_str):
    """
    在一个安全的沙盒字典中执行代码，并返回 result 对象
    """
    local_env = {}
    try:
        exec(code_str, {}, local_env)
        if "result" in local_env:
            return local_env["result"]
        else:
            raise ValueError("代码执行完毕，但没有找到 'result' 变量")
    except Exception as e:
        print(f"代码执行错误: {e}")
        return None

def solve_assembly(shaft_obj, hub_obj):
    """
    简单的装配逻辑：同轴对齐
    """
    print("正在组装零件...")
    
    # 1. 创建装配体容器
    assembly = cq.Assembly()
    
    # 2. 添加轴 (作为基准零件，固定在原点)
    # Color 使用 RGBA (红, 绿, 蓝, 透明度)
    assembly.add(shaft_obj, name="drive_shaft", color=cq.Color(0.8, 0.2, 0.2, 1.0))
    
    # 3. 添加轮毂 (需要移动位置)
    # 这里我们模拟一个"求解"过程：
    # 假设我们要把轮毂安装在轴的中间位置
    # 获取轴的边界盒 (Bounding Box) 来计算长度
    shaft_bbox = shaft_obj.val().BoundingBox()
    shaft_length = shaft_bbox.zmax - shaft_bbox.zmin
    
    # 计算目标位置：Z轴向上移动轴长的一半
    target_z = shaft_length / 2
    
    # 定义变换矩阵 (Location)
    # cq.Location(cq.Vector(x, y, z))
    hub_loc = cq.Location(cq.Vector(0, 0, target_z))
    
    assembly.add(hub_obj, name="mating_hub", color=cq.Color(0.2, 0.4, 0.8, 0.8), loc=hub_loc)
    
    return assembly

if __name__ == "__main__":
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    # 1. 获取代码
    dataset_path = "dataset_assembly_pair_v1.jsonl"
    
    # 这一步前提是你已经运行了 generate_assembly_data.py
    if not os.path.exists(dataset_path):
        print("请先运行 generate_assembly_data.py 生成数据！")
        exit()
        
    s_code, h_code = load_test_pair(dataset_path)
    
    print("-" * 30)
    print("Shaft Code Preview:", s_code[:50] + "...")
    print("Hub Code Preview:", h_code[:50] + "...")
    print("-" * 30)
    
    # 2. 生成实体
    shaft_part = execute_cad_script(s_code)
    hub_part = execute_cad_script(h_code)
    
    if shaft_part and hub_part:
        # 3. 装配
        assy = solve_assembly(shaft_part, hub_part)
        
        # 4. 导出
        # 导出为 STEP (这是工业标准，SolidWorks 可以打开，保持装配结构)
        output_filename = os.path.join(OUTPUT_DIR, "assembly_demo.step")
        assy.save(output_filename)
        print(f"✅ 装配完成！已导出为 {output_filename}")
        print("请使用 SolidWorks 打开此文件，你应该能看到两个零件组装在一起。")
        
        # 选做：如果你装了 XML 相关的库，也可以导出为 GLTF 给 web 看
        assy.save(os.path.join(OUTPUT_DIR, "assembly_demo.gltf"))
        # https://playcanvas.com/model-viewer