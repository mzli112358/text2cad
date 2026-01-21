"""
JSON Schema definition for assembly generation using Pydantic.

This module defines the data structures for assembly plans, including parts and constraints.
It provides validation to ensure generated JSON is well-formed and consistent.

Version: 3.0 (Extended constraint types)
"""

from typing import List, Literal, Optional
from pydantic import BaseModel, Field, field_validator, model_validator
from pydantic_core import ValidationError


class Part(BaseModel):
    """Represents a single part in the assembly."""

    id: str = Field(..., description="Unique identifier for the part")
    type: Literal["generated"] = Field(
        default="generated",
        description="Part type (currently only 'generated', 'imported' reserved for Phase 3)"
    )
    instruction: str = Field(..., description="Natural language description of the part")
    code: str = Field(..., description="CadQuery Python code that generates the part")

    model_config = {
        "json_schema_extra": {
            "example": {
                "id": "shaft_1",
                "type": "generated",
                "instruction": "Create a shaft with diameter 20mm and length 100mm",
                "code": "import cadquery as cq\nresult = cq.Workplane('XY').circle(10).extrude(100)"
            }
        }
    }


class Constraint(BaseModel):
    """
    Represents an assembly constraint between parts.

    Supported constraint types:
    - align: Align parts on specified axes (center/min/max)
    - coaxial: Coaxial alignment (two cylinders share same rotation axis)
    - distance: Maintain fixed distance between parts
    - equal: Make multiple parts equal on a coordinate
    - mate: Face-to-face contact constraint
    - tangent: Tangent constraint for cylindrical surfaces
    - translate: Direct translation (reserved for Phase 3)
    """

    type: Literal["align", "translate", "coaxial", "distance", "equal", "mate", "tangent"] = Field(
        ...,
        description="Constraint type"
    )

    # Basic fields (used by most constraint types)
    target: Optional[str] = Field(None, description="ID of the target part")
    reference: Optional[str] = Field(None, description="ID of the reference part")

    # align/coaxial/equal fields
    axis: Optional[Literal["X", "Y", "Z", "XY", "XZ", "YZ", "XYZ"]] = Field(
        None,
        description="Axis or axes to apply the constraint"
    )
    method: Optional[Literal["center", "min", "max"]] = Field(
        None,
        description="Alignment method for 'align' constraint"
    )

    # distance fields
    direction: Optional[Literal["X", "Y", "Z"]] = Field(
        None,
        description="Direction for distance constraint"
    )
    distance_value: Optional[float] = Field(
        None,
        description="Distance value in mm for 'distance' constraint"
    )

    # equal fields (multi-target support)
    targets: Optional[List[str]] = Field(
        None,
        description="Multiple targets for 'equal' constraint"
    )
    coordinate: Optional[Literal["min", "max", "center"]] = Field(
        None,
        description="Coordinate type for 'equal' constraint"
    )

    # mate fields (face contact)
    target_face: Optional[Literal["top", "bottom", "left", "right", "front", "back"]] = Field(
        None,
        description="Target face for 'mate' constraint"
    )
    reference_face: Optional[Literal["top", "bottom", "left", "right", "front", "back"]] = Field(
        None,
        description="Reference face for 'mate' constraint"
    )

    # Common field
    offset: float = Field(
        default=0.0,
        description="Offset distance in mm (usage varies by constraint type)"
    )

    @model_validator(mode='after')
    def validate_constraint_fields(self) -> 'Constraint':
        """Validate that required fields are present for each constraint type."""
        if self.type == "align":
            if not self.target or not self.reference or not self.axis or not self.method:
                raise ValueError("align constraint requires: target, reference, axis, method")

        elif self.type == "coaxial":
            if not self.target or not self.reference:
                raise ValueError("coaxial constraint requires: target, reference")

        elif self.type == "distance":
            if not self.target or not self.reference or not self.direction or self.distance_value is None:
                raise ValueError("distance constraint requires: target, reference, direction, distance_value")

        elif self.type == "equal":
            if not self.targets or len(self.targets) < 2 or not self.axis or not self.coordinate:
                raise ValueError("equal constraint requires: targets (>=2), axis, coordinate")

        elif self.type == "mate":
            if not self.target or not self.reference or not self.target_face or not self.reference_face:
                raise ValueError("mate constraint requires: target, reference, target_face, reference_face")

        elif self.type == "tangent":
            if not self.target or not self.reference or not self.axis:
                raise ValueError("tangent constraint requires: target, reference, axis")

        elif self.type == "translate":
            raise NotImplementedError("translate constraint is reserved for Phase 3")

        return self

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "type": "align",
                    "target": "hub_1",
                    "reference": "shaft_1",
                    "axis": "XY",
                    "method": "center",
                    "offset": 0.0
                },
                {
                    "type": "coaxial",
                    "target": "gear_1",
                    "reference": "shaft_1",
                    "offset": 10.0
                },
                {
                    "type": "distance",
                    "target": "bearing_1",
                    "reference": "shaft_1",
                    "direction": "Z",
                    "distance_value": 5.0
                },
                {
                    "type": "equal",
                    "targets": ["part_1", "part_2", "part_3"],
                    "axis": "Z",
                    "coordinate": "min"
                },
                {
                    "type": "mate",
                    "target": "flange_1",
                    "reference": "base_1",
                    "target_face": "bottom",
                    "reference_face": "top",
                    "offset": 0.0
                },
                {
                    "type": "tangent",
                    "target": "gear_1",
                    "reference": "gear_2",
                    "axis": "Z"
                }
            ]
        }
    }


class AssemblyPlan(BaseModel):
    """Complete assembly plan with parts and constraints."""

    parts: List[Part] = Field(..., min_length=1, description="List of parts in the assembly")
    constraints: List[Constraint] = Field(
        default_factory=list,
        description="List of assembly constraints"
    )

    @field_validator('parts')
    @classmethod
    def validate_unique_part_ids(cls, v):
        """Ensure all part IDs are unique."""
        ids = [part.id for part in v]
        if len(ids) != len(set(ids)):
            raise ValueError("Part IDs must be unique")
        return v

    @model_validator(mode='after')
    def validate_constraints(self):
        """Validate constraints reference valid parts and have no circular dependencies."""
        part_ids = {part.id for part in self.parts}

        # Check constraint references
        for constraint in self.constraints:
            # For 'equal' constraint, validate targets list
            if constraint.type == "equal":
                if not constraint.targets:
                    raise ValueError("equal constraint requires 'targets' field")
                for target_id in constraint.targets:
                    if target_id not in part_ids:
                        raise ValueError(f"equal constraint references non-existent part: {target_id}")
                continue

            # For other constraints, validate target and reference
            if constraint.target:
                if constraint.target not in part_ids:
                    raise ValueError(f"Constraint references non-existent target part: {constraint.target}")

            if constraint.reference:
                if constraint.reference not in part_ids:
                    raise ValueError(f"Constraint references non-existent reference part: {constraint.reference}")

            # Check target != reference (except for equal which doesn't use this pattern)
            if constraint.target and constraint.reference:
                if constraint.target == constraint.reference:
                    raise ValueError(f"Constraint cannot reference the same part as both target and reference: {constraint.target}")

        # Check for circular dependencies (only for constraints with target/reference pattern)
        if len(self.constraints) > 1:
            dependencies = {}
            for constraint in self.constraints:
                if constraint.type != "equal" and constraint.target and constraint.reference:
                    if constraint.target not in dependencies:
                        dependencies[constraint.target] = set()
                    dependencies[constraint.target].add(constraint.reference)

            # Check for direct circular dependencies (A depends on B, B depends on A)
            for target, refs in dependencies.items():
                for ref in refs:
                    if ref in dependencies and target in dependencies[ref]:
                        raise ValueError(f"Circular dependency detected between {target} and {ref}")

        return self

    model_config = {
        "json_schema_extra": {
            "example": {
                "parts": [
                    {
                        "id": "shaft_1",
                        "type": "generated",
                        "instruction": "Create a shaft with diameter 20mm and length 100mm",
                        "code": "import cadquery as cq\nresult = cq.Workplane('XY').circle(10).extrude(100)"
                    },
                    {
                        "id": "hub_1",
                        "type": "generated",
                        "instruction": "Create a hub for a 20mm shaft",
                        "code": "import cadquery as cq\nresult = cq.Workplane('XY').circle(20).extrude(30).faces('>Z').workplane().hole(20.2)"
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
            }
        }
    }


def validate_assembly_json(json_str: str) -> AssemblyPlan:
    """
    Validate a JSON string against the assembly schema.

    Args:
        json_str: JSON string containing the assembly plan

    Returns:
        AssemblyPlan object if validation succeeds

    Raises:
        ValueError: If JSON is invalid
        pydantic.ValidationError: If schema validation fails
    """
    import json

    try:
        data = json.loads(json_str)
    except json.JSONDecodeError as e:
        raise ValueError(f"Invalid JSON: {e}")

    return AssemblyPlan(**data)


def create_example_assembly() -> AssemblyPlan:
    """Create an example assembly plan for testing."""
    return AssemblyPlan(
        parts=[
            Part(
                id="shaft_1",
                type="generated",
                instruction="Create a drive shaft with diameter 20mm and length 100mm",
                code="""import cadquery as cq
result = (
    cq.Workplane("XY")
    .circle(10)
    .extrude(100)
    .faces(">Z")
    .chamfer(1.0)
)"""
            ),
            Part(
                id="hub_1",
                type="generated",
                instruction="Create a hub to fit a 20mm shaft with 0.2mm clearance, thickness 30mm",
                code="""import cadquery as cq
d_hole = 20.2
d_outer = 50
result = (
    cq.Workplane("XY")
    .circle(d_outer/2)
    .extrude(30)
    .faces(">Z")
    .workplane()
    .hole(d_hole)
)"""
            )
        ],
        constraints=[
            Constraint(
                type="align",
                target="hub_1",
                reference="shaft_1",
                axis="XY",
                method="center"
            ),
            Constraint(
                type="align",
                target="hub_1",
                reference="shaft_1",
                axis="Z",
                method="center"
            )
        ]
    )


if __name__ == "__main__":
    # Test the schema with valid data
    print("Testing assembly schema...")

    # Test 1: Valid assembly
    try:
        example = create_example_assembly()
        print("[OK] Valid assembly plan created successfully")
        print(f"  Parts: {len(example.parts)}")
        print(f"  Constraints: {len(example.constraints)}")
    except Exception as e:
        print(f"[FAIL] Failed to create valid assembly: {e}")

    # Test 2: Invalid - duplicate part IDs
    try:
        invalid = AssemblyPlan(
            parts=[
                Part(id="part_1", instruction="Test", code="test"),
                Part(id="part_1", instruction="Test", code="test")
            ]
        )
        print("[FAIL] Should have rejected duplicate part IDs")
    except ValueError as e:
        print(f"[OK] Correctly rejected duplicate part IDs: {e}")

    # Test 3: Invalid - constraint references non-existent part
    try:
        invalid = AssemblyPlan(
            parts=[
                Part(id="part_1", instruction="Test", code="test")
            ],
            constraints=[
                Constraint(type="align", target="part_2", reference="part_1", axis="X", method="center")
            ]
        )
        print("[FAIL] Should have rejected invalid part reference")
    except ValueError as e:
        print(f"[OK] Correctly rejected invalid part reference: {e}")

    # Test 4: Invalid - circular dependency
    try:
        invalid = AssemblyPlan(
            parts=[
                Part(id="part_1", instruction="Test", code="test"),
                Part(id="part_2", instruction="Test", code="test")
            ],
            constraints=[
                Constraint(type="align", target="part_1", reference="part_2", axis="X", method="center"),
                Constraint(type="align", target="part_2", reference="part_1", axis="Y", method="center")
            ]
        )
        print("[FAIL] Should have rejected circular dependency")
    except ValueError as e:
        print(f"[OK] Correctly rejected circular dependency: {e}")

    # Test 5: JSON validation
    try:
        json_str = example.model_dump_json(indent=2)
        validated = validate_assembly_json(json_str)
        print("[OK] JSON serialization and validation successful")
    except Exception as e:
        print(f"[FAIL] JSON validation failed: {e}")

    print("\nAll schema tests completed!")
