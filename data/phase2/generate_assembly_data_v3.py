"""
Large-scale JSON assembly data generation for Phase 2 training (Version 3).

Version 3 Improvements:
- Increased sample count: 4800 total (4000 train, 800 test)
- Extended constraint types: 7 types (align, coaxial, distance, equal, mate, tangent, translate)
- New configurations: Gear-Gear, Multi-Layer assemblies
- Constraint randomization: Multiple constraint strategies per configuration

Configurations:
- Shaft-Hub (40%): 1600 samples
- Flange-Shaft-Hub (30%): 1200 samples
- Box-Shaft-Bearing (15%): 600 samples
- Gear-Gear (10%): 400 samples
- Multi-Layer (5%): 200 samples
"""

import json
import random
import argparse
import sys
import os
from tqdm import tqdm

# Add parent directory to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

# Only import schema validation (not solver, which requires cadquery)
from src.phase2.assembly_schema import validate_assembly_json


def generate_shaft_hub_with_coaxial():
    """
    Generate shaft-hub assembly using coaxial constraint (new in v3).

    Strategy variations:
    1. Using coaxial constraint (30% of shaft-hub samples)
    2. Using distance constraint (20%)
    3. Using mate constraint (10%)
    4. Traditional align (40%)
    """
    d_shaft = random.randint(10, 50)
    l_shaft = random.randint(50, 150)
    l_hub = random.randint(10, 40)
    clearance = random.choice([0.05, 0.1, 0.2, 0.5])

    d_hole = d_shaft + clearance
    d_outer = d_hole * 2 + random.randint(10, 30)

    # Shaft code
    shaft_code = f"""import cadquery as cq
result = (
    cq.Workplane("XY")
    .circle({d_shaft/2})
    .extrude({l_shaft})
    .faces(">Z")
    .chamfer({round(random.uniform(0.5, 2.0), 1)})
)"""

    # Hub code
    hub_code = f"""import cadquery as cq
d_hole = {d_hole}
d_outer = {d_outer}
result = (
    cq.Workplane("XY")
    .circle(d_outer/2)
    .extrude({l_hub})
    .faces(">Z")
    .workplane()
    .hole(d_hole)
)"""

    # Choose constraint strategy
    strategy = random.choice(["coaxial", "distance", "mate", "align"])

    if strategy == "coaxial":
        constraints = [
            {"type": "coaxial", "target": "hub_1", "reference": "shaft_1", "offset": 0.0}
        ]
        prompt_desc = "coaxially mounted"
    elif strategy == "distance":
        distance_val = round(random.uniform(5, 20), 1)
        constraints = [
            {"type": "align", "target": "hub_1", "reference": "shaft_1", "axis": "XY", "method": "center"},
            {"type": "distance", "target": "hub_1", "reference": "shaft_1",
             "direction": "Z", "distance_value": distance_val}
        ]
        prompt_desc = f"positioned {distance_val}mm from shaft end"
    elif strategy == "mate":
        constraints = [
            {"type": "align", "target": "hub_1", "reference": "shaft_1", "axis": "XY", "method": "center"},
            {"type": "mate", "target": "hub_1", "reference": "shaft_1",
             "target_face": "bottom", "reference_face": "top", "offset": 0.0}
        ]
        prompt_desc = "mated to shaft top face"
    else:  # align
        constraints = [
            {"type": "align", "target": "hub_1", "reference": "shaft_1", "axis": "XY", "method": "center"},
            {"type": "align", "target": "hub_1", "reference": "shaft_1", "axis": "Z", "method": "center"}
        ]
        prompt_desc = "centered on shaft"

    assembly_json = {
        "parts": [
            {"id": "shaft_1", "type": "generated",
             "instruction": f"Create a drive shaft with diameter {d_shaft}mm and length {l_shaft}mm",
             "code": shaft_code.strip()},
            {"id": "hub_1", "type": "generated",
             "instruction": f"Create a hub to fit a {d_shaft}mm shaft with {clearance}mm clearance",
             "code": hub_code.strip()}
        ],
        "constraints": constraints
    }

    prompts = [
        f"Design a shaft-hub assembly: {d_shaft}mm diameter shaft ({l_shaft}mm long), hub {prompt_desc}.",
        f"Create shaft D={d_shaft}mm L={l_shaft}mm with hub {prompt_desc}, clearance {clearance}mm.",
        f"Generate assembly: {d_shaft}x{l_shaft}mm shaft, {l_hub}mm hub {prompt_desc}.",
        f"设计轴-轮毂装配：轴直径{d_shaft}mm长{l_shaft}mm，轮毂{prompt_desc}"
    ]

    return {
        "instruction": random.choice(prompts),
        "input": "",
        "output": json.dumps(assembly_json, ensure_ascii=False)
    }


def generate_gear_gear_assembly():
    """
    Generate two-gear assembly using tangent constraint (new configuration in v3).

    Uses tangent constraint for gear meshing.
    """
    d_gear1 = random.randint(30, 60)
    d_gear2 = random.randint(30, 60)
    thickness = random.randint(10, 20)

    gear1_code = f"""import cadquery as cq
result = (
    cq.Workplane("XY")
    .circle({d_gear1/2})
    .extrude({thickness})
)"""

    gear2_code = f"""import cadquery as cq
result = (
    cq.Workplane("XY")
    .circle({d_gear2/2})
    .extrude({thickness})
)"""

    assembly_json = {
        "parts": [
            {"id": "gear_1", "type": "generated",
             "instruction": f"Create a gear with diameter {d_gear1}mm and thickness {thickness}mm",
             "code": gear1_code.strip()},
            {"id": "gear_2", "type": "generated",
             "instruction": f"Create a gear with diameter {d_gear2}mm and thickness {thickness}mm",
             "code": gear2_code.strip()}
        ],
        "constraints": [
            {"type": "tangent", "target": "gear_2", "reference": "gear_1", "axis": "Z"},
            {"type": "align", "target": "gear_2", "reference": "gear_1", "axis": "Z", "method": "center"}
        ]
    }

    prompts = [
        f"Design a two-gear assembly: gear 1 ({d_gear1}mm), gear 2 ({d_gear2}mm), meshed together.",
        f"Create meshed gears: D1={d_gear1}mm, D2={d_gear2}mm, thickness {thickness}mm.",
        f"Generate gear assembly: {d_gear1}mm and {d_gear2}mm gears in tangent contact.",
        f"设计齿轮装配：齿轮1直径{d_gear1}mm，齿轮2直径{d_gear2}mm，啮合状态"
    ]

    return {
        "instruction": random.choice(prompts),
        "input": "",
        "output": json.dumps(assembly_json, ensure_ascii=False)
    }


def generate_flange_shaft_hub_assembly():
    """
    Generate flange-shaft-hub 3-part assembly with mate constraints (new in v3).

    Strategy variations:
    1. Using mate constraint for flange-shaft connection (50%)
    2. Using distance constraint (30%)
    3. Traditional align max (20%)
    """
    # Random parameters
    d_shaft = random.randint(15, 40)
    l_shaft = random.randint(80, 150)
    flange_thickness = random.randint(8, 15)
    flange_diameter = d_shaft * 3 + random.randint(20, 40)
    bolt_count = random.choice([4, 6, 8])
    bolt_circle_d = flange_diameter * 0.7

    l_hub = random.randint(20, 40)
    clearance = random.choice([0.1, 0.2])
    d_hole = d_shaft + clearance
    d_hub_outer = d_hole * 2 + random.randint(15, 25)

    # Flange code
    flange_code = f"""import cadquery as cq
d_flange = {flange_diameter}
d_shaft = {d_shaft}
bolt_count = {bolt_count}
bolt_circle_d = {bolt_circle_d}
result = (
    cq.Workplane("XY")
    .circle(d_flange/2)
    .extrude({flange_thickness})
    .faces(">Z")
    .workplane()
    .hole(d_shaft + 0.2)
    .faces(">Z")
    .workplane()
    .polarArray(bolt_circle_d/2, 0, 360, bolt_count)
    .circle(3)
    .cutThruAll()
)"""

    # Shaft code
    shaft_code = f"""import cadquery as cq
result = (
    cq.Workplane("XY")
    .circle({d_shaft/2})
    .extrude({l_shaft})
    .faces(">Z")
    .chamfer({round(random.uniform(0.5, 1.5), 1)})
)"""

    # Hub code
    hub_code = f"""import cadquery as cq
d_hole = {d_hole}
d_outer = {d_hub_outer}
result = (
    cq.Workplane("XY")
    .circle(d_outer/2)
    .extrude({l_hub})
    .faces(">Z")
    .workplane()
    .hole(d_hole)
)"""

    # Choose constraint strategy
    strategy = random.choice(["mate", "mate", "distance", "align_max"])

    if strategy == "mate":
        # Use mate constraint for flange-shaft connection
        constraints = [
            {"type": "align", "target": "shaft_1", "reference": "flange_1", "axis": "XY", "method": "center"},
            {"type": "mate", "target": "shaft_1", "reference": "flange_1",
             "target_face": "bottom", "reference_face": "top", "offset": 0.0},
            {"type": "coaxial", "target": "hub_1", "reference": "shaft_1", "offset": 0.0}
        ]
        shaft_desc = "mated to flange top face"
    elif strategy == "distance":
        constraints = [
            {"type": "align", "target": "shaft_1", "reference": "flange_1", "axis": "XY", "method": "center"},
            {"type": "distance", "target": "shaft_1", "reference": "flange_1",
             "direction": "Z", "distance_value": flange_thickness},
            {"type": "coaxial", "target": "hub_1", "reference": "shaft_1", "offset": 0.0}
        ]
        shaft_desc = f"positioned {flange_thickness}mm from flange"
    else:  # align_max
        constraints = [
            {"type": "align", "target": "shaft_1", "reference": "flange_1", "axis": "XY", "method": "center"},
            {"type": "align", "target": "shaft_1", "reference": "flange_1", "axis": "Z", "method": "max"},
            {"type": "coaxial", "target": "hub_1", "reference": "shaft_1", "offset": 0.0}
        ]
        shaft_desc = "aligned to flange top"

    assembly_json = {
        "parts": [
            {"id": "flange_1", "type": "generated",
             "instruction": f"Create a mounting flange: diameter {flange_diameter}mm, thickness {flange_thickness}mm, {bolt_count} bolt holes",
             "code": flange_code.strip()},
            {"id": "shaft_1", "type": "generated",
             "instruction": f"Create a drive shaft: diameter {d_shaft}mm, length {l_shaft}mm",
             "code": shaft_code.strip()},
            {"id": "hub_1", "type": "generated",
             "instruction": f"Create a hub: fits {d_shaft}mm shaft with {clearance}mm clearance, thickness {l_hub}mm",
             "code": hub_code.strip()}
        ],
        "constraints": constraints
    }

    prompts = [
        f"Design a flange-shaft-hub assembly: {flange_diameter}mm flange with {d_shaft}mm shaft {shaft_desc}, hub mounted on shaft.",
        f"Create mounting assembly: flange D={flange_diameter}mm t={flange_thickness}mm, shaft D={d_shaft}mm L={l_shaft}mm, hub {l_hub}mm.",
        f"Generate 3-part assembly: flange ({bolt_count} bolts), shaft, and hub. Shaft {shaft_desc}.",
        f"设计法兰-轴-轮毂装配：法兰直径{flange_diameter}mm，轴直径{d_shaft}mm，轮毂厚{l_hub}mm"
    ]

    return {
        "instruction": random.choice(prompts),
        "input": "",
        "output": json.dumps(assembly_json, ensure_ascii=False)
    }


def generate_box_shaft_bearing_assembly():
    """
    Generate box-shaft-bearing 3-part housing assembly (complex spatial positioning).

    Uses multiple constraint types for complex positioning.
    """
    # Random parameters
    box_width = random.randint(80, 120)
    box_height = random.randint(60, 100)
    box_depth = random.randint(40, 60)
    wall_thickness = random.randint(4, 8)

    d_shaft = random.randint(15, 30)
    l_shaft = box_width + random.randint(20, 40)

    d_bearing_outer = d_shaft * 1.8 + random.randint(5, 10)
    bearing_width = random.randint(10, 20)

    # Box code
    box_code = f"""import cadquery as cq
result = (
    cq.Workplane("XY")
    .box({box_width}, {box_depth}, {box_height})
    .faces(">Z")
    .shell(-{wall_thickness})
)"""

    # Shaft code
    shaft_code = f"""import cadquery as cq
result = (
    cq.Workplane("XY")
    .circle({d_shaft/2})
    .extrude({l_shaft})
)"""

    # Bearing code
    bearing_code = f"""import cadquery as cq
d_outer = {d_bearing_outer}
d_inner = {d_shaft + 0.5}
width = {bearing_width}
result = (
    cq.Workplane("XY")
    .circle(d_outer/2)
    .circle(d_inner/2)
    .extrude(width)
)"""

    # Complex positioning: shaft through box center, bearing on shaft
    constraints = [
        # Shaft centered in XY, positioned in Z
        {"type": "align", "target": "shaft_1", "reference": "box_1", "axis": "XY", "method": "center"},
        {"type": "align", "target": "shaft_1", "reference": "box_1", "axis": "Z", "method": "center"},
        # Bearing coaxial with shaft, positioned near box edge
        {"type": "coaxial", "target": "bearing_1", "reference": "shaft_1", "offset": 0.0},
        {"type": "distance", "target": "bearing_1", "reference": "box_1",
         "direction": "X", "distance_value": box_width/2 - bearing_width/2}
    ]

    assembly_json = {
        "parts": [
            {"id": "box_1", "type": "generated",
             "instruction": f"Create a housing box: {box_width}x{box_depth}x{box_height}mm, wall thickness {wall_thickness}mm",
             "code": box_code.strip()},
            {"id": "shaft_1", "type": "generated",
             "instruction": f"Create a shaft: diameter {d_shaft}mm, length {l_shaft}mm",
             "code": shaft_code.strip()},
            {"id": "bearing_1", "type": "generated",
             "instruction": f"Create a bearing: outer diameter {d_bearing_outer}mm, inner diameter {d_shaft + 0.5}mm, width {bearing_width}mm",
             "code": bearing_code.strip()}
        ],
        "constraints": constraints
    }

    prompts = [
        f"Design a housing assembly: {box_width}x{box_depth}x{box_height}mm box with shaft through center and bearing support.",
        f"Create box-shaft-bearing assembly: housing {box_width}x{box_depth}mm, shaft D={d_shaft}mm, bearing at wall.",
        f"Generate 3-part housing: box (wall {wall_thickness}mm), shaft {l_shaft}mm long, bearing {bearing_width}mm wide.",
        f"设计箱体装配：箱体{box_width}x{box_depth}x{box_height}mm，轴直径{d_shaft}mm穿过中心，轴承支撑"
    ]

    return {
        "instruction": random.choice(prompts),
        "input": "",
        "output": json.dumps(assembly_json, ensure_ascii=False)
    }


def generate_multi_layer_assembly():
    """
    Generate multi-layer assembly using equal constraint (new configuration in v3).

    Uses equal constraint to align base faces of all layers.
    """
    layer_count = random.randint(3, 4)
    heights = [random.randint(10, 30) for _ in range(layer_count)]
    base_size = 50

    parts = []
    layer_ids = []

    for i in range(layer_count):
        layer_id = f"layer_{i}"
        layer_ids.append(layer_id)
        size = base_size + i * 5
        height = heights[i]

        code = f"""import cadquery as cq
result = (
    cq.Workplane("XY")
    .rect({size}, {size})
    .extrude({height})
)"""

        parts.append({
            "id": layer_id,
            "type": "generated",
            "instruction": f"Create a rectangular plate {size}x{size}mm, height {height}mm",
            "code": code.strip()
        })

    # Use equal constraint to align all bottom faces, then stack with distance
    constraints = [
        {"type": "equal", "targets": layer_ids, "axis": "Z", "coordinate": "min"}
    ]

    # Add stacking constraints
    cumulative_height = 0
    for i in range(1, layer_count):
        cumulative_height += heights[i-1]
        constraints.append({
            "type": "distance",
            "target": layer_ids[i],
            "reference": layer_ids[0],
            "direction": "Z",
            "distance_value": cumulative_height
        })

    assembly_json = {
        "parts": parts,
        "constraints": constraints
    }

    prompts = [
        f"Design a {layer_count}-layer stacked assembly with aligned bases.",
        f"Create {layer_count} stacked rectangular plates with bottom faces aligned.",
        f"Generate multi-layer assembly: {layer_count} layers stacked vertically.",
        f"设计{layer_count}层装配：底面对齐，垂直堆叠"
    ]

    return {
        "instruction": random.choice(prompts),
        "input": "",
        "output": json.dumps(assembly_json, ensure_ascii=False)
    }


def generate_dataset(mode="train", output_dir="data/phase2/v3"):
    """
    Generate v3 assembly dataset with extended constraints and configurations.

    Args:
        mode: "train", "test", or "mini"
        output_dir: Output directory for JSONL files
    """
    if mode == "train":
        total_samples = 4000
        output_file = f"{output_dir}/train_dataset_assembly_v3.jsonl"
    elif mode == "test":
        total_samples = 800
        output_file = f"{output_dir}/test_dataset_assembly_v3.jsonl"
    else:  # mini
        total_samples = 100
        output_file = f"{output_dir}/mini_dataset_assembly_v3.jsonl"

    # Configuration distribution
    shaft_hub_count = int(total_samples * 0.40)
    flange_shaft_hub_count = int(total_samples * 0.30)
    box_shaft_bearing_count = int(total_samples * 0.15)
    gear_gear_count = int(total_samples * 0.10)
    multi_layer_count = total_samples - (shaft_hub_count + flange_shaft_hub_count +
                                          box_shaft_bearing_count + gear_gear_count)

    print(f"Generating {total_samples} samples for {mode} set...")
    print(f"  Shaft-Hub: {shaft_hub_count}")
    print(f"  Flange-Shaft-Hub: {flange_shaft_hub_count}")
    print(f"  Box-Shaft-Bearing: {box_shaft_bearing_count}")
    print(f"  Gear-Gear: {gear_gear_count}")
    print(f"  Multi-Layer: {multi_layer_count}")

    os.makedirs(output_dir, exist_ok=True)

    samples = []
    validation_failures = 0

    # Generate samples
    with tqdm(total=total_samples, desc=f"Generating {mode} data") as pbar:
        # Shaft-Hub samples
        for _ in range(shaft_hub_count):
            try:
                sample = generate_shaft_hub_with_coaxial()
                # Validate
                validate_assembly_json(sample["output"])
                samples.append(sample)
                pbar.update(1)
            except Exception as e:
                validation_failures += 1
                print(f"\nValidation failed: {e}")
                continue

        # Gear-Gear samples
        for _ in range(gear_gear_count):
            try:
                sample = generate_gear_gear_assembly()
                validate_assembly_json(sample["output"])
                samples.append(sample)
                pbar.update(1)
            except Exception as e:
                validation_failures += 1
                continue

        # Flange-Shaft-Hub samples
        for _ in range(flange_shaft_hub_count):
            try:
                sample = generate_flange_shaft_hub_assembly()
                validate_assembly_json(sample["output"])
                samples.append(sample)
                pbar.update(1)
            except Exception as e:
                validation_failures += 1
                continue

        # Box-Shaft-Bearing samples
        for _ in range(box_shaft_bearing_count):
            try:
                sample = generate_box_shaft_bearing_assembly()
                validate_assembly_json(sample["output"])
                samples.append(sample)
                pbar.update(1)
            except Exception as e:
                validation_failures += 1
                continue

        # Multi-Layer samples
        for _ in range(multi_layer_count):
            try:
                sample = generate_multi_layer_assembly()
                validate_assembly_json(sample["output"])
                samples.append(sample)
                pbar.update(1)
            except Exception as e:
                validation_failures += 1
                continue

    # Write to file
    with open(output_file, 'w', encoding='utf-8') as f:
        for sample in samples:
            f.write(json.dumps(sample, ensure_ascii=False) + '\n')

    print(f"\nGeneration complete!")
    print(f"  Total samples: {len(samples)}")
    print(f"  Validation failures: {validation_failures}")
    print(f"  Success rate: {len(samples)/total_samples*100:.1f}%")
    print(f"  Output: {output_file}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate Phase 2 v3 assembly training data")
    parser.add_argument("--mode", choices=["train", "test", "mini"], default="train",
                       help="Dataset mode: train (4000), test (800), or mini (100)")
    args = parser.parse_args()

    generate_dataset(mode=args.mode)
