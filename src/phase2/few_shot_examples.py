"""
Few-shot Examples for Baseline Models (P0.1)

This file contains 7 high-quality examples covering different constraint types.
These examples will be used in the prompt for GPT-4, Claude, and other baseline models.

Created: 2026-01-20
"""

FEW_SHOT_EXAMPLES = [
    # Example 1: Coaxial constraint (most common)
    {
        "instruction": "Generate assembly: 47x148mm shaft, 29mm hub coaxially mounted.",
        "output": """{
  "parts": [
    {
      "id": "shaft_1",
      "type": "generated",
      "instruction": "Create a drive shaft with diameter 47mm and length 148mm",
      "code": "import cadquery as cq\\nresult = (\\n    cq.Workplane(\\"XY\\")\\n    .circle(23.5)\\n    .extrude(148)\\n    .faces(\\">Z\\")\\n    .chamfer(1.6)\\n)"
    },
    {
      "id": "hub_1",
      "type": "generated",
      "instruction": "Create a hub to fit a 47mm shaft with 0.1mm clearance",
      "code": "import cadquery as cq\\nd_hole = 47.1\\nd_outer = 105.2\\nresult = (\\n    cq.Workplane(\\"XY\\")\\n    .circle(d_outer/2)\\n    .extrude(29)\\n    .faces(\\">Z\\")\\n    .workplane()\\n    .hole(d_hole)\\n)"
    }
  ],
  "constraints": [
    {
      "type": "coaxial",
      "target": "hub_1",
      "reference": "shaft_1",
      "offset": 0.0
    }
  ]
}"""
    },

    # Example 2: Align + Distance constraint
    {
        "instruction": "Design a shaft-hub assembly: 42mm diameter shaft (142mm long), hub positioned 18.4mm from shaft end.",
        "output": """{
  "parts": [
    {
      "id": "shaft_1",
      "type": "generated",
      "instruction": "Create a drive shaft with diameter 42mm and length 142mm",
      "code": "import cadquery as cq\\nresult = (\\n    cq.Workplane(\\"XY\\")\\n    .circle(21.0)\\n    .extrude(142)\\n    .faces(\\">Z\\")\\n    .chamfer(1.8)\\n)"
    },
    {
      "id": "hub_1",
      "type": "generated",
      "instruction": "Create a hub to fit a 42mm shaft with 0.05mm clearance",
      "code": "import cadquery as cq\\nd_hole = 42.05\\nd_outer = 98.1\\nresult = (\\n    cq.Workplane(\\"XY\\")\\n    .circle(d_outer/2)\\n    .extrude(25)\\n    .faces(\\">Z\\")\\n    .workplane()\\n    .hole(d_hole)\\n)"
    }
  ],
  "constraints": [
    {
      "type": "align",
      "target": "hub_1",
      "reference": "shaft_1",
      "axis": "XY",
      "method": "center"
    },
    {
      "type": "distance",
      "target": "hub_1",
      "reference": "shaft_1",
      "direction": "Z",
      "distance_value": 18.4
    }
  ]
}"""
    },

    # Example 3: Center alignment (XY + Z)
    {
        "instruction": "Generate assembly: 45x118mm shaft, 25mm hub centered on shaft.",
        "output": """{
  "parts": [
    {
      "id": "shaft_1",
      "type": "generated",
      "instruction": "Create a drive shaft with diameter 45mm and length 118mm",
      "code": "import cadquery as cq\\nresult = (\\n    cq.Workplane(\\"XY\\")\\n    .circle(22.5)\\n    .extrude(118)\\n    .faces(\\">Z\\")\\n    .chamfer(1.5)\\n)"
    },
    {
      "id": "hub_1",
      "type": "generated",
      "instruction": "Create a hub to fit a 45mm shaft with 0.5mm clearance",
      "code": "import cadquery as cq\\nd_hole = 45.5\\nd_outer = 103.0\\nresult = (\\n    cq.Workplane(\\"XY\\")\\n    .circle(d_outer/2)\\n    .extrude(25)\\n    .faces(\\">Z\\")\\n    .workplane()\\n    .hole(d_hole)\\n)"
    }
  ],
  "constraints": [
    {
      "type": "align",
      "target": "hub_1",
      "reference": "shaft_1",
      "axis": "XY",
      "method": "center"
    },
    {
      "type": "align",
      "target": "hub_1",
      "reference": "shaft_1",
      "axis": "Z",
      "method": "center"
    }
  ]
}"""
    },

    # Example 4: Mate constraint (face mating)
    {
        "instruction": "Design a shaft-hub assembly: 26mm diameter shaft (138mm long), hub mated to shaft top face.",
        "output": """{
  "parts": [
    {
      "id": "shaft_1",
      "type": "generated",
      "instruction": "Create a drive shaft with diameter 26mm and length 138mm",
      "code": "import cadquery as cq\\nresult = (\\n    cq.Workplane(\\"XY\\")\\n    .circle(13.0)\\n    .extrude(138)\\n    .faces(\\">Z\\")\\n    .chamfer(1.6)\\n)"
    },
    {
      "id": "hub_1",
      "type": "generated",
      "instruction": "Create a hub to fit a 26mm shaft with 0.5mm clearance",
      "code": "import cadquery as cq\\nd_hole = 26.5\\nd_outer = 82.0\\nresult = (\\n    cq.Workplane(\\"XY\\")\\n    .circle(d_outer/2)\\n    .extrude(40)\\n    .faces(\\">Z\\")\\n    .workplane()\\n    .hole(d_hole)\\n)"
    }
  ],
  "constraints": [
    {
      "type": "align",
      "target": "hub_1",
      "reference": "shaft_1",
      "axis": "XY",
      "method": "center"
    },
    {
      "type": "mate",
      "target": "hub_1",
      "reference": "shaft_1",
      "target_face": "bottom",
      "reference_face": "top",
      "offset": 0.0
    }
  ]
}"""
    },

    # Example 5: Chinese instruction - coaxial
    {
        "instruction": "设计轴-轮毂装配：轴直径34mm长108mm，轮毂coaxially mounted",
        "output": """{
  "parts": [
    {
      "id": "shaft_1",
      "type": "generated",
      "instruction": "Create a drive shaft with diameter 34mm and length 108mm",
      "code": "import cadquery as cq\\nresult = (\\n    cq.Workplane(\\"XY\\")\\n    .circle(17.0)\\n    .extrude(108)\\n    .faces(\\">Z\\")\\n    .chamfer(1.0)\\n)"
    },
    {
      "id": "hub_1",
      "type": "generated",
      "instruction": "Create a hub to fit a 34mm shaft with 0.05mm clearance",
      "code": "import cadquery as cq\\nd_hole = 34.05\\nd_outer = 91.1\\nresult = (\\n    cq.Workplane(\\"XY\\")\\n    .circle(d_outer/2)\\n    .extrude(12)\\n    .faces(\\">Z\\")\\n    .workplane()\\n    .hole(d_hole)\\n)"
    }
  ],
  "constraints": [
    {
      "type": "coaxial",
      "target": "hub_1",
      "reference": "shaft_1",
      "offset": 0.0
    }
  ]
}"""
    },
]

def format_few_shot_prompt(examples=None):
    """
    Format few-shot examples into a prompt string.

    Args:
        examples: List of example dicts (defaults to FEW_SHOT_EXAMPLES)

    Returns:
        Formatted prompt string with examples
    """
    if examples is None:
        examples = FEW_SHOT_EXAMPLES

    prompt = "You are an expert CAD assembly code generator. Given a natural language description of a mechanical assembly, generate a JSON structure containing:\n"
    prompt += "1. Part specifications (each part with CadQuery Python code)\n"
    prompt += "2. Assembly constraints (coaxial, align, distance, mate, etc.)\n\n"
    prompt += "Here are some examples:\n\n"

    for i, example in enumerate(examples, 1):
        prompt += f"Example {i}:\n"
        prompt += f"Input: {example['instruction']}\n"
        prompt += f"Output:\n{example['output']}\n\n"

    prompt += "Now generate the assembly JSON for the following instruction:\n"
    prompt += "Input: {instruction}\n"
    prompt += "Output:"

    return prompt

# For quick testing
if __name__ == "__main__":
    print(f"Loaded {len(FEW_SHOT_EXAMPLES)} few-shot examples")
    print("\nConstraint types covered:")
    constraint_types = set()
    for ex in FEW_SHOT_EXAMPLES:
        import json
        output = json.loads(ex['output'])
        for constraint in output['constraints']:
            constraint_types.add(constraint['type'])
    print(f"  - {', '.join(sorted(constraint_types))}")

    print("\nPrompt length: ~", len(format_few_shot_prompt()) // 4, "tokens (estimated)")
