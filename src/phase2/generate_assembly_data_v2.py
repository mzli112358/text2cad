"""
Large-scale JSON assembly data generation for Phase 2 training.

Generates 2400 samples with three configurations:
- Shaft-Hub (60%): Basic 2-part assembly
- Flange-Shaft-Hub (30%): 3-part assembly with mounting
- Box-Shaft-Bearing (10%): Complex 3-part housing assembly
"""

import json
import random
import argparse
from tqdm import tqdm
from .assembly_solver_v2 import solve_assembly_from_json
from .assembly_schema import validate_assembly_json


def generate_shaft_hub_sample():
    """
    Generate a shaft-hub assembly sample.

    Configuration:
    - Shaft: Cylindrical part with optional chamfer
    - Hub: Hollow cylinder that fits on the shaft with clearance
    - Constraints: XY center (coaxial) + Z center
    """
    # Random parameters
    d_shaft = random.randint(10, 50)  # 10-50mm diameter
    l_shaft = random.randint(50, 150)  # 50-150mm length
    l_hub = random.randint(10, 40)  # 10-40mm thickness
    clearance = random.choice([0.05, 0.1, 0.2, 0.5])  # Clearance fit
    chamfer = round(random.uniform(0.5, 2.0), 1)

    # Calculate derived dimensions
    d_hole = d_shaft + clearance
    d_outer = d_hole * 2 + random.randint(10, 30)

    # Generate shaft code
    shaft_code = f"""import cadquery as cq
result = (
    cq.Workplane("XY")
    .circle({d_shaft/2})
    .extrude({l_shaft})
    .faces(">Z")
    .chamfer({chamfer})
)"""

    # Generate hub code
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

    # Construct assembly JSON
    assembly_json = {
        "parts": [
            {
                "id": "shaft_1",
                "type": "generated",
                "instruction": f"Create a drive shaft with diameter {d_shaft}mm and length {l_shaft}mm",
                "code": shaft_code.strip()
            },
            {
                "id": "hub_1",
                "type": "generated",
                "instruction": f"Create a hub to fit a {d_shaft}mm shaft with {clearance}mm clearance, thickness {l_hub}mm",
                "code": hub_code.strip()
            }
        ],
        "constraints": [
            {"type": "align", "target": "hub_1", "reference": "shaft_1", "axis": "XY", "method": "center"},
            {"type": "align", "target": "hub_1", "reference": "shaft_1", "axis": "Z", "method": "center"}
        ]
    }

    # Diversify prompt styles (4 variations)
    prompts = [
        # Style 1: Imperative detailed
        f"Design an assembly: {d_shaft}mm diameter shaft ({l_shaft}mm long) with a centered hub ({l_hub}mm thick, {clearance}mm clearance).",

        # Style 2: Technical specification
        f"Create a shaft-hub assembly. Shaft: D={d_shaft}mm, L={l_shaft}mm. Hub: thickness {l_hub}mm, clearance {clearance}mm, mounted at center.",

        # Style 3: Minimal
        f"Generate an assembly with a {d_shaft}x{l_shaft}mm shaft and a {l_hub}mm hub centered on it. Use {clearance}mm clearance fit.",

        # Style 4: Chinese
        f"设计轴-轮毂装配：轴直径{d_shaft}mm长{l_shaft}mm，轮毂厚{l_hub}mm间隙{clearance}mm居中安装"
    ]

    return {
        "instruction": random.choice(prompts),
        "input": "",
        "output": json.dumps(assembly_json, ensure_ascii=False, indent=2)
    }


def generate_flange_shaft_hub_sample():
    """
    Generate a flange-shaft-hub assembly sample.

    Configuration:
    - Flange: Circular plate with bolt holes
    - Shaft: Mounted on the flange
    - Hub: Fits on the shaft
    - Constraints: 4 constraints for proper mounting
    """
    # Random parameters
    d_shaft = random.randint(15, 40)
    l_shaft = random.randint(60, 120)
    l_hub = random.randint(15, 35)
    clearance = random.choice([0.1, 0.2, 0.5])

    # Flange dimensions
    d_flange = d_shaft * 3 + random.randint(20, 50)
    t_flange = random.randint(5, 15)

    # Hub dimensions
    d_hole = d_shaft + clearance
    d_hub_outer = d_hole * 2 + random.randint(15, 30)

    # Generate flange code
    flange_code = f"""import cadquery as cq
result = (
    cq.Workplane("XY")
    .circle({d_flange/2})
    .extrude({t_flange})
)"""

    # Generate shaft code
    shaft_code = f"""import cadquery as cq
result = (
    cq.Workplane("XY")
    .circle({d_shaft/2})
    .extrude({l_shaft})
)"""

    # Generate hub code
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

    # Construct assembly JSON
    assembly_json = {
        "parts": [
            {
                "id": "flange_1",
                "type": "generated",
                "instruction": f"Create a circular flange with diameter {d_flange}mm and thickness {t_flange}mm",
                "code": flange_code.strip()
            },
            {
                "id": "shaft_1",
                "type": "generated",
                "instruction": f"Create a shaft with diameter {d_shaft}mm and length {l_shaft}mm",
                "code": shaft_code.strip()
            },
            {
                "id": "hub_1",
                "type": "generated",
                "instruction": f"Create a hub for {d_shaft}mm shaft with {clearance}mm clearance, thickness {l_hub}mm",
                "code": hub_code.strip()
            }
        ],
        "constraints": [
            # Flange and shaft coaxial
            {"type": "align", "target": "shaft_1", "reference": "flange_1", "axis": "XY", "method": "center"},
            # Shaft mounted on flange (shaft bottom touches flange top)
            {"type": "align", "target": "shaft_1", "reference": "flange_1", "axis": "Z", "method": "max"},
            # Hub coaxial with shaft
            {"type": "align", "target": "hub_1", "reference": "shaft_1", "axis": "XY", "method": "center"},
            # Hub centered on shaft
            {"type": "align", "target": "hub_1", "reference": "shaft_1", "axis": "Z", "method": "center"}
        ]
    }

    # Diversify prompts
    prompts = [
        f"Design a flange-mounted shaft assembly: flange D={d_flange}mm (t={t_flange}mm), shaft D={d_shaft}mm (L={l_shaft}mm), hub thickness {l_hub}mm with {clearance}mm clearance.",
        f"Create an assembly with a {d_flange}mm flange, {d_shaft}x{l_shaft}mm shaft mounted on top, and a {l_hub}mm hub centered on the shaft.",
        f"Generate flange-shaft-hub assembly: flange {d_flange}mm, shaft {d_shaft}x{l_shaft}mm, hub {l_hub}mm with {clearance}mm clearance.",
        f"设计法兰-轴-轮毂装配：法兰直径{d_flange}mm厚{t_flange}mm，轴{d_shaft}x{l_shaft}mm，轮毂{l_hub}mm间隙{clearance}mm"
    ]

    return {
        "instruction": random.choice(prompts),
        "input": "",
        "output": json.dumps(assembly_json, ensure_ascii=False, indent=2)
    }


def generate_box_shaft_bearing_sample():
    """
    Generate a box-shaft-bearing assembly sample.

    Configuration:
    - Box: Hollow rectangular housing
    - Shaft: Horizontal shaft through the box
    - Bearing: Cylindrical bearing on the shaft
    - Constraints: 5 constraints for complex assembly
    """
    # Random parameters
    d_shaft = random.randint(10, 30)
    l_shaft = random.randint(80, 150)

    # Box dimensions
    box_w = random.randint(60, 100)
    box_h = random.randint(50, 90)
    box_d = random.randint(40, 70)
    wall_t = random.randint(3, 8)

    # Bearing dimensions
    d_bearing = d_shaft + random.uniform(1.0, 3.0)
    l_bearing = random.randint(15, 30)

    # Generate box code
    box_code = f"""import cadquery as cq
result = (
    cq.Workplane("XY")
    .box({box_w}, {box_d}, {box_h})
    .faces(">Z")
    .shell(-{wall_t})
)"""

    # Generate shaft code
    shaft_code = f"""import cadquery as cq
result = (
    cq.Workplane("XY")
    .circle({d_shaft/2})
    .extrude({l_shaft})
)"""

    # Generate bearing code
    bearing_code = f"""import cadquery as cq
d_outer = {d_bearing}
l_bearing = {l_bearing}
result = (
    cq.Workplane("XY")
    .circle(d_outer/2)
    .extrude(l_bearing)
    .faces(">Z")
    .workplane()
    .hole({d_shaft})
)"""

    # Construct assembly JSON
    assembly_json = {
        "parts": [
            {
                "id": "box_1",
                "type": "generated",
                "instruction": f"Create a housing box {box_w}x{box_d}x{box_h}mm with wall thickness {wall_t}mm",
                "code": box_code.strip()
            },
            {
                "id": "shaft_1",
                "type": "generated",
                "instruction": f"Create a shaft with diameter {d_shaft}mm and length {l_shaft}mm",
                "code": shaft_code.strip()
            },
            {
                "id": "bearing_1",
                "type": "generated",
                "instruction": f"Create a bearing for {d_shaft}mm shaft, outer diameter {d_bearing:.1f}mm, length {l_bearing}mm",
                "code": bearing_code.strip()
            }
        ],
        "constraints": [
            # Shaft centered in box (XY)
            {"type": "align", "target": "shaft_1", "reference": "box_1", "axis": "XY", "method": "center"},
            # Shaft centered in box (Z)
            {"type": "align", "target": "shaft_1", "reference": "box_1", "axis": "Z", "method": "center"},
            # Bearing coaxial with shaft
            {"type": "align", "target": "bearing_1", "reference": "shaft_1", "axis": "XY", "method": "center"},
            # Bearing at shaft center
            {"type": "align", "target": "bearing_1", "reference": "shaft_1", "axis": "Z", "method": "center"},
            # Bearing centered in box height
            {"type": "align", "target": "bearing_1", "reference": "box_1", "axis": "Z", "method": "center"}
        ]
    }

    # Diversify prompts
    prompts = [
        f"Design a bearing housing assembly: box {box_w}x{box_d}x{box_h}mm (wall {wall_t}mm), shaft D={d_shaft}mm L={l_shaft}mm, bearing D={d_bearing:.1f}mm L={l_bearing}mm.",
        f"Create an assembly with a {box_w}x{box_d}x{box_h}mm housing, {d_shaft}x{l_shaft}mm shaft centered inside, and a {l_bearing}mm bearing on the shaft.",
        f"Generate box-shaft-bearing assembly: housing {box_w}x{box_d}x{box_h}mm, shaft {d_shaft}x{l_shaft}mm, bearing {d_bearing:.1f}x{l_bearing}mm.",
        f"设计轴承箱装配：箱体{box_w}x{box_d}x{box_h}mm壁厚{wall_t}mm，轴{d_shaft}x{l_shaft}mm，轴承外径{d_bearing:.1f}mm长{l_bearing}mm"
    ]

    return {
        "instruction": random.choice(prompts),
        "input": "",
        "output": json.dumps(assembly_json, ensure_ascii=False, indent=2)
    }


def validate_sample(sample, verbose=False):
    """
    Validate a generated sample by:
    1. Parsing JSON schema
    2. Executing code and solving assembly
    3. Checking assembly validity

    Args:
        sample: Sample dictionary with instruction, input, output
        verbose: Print detailed error information

    Returns:
        (is_valid, error_message)
    """
    try:
        # Step 1: Parse JSON schema
        plan = validate_assembly_json(sample['output'])

        # Step 2: Solve assembly
        assembly = solve_assembly_from_json(sample['output'], debug=False)

        # Step 3: Check all parts are in assembly
        # Note: assembly.objects includes a root UUID, so we check if all part IDs exist
        part_ids = {part.id for part in plan.parts}
        assembly_part_ids = {name for name in assembly.objects.keys() if not '-' in str(name) or name in part_ids}

        if not part_ids.issubset(assembly.objects.keys()):
            missing = part_ids - assembly.objects.keys()
            return False, f"Missing parts in assembly: {missing}"

        return True, None

    except Exception as e:
        if verbose:
            return False, f"{type(e).__name__}: {str(e)}"
        return False, str(e)


def generate_dataset(total_samples, output_file, config_distribution=None, validate_all=True):
    """
    Generate a complete dataset with specified distribution of configurations.

    Args:
        total_samples: Number of samples to generate
        output_file: Path to output JSONL file
        config_distribution: Dict with 'shaft_hub', 'flange_shaft_hub', 'box_shaft_bearing' percentages
        validate_all: If True, validate each sample before adding to dataset

    Returns:
        Statistics dictionary
    """
    if config_distribution is None:
        config_distribution = {
            'shaft_hub': 0.6,
            'flange_shaft_hub': 0.3,
            'box_shaft_bearing': 0.1
        }

    # Calculate target counts
    target_counts = {
        'shaft_hub': int(total_samples * config_distribution['shaft_hub']),
        'flange_shaft_hub': int(total_samples * config_distribution['flange_shaft_hub']),
        'box_shaft_bearing': int(total_samples * config_distribution['box_shaft_bearing'])
    }

    # Adjust to match total_samples exactly
    diff = total_samples - sum(target_counts.values())
    target_counts['shaft_hub'] += diff

    print(f"Target distribution:")
    print(f"  Shaft-Hub: {target_counts['shaft_hub']}")
    print(f"  Flange-Shaft-Hub: {target_counts['flange_shaft_hub']}")
    print(f"  Box-Shaft-Bearing: {target_counts['box_shaft_bearing']}")
    print()

    valid_samples = []
    stats = {
        'total_attempts': 0,
        'valid_samples': 0,
        'failed_validation': 0,
        'errors': {},
        'by_type': {k: 0 for k in target_counts.keys()}
    }

    # Create generation order (randomized)
    generation_queue = []
    for config_type, count in target_counts.items():
        generation_queue.extend([config_type] * count)
    random.shuffle(generation_queue)

    # Generator functions
    generators = {
        'shaft_hub': generate_shaft_hub_sample,
        'flange_shaft_hub': generate_flange_shaft_hub_sample,
        'box_shaft_bearing': generate_box_shaft_bearing_sample
    }

    # Generate samples
    with tqdm(total=total_samples, desc="Generating samples") as pbar:
        for config_type in generation_queue:
            stats['total_attempts'] += 1

            # Generate sample
            try:
                sample = generators[config_type]()
            except Exception as e:
                error_key = f"generation_{type(e).__name__}"
                stats['errors'][error_key] = stats['errors'].get(error_key, 0) + 1
                continue

            # Validate if required
            if validate_all:
                is_valid, error_msg = validate_sample(sample, verbose=False)

                if not is_valid:
                    stats['failed_validation'] += 1
                    error_key = error_msg.split(':')[0] if ':' in error_msg else error_msg[:30]
                    stats['errors'][error_key] = stats['errors'].get(error_key, 0) + 1
                    continue

            # Add to valid samples
            valid_samples.append(sample)
            stats['valid_samples'] += 1
            stats['by_type'][config_type] += 1
            pbar.update(1)

            # Early termination check
            if stats['total_attempts'] > total_samples * 2:
                print(f"\n[WARNING] High failure rate detected ({stats['failed_validation']}/{stats['total_attempts']})")
                print("Stopping to prevent infinite loop")
                break

    # Write to JSONL
    print(f"\nWriting {len(valid_samples)} samples to {output_file}...")
    with open(output_file, 'w', encoding='utf-8') as f:
        for sample in valid_samples:
            f.write(json.dumps(sample, ensure_ascii=False) + '\n')

    # Print statistics
    print("\n" + "="*60)
    print("Generation Statistics")
    print("="*60)
    print(f"Total attempts: {stats['total_attempts']}")
    print(f"Valid samples: {stats['valid_samples']}")
    print(f"Failed validation: {stats['failed_validation']}")
    print(f"Success rate: {stats['valid_samples']/stats['total_attempts']*100:.1f}%")
    print()
    print("Samples by type:")
    for config_type, count in stats['by_type'].items():
        print(f"  {config_type}: {count}")
    print()

    if stats['errors']:
        print("Top errors:")
        sorted_errors = sorted(stats['errors'].items(), key=lambda x: x[1], reverse=True)
        for error, count in sorted_errors[:5]:
            print(f"  {error}: {count}")

    return stats


def main():
    parser = argparse.ArgumentParser(description="Generate assembly training data for Phase 2")
    parser.add_argument(
        '--mode',
        type=str,
        default='train',
        choices=['train', 'test', 'mini'],
        help='Generation mode: train (2000), test (400), mini (50 for testing)'
    )
    parser.add_argument(
        '--output',
        type=str,
        help='Output JSONL file path (auto-generated if not specified)'
    )
    parser.add_argument(
        '--no-validate',
        action='store_true',
        help='Skip validation (faster but may include invalid samples)'
    )

    args = parser.parse_args()

    # Determine sample count and output path
    if args.mode == 'train':
        total_samples = 2000
        default_output = "data_generation/train_dataset_assembly_v2.jsonl"
    elif args.mode == 'test':
        total_samples = 400
        default_output = "data_generation/test_dataset_assembly_v2.jsonl"
    else:  # mini
        total_samples = 50
        default_output = "data_generation/mini_dataset_assembly_v2.jsonl"

    output_file = args.output if args.output else default_output

    print("="*60)
    print("Assembly Data Generation v2")
    print("="*60)
    print(f"Mode: {args.mode}")
    print(f"Target samples: {total_samples}")
    print(f"Output: {output_file}")
    print(f"Validation: {'Disabled' if args.no_validate else 'Enabled'}")
    print("="*60)
    print()

    # Generate dataset
    stats = generate_dataset(
        total_samples=total_samples,
        output_file=output_file,
        validate_all=not args.no_validate
    )

    print(f"\n[OK] Dataset generation complete!")
    print(f"Generated {stats['valid_samples']} valid samples")


if __name__ == "__main__":
    main()
