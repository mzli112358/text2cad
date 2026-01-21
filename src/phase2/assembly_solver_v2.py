"""
Intelligent constraint solver for assembly generation (Phase 2).

This module solves assembly constraints symbolically by computing geometric
transformations from bounding box information, avoiding hardcoded positions.
"""

import json
import random
import os
from typing import Dict, Optional
import cadquery as cq
from .assembly_schema import AssemblyPlan, validate_assembly_json

# 建议将导出产物集中到 artifacts/，避免根目录堆积大量二进制文件
OUTPUT_DIR = os.environ.get("TTCQ_OUTPUT_DIR", "artifacts")


class Vector3:
    """Simple 3D vector class for geometric calculations."""

    def __init__(self, x=0.0, y=0.0, z=0.0):
        self.x = float(x)
        self.y = float(y)
        self.z = float(z)

    def __repr__(self):
        return f"Vector3({self.x:.2f}, {self.y:.2f}, {self.z:.2f})"

    def __add__(self, other):
        return Vector3(self.x + other.x, self.y + other.y, self.z + other.z)

    def __sub__(self, other):
        return Vector3(self.x - other.x, self.y - other.y, self.z - other.z)

    def tuple(self):
        return (self.x, self.y, self.z)


class BoundingBox:
    """Represents a 3D bounding box with min/max coordinates and derived properties."""

    def __init__(self, xmin, xmax, ymin, ymax, zmin, zmax):
        self.xmin = float(xmin)
        self.xmax = float(xmax)
        self.ymin = float(ymin)
        self.ymax = float(ymax)
        self.zmin = float(zmin)
        self.zmax = float(zmax)

    @property
    def center(self):
        return Vector3(
            (self.xmin + self.xmax) / 2,
            (self.ymin + self.ymax) / 2,
            (self.zmin + self.zmax) / 2
        )

    @property
    def min_point(self):
        return Vector3(self.xmin, self.ymin, self.zmin)

    @property
    def max_point(self):
        return Vector3(self.xmax, self.ymax, self.zmax)

    def __repr__(self):
        return f"BBox(x:[{self.xmin:.2f},{self.xmax:.2f}], y:[{self.ymin:.2f},{self.ymax:.2f}], z:[{self.zmin:.2f},{self.zmax:.2f}])"


class GeometryQuery:
    """Static methods for querying geometric properties of CadQuery objects."""

    @staticmethod
    def get_bounding_box(cq_obj) -> BoundingBox:
        """
        Extract bounding box from a CadQuery object.

        Args:
            cq_obj: CadQuery Workplane object

        Returns:
            BoundingBox object with min/max coordinates
        """
        try:
            bbox = cq_obj.val().BoundingBox()
            return BoundingBox(
                bbox.xmin, bbox.xmax,
                bbox.ymin, bbox.ymax,
                bbox.zmin, bbox.zmax
            )
        except Exception as e:
            raise ValueError(f"Failed to get bounding box: {e}")

    @staticmethod
    def apply_transform_to_bbox(bbox: BoundingBox, loc: cq.Location) -> BoundingBox:
        """
        Apply a transformation to a bounding box (approximation).

        Note: This is a simplified implementation that only handles translations.
        For production, would need to handle rotations and compute the actual
        transformed bounding box corners.

        Args:
            bbox: Original bounding box
            loc: CadQuery Location (transformation)

        Returns:
            Transformed bounding box
        """
        # Extract translation from location
        translation = loc.wrapped.Transformation().TranslationPart()
        dx, dy, dz = translation.X(), translation.Y(), translation.Z()

        return BoundingBox(
            bbox.xmin + dx, bbox.xmax + dx,
            bbox.ymin + dy, bbox.ymax + dy,
            bbox.zmin + dz, bbox.zmax + dz
        )


class ConstraintSolver:
    """Solves assembly constraints to compute part transformations."""

    @staticmethod
    def solve_align_center(target_bbox: BoundingBox, ref_bbox: BoundingBox, axis: str) -> Vector3:
        """
        Compute translation vector to center-align target with reference on specified axes.

        Args:
            target_bbox: Bounding box of the part to move
            ref_bbox: Bounding box of the reference part (stays fixed)
            axis: Axis specification ("X", "Y", "Z", "XY", "XZ", "YZ", "XYZ")

        Returns:
            Translation vector
        """
        move = Vector3(0, 0, 0)

        if 'X' in axis:
            move.x = ref_bbox.center.x - target_bbox.center.x
        if 'Y' in axis:
            move.y = ref_bbox.center.y - target_bbox.center.y
        if 'Z' in axis:
            move.z = ref_bbox.center.z - target_bbox.center.z

        return move

    @staticmethod
    def solve_align_min(target_bbox: BoundingBox, ref_bbox: BoundingBox, axis: str) -> Vector3:
        """
        Compute translation vector to min-face-align target with reference.

        Min alignment means:
        - X: align left faces (xmin)
        - Y: align front faces (ymin)
        - Z: align bottom faces (zmin)

        Args:
            target_bbox: Bounding box of the part to move
            ref_bbox: Bounding box of the reference part
            axis: Axis specification

        Returns:
            Translation vector
        """
        move = Vector3(0, 0, 0)

        if 'X' in axis:
            move.x = ref_bbox.xmin - target_bbox.xmin
        if 'Y' in axis:
            move.y = ref_bbox.ymin - target_bbox.ymin
        if 'Z' in axis:
            move.z = ref_bbox.zmin - target_bbox.zmin

        return move

    @staticmethod
    def solve_align_max(target_bbox: BoundingBox, ref_bbox: BoundingBox, axis: str) -> Vector3:
        """
        Compute translation vector to max-face-align target with reference.

        Max alignment means:
        - X: align right faces (xmax)
        - Y: align back faces (ymax)
        - Z: align top faces (zmax)

        Args:
            target_bbox: Bounding box of the part to move
            ref_bbox: Bounding box of the reference part
            axis: Axis specification

        Returns:
            Translation vector
        """
        move = Vector3(0, 0, 0)

        if 'X' in axis:
            move.x = ref_bbox.xmax - target_bbox.xmax
        if 'Y' in axis:
            move.y = ref_bbox.ymax - target_bbox.ymax
        if 'Z' in axis:
            move.z = ref_bbox.zmax - target_bbox.zmax

        return move

    @staticmethod
    def solve_coaxial(target_bbox: BoundingBox, ref_bbox: BoundingBox, offset: float = 0.0) -> Vector3:
        """
        Compute translation for coaxial alignment (two cylinders share same rotation axis).

        Coaxial alignment: XY center alignment + optional Z offset.

        Args:
            target_bbox: Bounding box of the target part
            ref_bbox: Bounding box of the reference part
            offset: Axial offset (along Z direction)

        Returns:
            Translation vector
        """
        move = Vector3(0, 0, 0)
        move.x = ref_bbox.center.x - target_bbox.center.x
        move.y = ref_bbox.center.y - target_bbox.center.y
        move.z = offset  # Optional offset along the axis
        return move

    @staticmethod
    def solve_distance(target_bbox: BoundingBox, ref_bbox: BoundingBox,
                      direction: str, distance: float) -> Vector3:
        """
        Compute translation to maintain fixed distance between parts.

        The target part is placed at reference's max face + distance in specified direction.

        Args:
            target_bbox: Bounding box of the target part
            ref_bbox: Bounding box of the reference part
            direction: Direction axis ("X", "Y", or "Z")
            distance: Distance value in mm

        Returns:
            Translation vector
        """
        move = Vector3(0, 0, 0)

        if direction == "X":
            # Target's xmin aligns to reference's xmax + distance
            move.x = (ref_bbox.xmax + distance) - target_bbox.xmin
        elif direction == "Y":
            move.y = (ref_bbox.ymax + distance) - target_bbox.ymin
        elif direction == "Z":
            move.z = (ref_bbox.zmax + distance) - target_bbox.zmin
        else:
            raise ValueError(f"Invalid direction for distance constraint: {direction}")

        return move

    @staticmethod
    def solve_equal(bboxes: list, axis: str, coordinate: str) -> list:
        """
        Compute translations for multiple parts to have equal coordinates on specified axis.

        The first part in bboxes list stays fixed as reference, others are moved to match.

        Args:
            bboxes: List of BoundingBox objects
            axis: Axis to equalize ("X", "Y", or "Z")
            coordinate: Coordinate type ("min", "max", or "center")

        Returns:
            List of translation vectors (first one is always zero vector)
        """
        if len(bboxes) < 2:
            raise ValueError("equal constraint requires at least 2 parts")

        # Use first bbox as reference
        ref_bbox = bboxes[0]

        if coordinate == "center":
            ref_coord = getattr(ref_bbox.center, axis.lower())
        elif coordinate == "min":
            ref_coord = getattr(ref_bbox, f"{axis.lower()}min")
        else:  # max
            ref_coord = getattr(ref_bbox, f"{axis.lower()}max")

        # Compute move vector for each target bbox
        moves = [Vector3(0, 0, 0)]  # First part doesn't move

        for bbox in bboxes[1:]:
            move = Vector3(0, 0, 0)

            if coordinate == "center":
                current = getattr(bbox.center, axis.lower())
            elif coordinate == "min":
                current = getattr(bbox, f"{axis.lower()}min")
            else:
                current = getattr(bbox, f"{axis.lower()}max")

            delta = ref_coord - current
            setattr(move, axis.lower(), delta)
            moves.append(move)

        return moves

    @staticmethod
    def solve_mate(target_bbox: BoundingBox, ref_bbox: BoundingBox,
                  target_face: str, ref_face: str, offset: float = 0.0) -> Vector3:
        """
        Compute translation for face-to-face mating constraint.

        Face mapping:
        - top: Z max face
        - bottom: Z min face
        - left: X min face
        - right: X max face
        - front: Y min face
        - back: Y max face

        Args:
            target_bbox: Bounding box of the target part
            ref_bbox: Bounding box of the reference part
            target_face: Target face name
            ref_face: Reference face name
            offset: Gap/interference (positive=gap, negative=interference)

        Returns:
            Translation vector
        """
        # Face name to (axis, bound_type) mapping
        face_map = {
            "top": ("z", "max"),
            "bottom": ("z", "min"),
            "left": ("x", "min"),
            "right": ("x", "max"),
            "front": ("y", "min"),
            "back": ("y", "max")
        }

        if target_face not in face_map:
            raise ValueError(f"Invalid target_face: {target_face}")
        if ref_face not in face_map:
            raise ValueError(f"Invalid ref_face: {ref_face}")

        target_axis, target_bound = face_map[target_face]
        ref_axis, ref_bound = face_map[ref_face]

        # Check that both faces are on the same axis
        if target_axis != ref_axis:
            raise ValueError(f"Cannot mate {target_face} to {ref_face}: different axes ({target_axis} vs {ref_axis})")

        # Get reference face coordinate
        ref_coord = getattr(ref_bbox, f"{ref_axis}{ref_bound}")

        # Get target face coordinate (opposite bound for contact)
        # Example: target's bottom mates to reference's top
        if target_bound == "min":
            target_coord = getattr(target_bbox, f"{target_axis}min")
            delta = ref_coord - target_coord + offset
        else:  # max
            target_coord = getattr(target_bbox, f"{target_axis}max")
            delta = ref_coord - target_coord + offset

        move = Vector3(0, 0, 0)
        setattr(move, target_axis, delta)
        return move

    @staticmethod
    def solve_tangent(target_bbox: BoundingBox, ref_bbox: BoundingBox, axis: str) -> Vector3:
        """
        Compute translation for tangent constraint (two cylinders touching externally).

        This assumes both parts are cylinders with their axes along the specified direction.
        The radius is estimated from the bounding box.

        Args:
            target_bbox: Bounding box of the target cylinder
            ref_bbox: Bounding box of the reference cylinder
            axis: Cylinder axis direction ("X", "Y", or "Z")

        Returns:
            Translation vector
        """
        if axis == "Z":
            # Cylinders with Z-axis: radii estimated from XY dimensions
            target_radius = (target_bbox.xmax - target_bbox.xmin) / 2
            ref_radius = (ref_bbox.xmax - ref_bbox.xmin) / 2

            # Center distance for external tangency
            distance = target_radius + ref_radius

            # Move target so its center is at distance from reference center
            # Simplified: place along X direction
            move = Vector3(0, 0, 0)
            move.x = ref_bbox.center.x + distance - target_bbox.center.x
            move.y = ref_bbox.center.y - target_bbox.center.y  # Y aligned

            return move

        elif axis == "X":
            # Cylinders with X-axis: radii from YZ dimensions
            target_radius = (target_bbox.ymax - target_bbox.ymin) / 2
            ref_radius = (ref_bbox.ymax - ref_bbox.ymin) / 2

            distance = target_radius + ref_radius

            move = Vector3(0, 0, 0)
            move.y = ref_bbox.center.y + distance - target_bbox.center.y
            move.z = ref_bbox.center.z - target_bbox.center.z

            return move

        elif axis == "Y":
            # Cylinders with Y-axis: radii from XZ dimensions
            target_radius = (target_bbox.xmax - target_bbox.xmin) / 2
            ref_radius = (ref_bbox.xmax - ref_bbox.xmin) / 2

            distance = target_radius + ref_radius

            move = Vector3(0, 0, 0)
            move.x = ref_bbox.center.x + distance - target_bbox.center.x
            move.z = ref_bbox.center.z - target_bbox.center.z

            return move

        else:
            raise ValueError(f"Invalid axis for tangent constraint: {axis}")

    def solve_constraint(self, constraint, target_bbox: BoundingBox, ref_bbox: BoundingBox = None) -> Vector3:
        """
        Main constraint solving dispatch method.

        Args:
            constraint: Constraint object from AssemblyPlan
            target_bbox: Bounding box of target part
            ref_bbox: Bounding box of reference part (optional for some constraints)

        Returns:
            Translation vector to satisfy the constraint
        """
        if constraint.type == "align":
            if constraint.method == "center":
                return self.solve_align_center(target_bbox, ref_bbox, constraint.axis)
            elif constraint.method == "min":
                return self.solve_align_min(target_bbox, ref_bbox, constraint.axis)
            elif constraint.method == "max":
                return self.solve_align_max(target_bbox, ref_bbox, constraint.axis)
            else:
                raise ValueError(f"Unknown alignment method: {constraint.method}")

        elif constraint.type == "coaxial":
            return self.solve_coaxial(target_bbox, ref_bbox, constraint.offset)

        elif constraint.type == "distance":
            return self.solve_distance(target_bbox, ref_bbox,
                                      constraint.direction, constraint.distance_value)

        elif constraint.type == "mate":
            return self.solve_mate(target_bbox, ref_bbox,
                                  constraint.target_face, constraint.reference_face, constraint.offset)

        elif constraint.type == "tangent":
            return self.solve_tangent(target_bbox, ref_bbox, constraint.axis)

        elif constraint.type == "equal":
            # equal constraint is handled separately in build_assembly (multi-target)
            raise ValueError("equal constraint should be handled at assembly level, not per-constraint")

        elif constraint.type == "translate":
            # Reserved for Phase 3
            raise NotImplementedError("Translate constraints not yet implemented")

        else:
            raise ValueError(f"Unknown constraint type: {constraint.type}")


def execute_part_code(part_code: str) -> cq.Workplane:
    """
    Execute CadQuery Python code and return the result object.

    Args:
        part_code: Python code string that creates a CadQuery object

    Returns:
        CadQuery Workplane object

    Raises:
        ValueError: If code execution fails or 'result' variable not found
    """
    local_env = {"cq": cq}

    try:
        exec(part_code, local_env, local_env)
    except Exception as e:
        raise ValueError(f"Failed to execute part code: {e}")

    if "result" not in local_env:
        raise ValueError("Part code must assign the final object to 'result' variable")

    return local_env['result']


def solve_assembly_from_json(json_str: str, debug: bool = False) -> cq.Assembly:
    """
    Main function to solve an assembly from JSON specification.

    This is the core neuro-symbolic interface:
    - Input: JSON with semantic constraints (from LLM)
    - Output: CadQuery Assembly with computed transformations

    Args:
        json_str: JSON string containing AssemblyPlan
        debug: If True, print debug information

    Returns:
        CadQuery Assembly object

    Raises:
        ValueError: If JSON is invalid or constraint solving fails
    """
    # Step 1: Validate and parse JSON
    if debug:
        print("Step 1: Validating JSON schema...")

    plan = validate_assembly_json(json_str)

    if debug:
        print(f"  [OK] Parsed {len(plan.parts)} parts and {len(plan.constraints)} constraints")

    # Step 2: Execute part code to generate CadQuery objects
    if debug:
        print("\nStep 2: Executing part code...")

    part_objects = {}
    for part in plan.parts:
        if debug:
            print(f"  Executing {part.id}...")

        part_objects[part.id] = execute_part_code(part.code)

        if debug:
            print(f"    [OK] Generated geometry")

    # Step 3: Query initial bounding boxes (all at origin)
    if debug:
        print("\nStep 3: Computing initial bounding boxes...")

    geo_query = GeometryQuery()
    original_bboxes = {}

    for pid, obj in part_objects.items():
        bbox = geo_query.get_bounding_box(obj)
        original_bboxes[pid] = bbox

        if debug:
            print(f"  {pid}: {bbox}")

    # Step 4: Initialize transforms (all parts start at origin)
    transforms = {pid: cq.Location(cq.Vector(0, 0, 0)) for pid in part_objects}
    current_bboxes = original_bboxes.copy()

    # Step 5: Solve constraints iteratively
    if debug:
        print("\nStep 4: Solving constraints...")

    solver = ConstraintSolver()

    for i, constraint in enumerate(plan.constraints):
        if debug:
            print(f"\n  Constraint {i+1}: {constraint.type} {constraint.target} -> {constraint.reference}")
            print(f"    Axis: {constraint.axis}, Method: {constraint.method}")

        # Get current bounding boxes (considering accumulated transforms)
        target_bbox = current_bboxes[constraint.target]
        ref_bbox = current_bboxes[constraint.reference]

        # Compute translation vector
        translation = solver.solve_constraint(constraint, target_bbox, ref_bbox)

        if debug:
            print(f"    Translation: {translation}")

        # Create location and accumulate transformation
        delta_loc = cq.Location(cq.Vector(translation.x, translation.y, translation.z))
        transforms[constraint.target] = transforms[constraint.target] * delta_loc

        # Update the current bounding box for the moved part
        current_bboxes[constraint.target] = geo_query.apply_transform_to_bbox(
            current_bboxes[constraint.target],
            delta_loc
        )

        if debug:
            print(f"    New bbox: {current_bboxes[constraint.target]}")

    # Step 6: Build final assembly
    if debug:
        print("\nStep 5: Building assembly...")

    assembly = cq.Assembly()

    for pid, obj in part_objects.items():
        # Generate random color for each part
        color = cq.Color(random.random(), random.random(), random.random(), 0.8)

        assembly.add(obj, name=pid, loc=transforms[pid], color=color)

        if debug:
            print(f"  Added {pid} at {transforms[pid]}")

    if debug:
        print("\n[OK] Assembly complete!")

    return assembly


def solve_assembly_from_file(json_path: str, output_step: str = None, output_gltf: str = None, debug: bool = False) -> cq.Assembly:
    """
    Load JSON from file and solve assembly.

    Args:
        json_path: Path to JSON file
        output_step: Optional path to save STEP file
        output_gltf: Optional path to save glTF file
        debug: Print debug information

    Returns:
        CadQuery Assembly object
    """
    with open(json_path, 'r', encoding='utf-8') as f:
        json_str = f.read()

    assembly = solve_assembly_from_json(json_str, debug=debug)

    if output_step:
        print(f"Saving STEP to {output_step}...")
        assembly.save(output_step)

    if output_gltf:
        print(f"Saving glTF to {output_gltf}...")
        assembly.save(output_gltf)

    return assembly


if __name__ == "__main__":
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    # Test the constraint solver with a simple shaft-hub example
    print("="*60)
    print("Testing Assembly Solver v2")
    print("="*60)

    test_json = {
        "parts": [
            {
                "id": "shaft_1",
                "type": "generated",
                "instruction": "Create a drive shaft with diameter 20mm and length 100mm",
                "code": """import cadquery as cq
result = (
    cq.Workplane("XY")
    .circle(10)
    .extrude(100)
    .faces(">Z")
    .chamfer(1.0)
)"""
            },
            {
                "id": "hub_1",
                "type": "generated",
                "instruction": "Create a hub to fit a 20mm shaft with 0.2mm clearance, thickness 30mm",
                "code": """import cadquery as cq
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

    json_str = json.dumps(test_json, indent=2)

    try:
        assembly = solve_assembly_from_json(json_str, debug=True)

        print("\n" + "="*60)
        print("Exporting results...")
        print("="*60)

        out_step = os.path.join(OUTPUT_DIR, "test_assembly_v2.step")
        assembly.save(out_step)
        print(f"[OK] Saved to {out_step}")

        try:
            out_gltf = os.path.join(OUTPUT_DIR, "test_assembly_v2.gltf")
            assembly.save(out_gltf)
            print(f"[OK] Saved to {out_gltf}")
        except Exception as e:
            print(f"[WARN] Could not save glTF: {e}")

        print("\n[OK] All tests passed!")

    except Exception as e:
        print(f"\n[FAIL] Test failed: {e}")
        import traceback
        traceback.print_exc()
