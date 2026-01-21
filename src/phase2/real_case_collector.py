"""
P0.3: Real-World CAD Case Collector and Tester

Collects real-world CAD assembly requirements and tests model performance
on authentic engineering scenarios.

Created: 2026-01-20
Author: Text-to-CadQuery Project
"""

import json
import os
import re
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional
import sys

# Import evaluation functions
sys.path.append(os.path.dirname(__file__))
from evaluate_assembly import (
    evaluate_level1_syntax,
    evaluate_level2_execution,
    evaluate_level3_constraint,
    EvaluationResult,
    compute_statistics,
    print_report
)

# ==================== Configuration ====================

PROJECT_ROOT = Path(__file__).parent.parent.parent
REAL_CASES_DIR = PROJECT_ROOT / "data" / "real_cases"
RESULTS_DIR = PROJECT_ROOT / "evaluation_results" / "real_cases"

# Create directories
REAL_CASES_DIR.mkdir(parents=True, exist_ok=True)
RESULTS_DIR.mkdir(parents=True, exist_ok=True)

# ==================== Case Templates ====================

CASE_TEMPLATES = {
    "shaft_bearing": {
        "category": "Power Transmission",
        "description": "Shaft with bearing assembly",
        "example": "Design a 25mm diameter shaft with two ball bearings at each end, total length 150mm"
    },
    "gear_assembly": {
        "category": "Power Transmission",
        "description": "Gear train assembly",
        "example": "Create a two-gear assembly: 20-tooth driver gear meshing with 40-tooth driven gear, module 2mm"
    },
    "flange_coupling": {
        "category": "Connections",
        "description": "Flanged coupling joint",
        "example": "Design a flanged coupling: two 100mm diameter flanges connected by 6 M10 bolts on 80mm PCD"
    },
    "bracket_mount": {
        "category": "Structural",
        "description": "Mounting bracket assembly",
        "example": "Create an L-bracket: vertical plate 100x80mm, horizontal plate 80x60mm, 4 mounting holes"
    },
    "valve_assembly": {
        "category": "Fluid Systems",
        "description": "Simple valve mechanism",
        "example": "Design a gate valve: body 50mm diameter, gate plate slides vertically, 4 bolt mounting flange"
    },
    "pulley_system": {
        "category": "Power Transmission",
        "description": "Pulley and belt assembly",
        "example": "Create pulley system: 80mm driver pulley, 120mm driven pulley, center distance 200mm"
    }
}

# ==================== Case Management ====================

class RealCaseManager:
    """Manages real-world test cases."""

    def __init__(self, cases_file: Path = REAL_CASES_DIR / "cases.jsonl"):
        self.cases_file = cases_file
        self.cases = self.load_cases()

    def load_cases(self) -> List[Dict]:
        """Load existing cases from file."""
        if not self.cases_file.exists():
            return []

        cases = []
        with open(self.cases_file, 'r', encoding='utf-8') as f:
            for line in f:
                cases.append(json.loads(line))
        return cases

    def save_case(self, case: Dict):
        """Save a new case to file."""
        with open(self.cases_file, 'a', encoding='utf-8') as f:
            f.write(json.dumps(case, ensure_ascii=False) + '\n')
        self.cases.append(case)

    def add_manual_case(self, instruction: str, category: str, difficulty: str,
                       source: str = "manual", notes: str = ""):
        """
        Add a manually created test case.

        Args:
            instruction: Natural language assembly instruction
            category: Category (e.g., "Power Transmission", "Structural")
            difficulty: "easy", "medium", "hard"
            source: Source of the case
            notes: Additional notes
        """
        case = {
            "id": f"real_{len(self.cases) + 1:04d}",
            "instruction": instruction,
            "category": category,
            "difficulty": difficulty,
            "source": source,
            "notes": notes,
            "created_at": datetime.now().isoformat(),
            "ground_truth": None  # To be filled by expert if available
        }

        self.save_case(case)
        print(f"✅ Added case: {case['id']}")
        return case

    def add_from_grabcad_description(self, description: str, url: str = ""):
        """
        Add case from GrabCAD description.

        Args:
            description: CAD project description
            url: GrabCAD URL
        """
        # Simple heuristics to extract assembly info
        # In practice, this could use GPT-4 to parse descriptions
        instruction = self._parse_description(description)

        return self.add_manual_case(
            instruction=instruction,
            category="GrabCAD",
            difficulty="medium",
            source=f"GrabCAD: {url}",
            notes=f"Original: {description[:200]}"
        )

    def _parse_description(self, description: str) -> str:
        """
        Parse CAD description into assembly instruction.

        Args:
            description: Raw description text

        Returns:
            Cleaned assembly instruction
        """
        # Remove URLs, special chars
        text = re.sub(r'http\S+', '', description)
        text = re.sub(r'[^\w\s,.-]', '', text)

        # Extract key phrases (basic implementation)
        # In production, use LLM to parse
        return text.strip()[:500]

    def get_cases_by_category(self, category: str) -> List[Dict]:
        """Get all cases in a specific category."""
        return [c for c in self.cases if c['category'] == category]

    def get_cases_by_difficulty(self, difficulty: str) -> List[Dict]:
        """Get all cases of a specific difficulty."""
        return [c for c in self.cases if c['difficulty'] == difficulty]

    def export_to_jsonl(self, output_file: Path):
        """Export cases in evaluation format."""
        with open(output_file, 'w', encoding='utf-8') as f:
            for case in self.cases:
                eval_sample = {
                    "instruction": case['instruction'],
                    "input": "",
                    "output": ""  # Will be generated
                }
                f.write(json.dumps(eval_sample, ensure_ascii=False) + '\n')

        print(f"✅ Exported {len(self.cases)} cases to {output_file}")

# ==================== Interactive Case Creation ====================

def interactive_case_creation():
    """Interactive CLI for creating test cases."""
    manager = RealCaseManager()

    print("\n" + "="*80)
    print("Real-World Test Case Creator")
    print("="*80 + "\n")

    while True:
        print("\nOptions:")
        print("  [1] Add manual case")
        print("  [2] Add from template")
        print("  [3] View all cases")
        print("  [4] Export cases")
        print("  [0] Exit")

        choice = input("\nSelect option: ").strip()

        if choice == '0':
            break

        elif choice == '1':
            print("\n--- Add Manual Case ---")
            instruction = input("Assembly instruction: ").strip()
            if not instruction:
                print("❌ Instruction cannot be empty")
                continue

            print("\nCategories: Power Transmission, Connections, Structural, Fluid Systems, Other")
            category = input("Category: ").strip() or "Other"

            print("\nDifficulty: easy, medium, hard")
            difficulty = input("Difficulty: ").strip() or "medium"

            notes = input("Notes (optional): ").strip()

            manager.add_manual_case(instruction, category, difficulty, notes=notes)

        elif choice == '2':
            print("\n--- Add from Template ---")
            for i, (key, template) in enumerate(CASE_TEMPLATES.items(), 1):
                print(f"  [{i}] {template['category']}: {template['description']}")
                print(f"      Example: {template['example']}")

            template_idx = input("\nSelect template [1-6]: ").strip()
            try:
                template_key = list(CASE_TEMPLATES.keys())[int(template_idx) - 1]
                template = CASE_TEMPLATES[template_key]

                instruction = input(f"Instruction (or use example): ").strip()
                if not instruction:
                    instruction = template['example']

                manager.add_manual_case(
                    instruction=instruction,
                    category=template['category'],
                    difficulty="medium"
                )

            except (ValueError, IndexError):
                print("❌ Invalid template selection")

        elif choice == '3':
            print(f"\n--- All Cases ({len(manager.cases)}) ---")
            for case in manager.cases:
                print(f"\n[{case['id']}] {case['category']} ({case['difficulty']})")
                print(f"  Instruction: {case['instruction'][:100]}...")
                print(f"  Source: {case['source']}")

        elif choice == '4':
            output_file = REAL_CASES_DIR / "real_cases_test.jsonl"
            manager.export_to_jsonl(output_file)

        else:
            print("❌ Invalid option")

    print("\n✅ Saved cases to:", manager.cases_file)

# ==================== Evaluation on Real Cases ====================

def evaluate_on_real_cases(model_path: str, adapter_path: str, max_cases: int = 50):
    """
    Evaluate model on real-world test cases.

    Args:
        model_path: Path to base model
        adapter_path: Path to LoRA adapter
        max_cases: Maximum number of cases to evaluate
    """
    print("\n" + "="*80)
    print("Real-World Case Evaluation")
    print("="*80 + "\n")

    # Load cases
    manager = RealCaseManager()
    if not manager.cases:
        print("❌ No real cases found. Please add cases first.")
        return

    print(f"Loaded {len(manager.cases)} real cases")

    # Load model
    from evaluate_assembly import load_model_and_tokenizer, generate_assembly_json

    print("\nLoading model...")
    model, tokenizer = load_model_and_tokenizer(model_path, adapter_path)

    # Evaluate
    cases_to_eval = manager.cases[:max_cases]
    results = []

    for idx, case in enumerate(cases_to_eval):
        print(f"\n[{idx+1}/{len(cases_to_eval)}] Evaluating: {case['id']}")

        result = EvaluationResult(idx, case['instruction'])

        try:
            # Generate JSON
            generated_json = generate_assembly_json(model, tokenizer, case['instruction'])
            result.generated_json = generated_json

            # Evaluate
            if not evaluate_level1_syntax(result, generated_json):
                results.append(result)
                continue

            if not evaluate_level2_execution(result, generated_json):
                results.append(result)
                continue

            if not evaluate_level3_constraint(result, generated_json):
                results.append(result)
                continue

            result.level4_pass = True

        except Exception as e:
            result.add_error("Generation", str(e))

        results.append(result)

    # Compute statistics
    stats = compute_statistics(results)

    print("\n" + "="*80)
    print("REAL-WORLD EVALUATION RESULTS")
    print("="*80)
    print_report(stats)

    # Save results
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    results_file = RESULTS_DIR / f"real_cases_{timestamp}.json"

    report = {
        "timestamp": datetime.now().isoformat(),
        "model_path": model_path,
        "adapter_path": adapter_path,
        "total_cases": len(cases_to_eval),
        "statistics": stats,
        "cases": [
            {
                "id": case['id'],
                "category": case['category'],
                "difficulty": case['difficulty'],
                "result": results[idx].to_dict()
            }
            for idx, case in enumerate(cases_to_eval)
        ]
    }

    with open(results_file, 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    print(f"\n✅ Results saved: {results_file}")

    # Category breakdown
    print("\n📊 Performance by Category:")
    categories = {}
    for idx, case in enumerate(cases_to_eval):
        cat = case['category']
        if cat not in categories:
            categories[cat] = {"total": 0, "pass": 0}
        categories[cat]["total"] += 1
        if results[idx].level4_pass:
            categories[cat]["pass"] += 1

    for cat, counts in categories.items():
        rate = counts["pass"] / counts["total"] * 100 if counts["total"] > 0 else 0
        print(f"  {cat:<25} {counts['pass']}/{counts['total']} ({rate:.1f}%)")

    # Difficulty breakdown
    print("\n📊 Performance by Difficulty:")
    difficulties = {}
    for idx, case in enumerate(cases_to_eval):
        diff = case['difficulty']
        if diff not in difficulties:
            difficulties[diff] = {"total": 0, "pass": 0}
        difficulties[diff]["total"] += 1
        if results[idx].level4_pass:
            difficulties[diff]["pass"] += 1

    for diff in ["easy", "medium", "hard"]:
        if diff in difficulties:
            counts = difficulties[diff]
            rate = counts["pass"] / counts["total"] * 100 if counts["total"] > 0 else 0
            print(f"  {diff:<25} {counts['pass']}/{counts['total']} ({rate:.1f}%)")

# ==================== Batch Case Generation ====================

def generate_default_cases():
    """Generate a default set of 50 real-world inspired cases."""
    manager = RealCaseManager()

    print("\n" + "="*80)
    print("Generating Default Real-World Cases")
    print("="*80 + "\n")

    # Power Transmission (15 cases)
    power_transmission = [
        "Design a shaft-bearing assembly: 30mm shaft, 100mm length, bearings at 20mm and 80mm positions",
        "Create a gear reducer: input shaft with 20-tooth gear, output shaft with 60-tooth gear, 3:1 ratio",
        "Design a belt drive system: 100mm driver pulley, 200mm driven pulley, center distance 300mm",
        "Create a chain drive: 16-tooth sprocket driving 48-tooth sprocket, pitch 12.7mm",
        "Design a coupling: two shaft ends connected by flexible coupling, 40mm diameter shafts",
        "Create a worm gear assembly: worm on horizontal shaft, gear on vertical shaft, 20:1 ratio",
        "Design a planetary gear set: sun gear 20 teeth, 3 planet gears 15 teeth each, ring gear",
        "Create a friction clutch: driver disc 150mm diameter, driven disc, pressure plate assembly",
        "Design a universal joint: two yokes at 90 degrees, connecting two shafts",
        "Create a rack and pinion: 20-tooth pinion gear, 300mm long rack",
        "Design a bevel gear assembly: two perpendicular shafts, 2:1 speed reduction",
        "Create a harmonic drive: wave generator, flexspline, circular spline assembly",
        "Design a cam follower system: rotating cam, roller follower, return spring",
        "Create a belt tensioner: idler pulley on spring-loaded arm",
        "Design a flywheel assembly: 200mm diameter flywheel mounted on shaft with key",
    ]

    # Connections (10 cases)
    connections = [
        "Design a flanged joint: two 120mm flanges, 8 M12 bolts on 100mm PCD",
        "Create a bolted connection: two plates joined by 4 M10 bolts, washers and nuts",
        "Design a welded assembly: two perpendicular plates, fillet welds",
        "Create a pin joint: clevis and tang connected by removable pin",
        "Design a riveted connection: two overlapping plates, 6 rivets in two rows",
        "Create a quick-connect coupling: male and female halves with locking mechanism",
        "Design a threaded connection: male thread engaging female thread, 30mm diameter",
        "Create a snap-fit assembly: cantilever snap joining two plastic parts",
        "Design a dovetail joint: male dovetail sliding into female dovetail",
        "Create a press-fit assembly: shaft pressed into hub with 0.05mm interference",
    ]

    # Structural (10 cases)
    structural = [
        "Design an L-bracket: 100x80mm vertical plate, 80x60mm horizontal plate, ribbed",
        "Create a mounting plate: 200x150mm base with four corner mounting holes and center bore",
        "Design a box frame: rectangular frame 300x200mm with cross braces",
        "Create a cantilever beam: 400mm long beam fixed at one end, load point at free end",
        "Design a truss structure: 5 members forming triangulated structure",
        "Create a column base: circular column mounted on square base plate with anchor bolts",
        "Design a reinforced panel: flat panel with stiffening ribs on back",
        "Create a support bracket: angled support connecting vertical wall to horizontal surface",
        "Design a gusset plate: triangular plate reinforcing corner joint of two members",
        "Create a mounting boss: cylindrical boss protruding from flat surface for fastener",
    ]

    # Fluid Systems (8 cases)
    fluid = [
        "Design a gate valve: body with flow passage, sliding gate, actuator mount",
        "Create a check valve: body with flapper disc and hinge pin, flow direction indicated",
        "Design a pipe fitting: T-joint connecting three pipes at 90 degrees",
        "Create a manifold: single inlet distributing to 4 outlets",
        "Design a pump housing: inlet port, outlet port, impeller cavity",
        "Create a filter housing: cylindrical body with inlet/outlet ports and filter element mount",
        "Design a pressure vessel: cylindrical body with hemispherical ends, nozzle connections",
        "Create a flow restrictor: orifice plate in pipe section for flow control",
    ]

    # Mechanisms (7 cases)
    mechanisms = [
        "Design a slider-crank: rotating crank connected to sliding piston via connecting rod",
        "Create a four-bar linkage: ground link, crank, coupler, and rocker in series",
        "Design a scissor mechanism: two crossing bars with pivot at intersection",
        "Create a ratchet and pawl: toothed wheel with spring-loaded pawl allowing one-way rotation",
        "Design a Geneva drive: driver with pin, Geneva wheel with 6 slots for intermittent motion",
        "Create a toggle clamp: handle activating clamping arm through over-center linkage",
        "Design a differential: two side gears connected by spider gears for torque distribution",
    ]

    # Add all cases
    all_cases = [
        (power_transmission, "Power Transmission", "medium"),
        (connections, "Connections", "medium"),
        (structural, "Structural", "easy"),
        (fluid, "Fluid Systems", "hard"),
        (mechanisms, "Mechanisms", "hard"),
    ]

    count = 0
    for cases, category, difficulty in all_cases:
        for instruction in cases:
            manager.add_manual_case(
                instruction=instruction,
                category=category,
                difficulty=difficulty,
                source="default_generated"
            )
            count += 1

    print(f"✅ Generated {count} default cases")
    print(f"📁 Saved to: {manager.cases_file}")

    # Show summary
    print("\n📊 Summary by Category:")
    for _, category, _ in all_cases:
        cases = manager.get_cases_by_category(category)
        print(f"  {category:<25} {len(cases)} cases")

# ==================== Main Entry Point ====================

def main():
    """Main entry point for real case management."""
    import argparse

    parser = argparse.ArgumentParser(description="Real-world CAD case management")
    parser.add_argument('--generate-defaults', action='store_true',
                       help='Generate 50 default real-world cases')
    parser.add_argument('--interactive', action='store_true',
                       help='Start interactive case creator')
    parser.add_argument('--evaluate', action='store_true',
                       help='Evaluate model on real cases')
    parser.add_argument('--model-path', default=r"models\deepseek-coder-6.7b-instruct",
                       help='Base model path')
    parser.add_argument('--adapter-path', default=r"checkpoints\phase2\v3\final_adapter",
                       help='LoRA adapter path')
    parser.add_argument('--max-cases', type=int, default=50,
                       help='Maximum cases to evaluate')

    args = parser.parse_args()

    if args.generate_defaults:
        generate_default_cases()

    elif args.interactive:
        interactive_case_creation()

    elif args.evaluate:
        evaluate_on_real_cases(args.model_path, args.adapter_path, args.max_cases)

    else:
        print("Please specify --generate-defaults, --interactive, or --evaluate")
        parser.print_help()

if __name__ == "__main__":
    main()
