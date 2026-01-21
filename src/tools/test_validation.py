"""Quick test to debug validation issue"""
import json
from src.phase2.generate_assembly_data_v2 import generate_shaft_hub_sample, validate_sample
from src.phase2.assembly_solver_v2 import solve_assembly_from_json

# Generate a sample
print("Generating sample...")
sample = generate_shaft_hub_sample()

print("\nSample instruction:")
print(sample['instruction'])

print("\nValidating...")
is_valid, error_msg = validate_sample(sample, verbose=True)

print(f"\nValidation result: {is_valid}")
if not is_valid:
    print(f"Error: {error_msg}")

# Try to solve it manually
print("\n" + "="*60)
print("Manual assembly attempt:")
print("="*60)
assembly = solve_assembly_from_json(sample['output'], debug=True)

print(f"\nAssembly has {len(assembly.objects)} objects")
print(f"Assembly.objects type: {type(assembly.objects)}")
print(f"Assembly.objects: {assembly.objects}")
