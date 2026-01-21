"""Unit tests for assembly schema validation (assembly_schema.py)"""

import pytest
import json
from src.phase2.assembly_schema import (
    Part, Constraint, AssemblyPlan,
    validate_assembly_json, create_example_assembly
)
from pydantic import ValidationError


class TestPart:
    """Test Part model validation"""

    def test_valid_part(self):
        """Test creating a valid part"""
        part = Part(
            id="test_part",
            type="generated",
            instruction="Create a test part",
            code="import cadquery as cq\nresult = cq.Workplane('XY').box(10,10,10)"
        )
        assert part.id == "test_part"
        assert part.type == "generated"

    def test_part_default_type(self):
        """Test part type defaults to 'generated'"""
        part = Part(
            id="test",
            instruction="Test",
            code="test"
        )
        assert part.type == "generated"

    def test_part_missing_required_field(self):
        """Test part creation fails without required fields"""
        with pytest.raises(ValidationError):
            Part(id="test", instruction="Test")  # Missing code


class TestConstraint:
    """Test Constraint model validation"""

    def test_valid_constraint(self):
        """Test creating a valid constraint"""
        constraint = Constraint(
            type="align",
            target="part1",
            reference="part2",
            axis="XY",
            method="center"
        )
        assert constraint.type == "align"
        assert constraint.axis == "XY"
        assert constraint.method == "center"
        assert constraint.offset == 0.0  # Default value

    def test_constraint_with_offset(self):
        """Test constraint with custom offset"""
        constraint = Constraint(
            type="align",
            target="part1",
            reference="part2",
            axis="Z",
            method="min",
            offset=5.0
        )
        assert constraint.offset == 5.0

    def test_invalid_constraint_type(self):
        """Test constraint with invalid type"""
        with pytest.raises(ValidationError):
            Constraint(
                type="invalid",
                target="part1",
                reference="part2",
                axis="X",
                method="center"
            )

    def test_invalid_axis(self):
        """Test constraint with invalid axis"""
        with pytest.raises(ValidationError):
            Constraint(
                type="align",
                target="part1",
                reference="part2",
                axis="ABC",  # Invalid
                method="center"
            )

    def test_invalid_method(self):
        """Test constraint with invalid method"""
        with pytest.raises(ValidationError):
            Constraint(
                type="align",
                target="part1",
                reference="part2",
                axis="X",
                method="invalid"  # Invalid
            )


class TestAssemblyPlan:
    """Test AssemblyPlan model validation"""

    def test_valid_assembly_plan(self):
        """Test creating a valid assembly plan"""
        plan = AssemblyPlan(
            parts=[
                Part(id="part1", instruction="Test 1", code="code1"),
                Part(id="part2", instruction="Test 2", code="code2")
            ],
            constraints=[
                Constraint(
                    type="align",
                    target="part2",
                    reference="part1",
                    axis="X",
                    method="center"
                )
            ]
        )
        assert len(plan.parts) == 2
        assert len(plan.constraints) == 1

    def test_assembly_plan_no_constraints(self):
        """Test assembly plan without constraints is valid"""
        plan = AssemblyPlan(
            parts=[
                Part(id="part1", instruction="Test", code="code")
            ]
        )
        assert len(plan.parts) == 1
        assert len(plan.constraints) == 0

    def test_duplicate_part_ids(self):
        """Test assembly plan rejects duplicate part IDs"""
        with pytest.raises(ValidationError, match="Part IDs must be unique"):
            AssemblyPlan(
                parts=[
                    Part(id="part1", instruction="Test 1", code="code1"),
                    Part(id="part1", instruction="Test 2", code="code2")  # Duplicate ID
                ]
            )

    def test_constraint_references_nonexistent_target(self):
        """Test constraint referencing non-existent target part"""
        with pytest.raises(ValidationError, match="non-existent target part"):
            AssemblyPlan(
                parts=[
                    Part(id="part1", instruction="Test", code="code")
                ],
                constraints=[
                    Constraint(
                        type="align",
                        target="part2",  # Doesn't exist
                        reference="part1",
                        axis="X",
                        method="center"
                    )
                ]
            )

    def test_constraint_references_nonexistent_reference(self):
        """Test constraint referencing non-existent reference part"""
        with pytest.raises(ValidationError, match="non-existent reference part"):
            AssemblyPlan(
                parts=[
                    Part(id="part1", instruction="Test", code="code")
                ],
                constraints=[
                    Constraint(
                        type="align",
                        target="part1",
                        reference="part2",  # Doesn't exist
                        axis="X",
                        method="center"
                    )
                ]
            )

    def test_constraint_self_reference(self):
        """Test constraint cannot reference same part as target and reference"""
        with pytest.raises(ValidationError, match="cannot reference the same part"):
            AssemblyPlan(
                parts=[
                    Part(id="part1", instruction="Test", code="code")
                ],
                constraints=[
                    Constraint(
                        type="align",
                        target="part1",
                        reference="part1",  # Same as target
                        axis="X",
                        method="center"
                    )
                ]
            )

    def test_circular_dependency(self):
        """Test assembly plan detects circular constraint dependencies"""
        with pytest.raises(ValidationError, match="Circular dependency"):
            AssemblyPlan(
                parts=[
                    Part(id="part1", instruction="Test 1", code="code1"),
                    Part(id="part2", instruction="Test 2", code="code2")
                ],
                constraints=[
                    Constraint(type="align", target="part1", reference="part2", axis="X", method="center"),
                    Constraint(type="align", target="part2", reference="part1", axis="Y", method="center")
                ]
            )

    def test_empty_parts_list(self):
        """Test assembly plan requires at least one part"""
        with pytest.raises(ValidationError):
            AssemblyPlan(parts=[])


class TestJSONSerialization:
    """Test JSON serialization and validation"""

    def test_validate_assembly_json_valid(self):
        """Test validating valid assembly JSON"""
        json_str = """
        {
            "parts": [
                {
                    "id": "part1",
                    "type": "generated",
                    "instruction": "Create part 1",
                    "code": "import cadquery as cq\\nresult = cq.Workplane('XY').box(10,10,10)"
                }
            ],
            "constraints": []
        }
        """
        plan = validate_assembly_json(json_str)
        assert len(plan.parts) == 1
        assert plan.parts[0].id == "part1"

    def test_validate_assembly_json_invalid_json(self):
        """Test invalid JSON string is rejected"""
        with pytest.raises(ValueError, match="Invalid JSON"):
            validate_assembly_json("{invalid json")

    def test_validate_assembly_json_schema_error(self):
        """Test JSON that doesn't match schema is rejected"""
        json_str = """
        {
            "parts": [
                {
                    "id": "part1",
                    "instruction": "Test"
                }
            ]
        }
        """
        with pytest.raises(ValidationError):
            validate_assembly_json(json_str)

    def test_create_example_assembly(self):
        """Test creating example assembly"""
        example = create_example_assembly()
        assert len(example.parts) == 2
        assert len(example.constraints) == 2
        assert example.parts[0].id == "shaft_1"
        assert example.parts[1].id == "hub_1"

    def test_json_roundtrip(self):
        """Test JSON serialization and deserialization"""
        original = create_example_assembly()
        json_str = original.model_dump_json(indent=2)
        reconstructed = validate_assembly_json(json_str)

        assert len(reconstructed.parts) == len(original.parts)
        assert len(reconstructed.constraints) == len(original.constraints)
        assert reconstructed.parts[0].id == original.parts[0].id


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
