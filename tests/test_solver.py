"""Unit tests for assembly constraint solver (assembly_solver_v2.py)"""

import pytest
import json
import cadquery as cq
from src.phase2.assembly_solver_v2 import (
    Vector3, BoundingBox, GeometryQuery, ConstraintSolver,
    execute_part_code, solve_assembly_from_json
)


class TestVector3:
    """Test Vector3 utility class"""

    def test_vector_creation(self):
        """Test creating a vector"""
        v = Vector3(1, 2, 3)
        assert v.x == 1.0
        assert v.y == 2.0
        assert v.z == 3.0

    def test_vector_default_values(self):
        """Test vector defaults to origin"""
        v = Vector3()
        assert v.x == 0.0
        assert v.y == 0.0
        assert v.z == 0.0

    def test_vector_addition(self):
        """Test vector addition"""
        v1 = Vector3(1, 2, 3)
        v2 = Vector3(4, 5, 6)
        v3 = v1 + v2
        assert v3.x == 5.0
        assert v3.y == 7.0
        assert v3.z == 9.0

    def test_vector_subtraction(self):
        """Test vector subtraction"""
        v1 = Vector3(10, 20, 30)
        v2 = Vector3(1, 2, 3)
        v3 = v1 - v2
        assert v3.x == 9.0
        assert v3.y == 18.0
        assert v3.z == 27.0

    def test_vector_tuple(self):
        """Test converting vector to tuple"""
        v = Vector3(1, 2, 3)
        assert v.tuple() == (1.0, 2.0, 3.0)


class TestBoundingBox:
    """Test BoundingBox utility class"""

    def test_bbox_creation(self):
        """Test creating a bounding box"""
        bbox = BoundingBox(-10, 10, -20, 20, -5, 5)
        assert bbox.xmin == -10
        assert bbox.xmax == 10
        assert bbox.ymin == -20
        assert bbox.ymax == 20
        assert bbox.zmin == -5
        assert bbox.zmax == 5

    def test_bbox_center(self):
        """Test computing bounding box center"""
        bbox = BoundingBox(-10, 10, -20, 20, 0, 100)
        center = bbox.center
        assert center.x == 0.0
        assert center.y == 0.0
        assert center.z == 50.0

    def test_bbox_min_point(self):
        """Test getting minimum point"""
        bbox = BoundingBox(-10, 10, -20, 20, 0, 100)
        min_pt = bbox.min_point
        assert min_pt.x == -10
        assert min_pt.y == -20
        assert min_pt.z == 0

    def test_bbox_max_point(self):
        """Test getting maximum point"""
        bbox = BoundingBox(-10, 10, -20, 20, 0, 100)
        max_pt = bbox.max_point
        assert max_pt.x == 10
        assert max_pt.y == 20
        assert max_pt.z == 100


class TestGeometryQuery:
    """Test GeometryQuery utility"""

    def test_get_bounding_box_cylinder(self):
        """Test getting bounding box from a cylinder"""
        cylinder = cq.Workplane("XY").circle(10).extrude(50)
        bbox = GeometryQuery.get_bounding_box(cylinder)

        assert abs(bbox.xmin - (-10)) < 0.1
        assert abs(bbox.xmax - 10) < 0.1
        assert abs(bbox.ymin - (-10)) < 0.1
        assert abs(bbox.ymax - 10) < 0.1
        assert abs(bbox.zmin - 0) < 0.1
        assert abs(bbox.zmax - 50) < 0.1

    def test_get_bounding_box_box(self):
        """Test getting bounding box from a box"""
        box = cq.Workplane("XY").box(20, 30, 40)
        bbox = GeometryQuery.get_bounding_box(box)

        # CadQuery box is centered
        assert abs(bbox.xmin - (-10)) < 0.1
        assert abs(bbox.xmax - 10) < 0.1
        assert abs(bbox.ymin - (-15)) < 0.1
        assert abs(bbox.ymax - 15) < 0.1
        assert abs(bbox.zmin - (-20)) < 0.1
        assert abs(bbox.zmax - 20) < 0.1

    def test_apply_transform_to_bbox(self):
        """Test applying translation to bounding box"""
        bbox = BoundingBox(-10, 10, -10, 10, 0, 50)
        loc = cq.Location(cq.Vector(5, 10, 15))

        transformed = GeometryQuery.apply_transform_to_bbox(bbox, loc)

        assert transformed.xmin == -5
        assert transformed.xmax == 15
        assert transformed.ymin == 0
        assert transformed.ymax == 20
        assert transformed.zmin == 15
        assert transformed.zmax == 65


class TestConstraintSolver:
    """Test ConstraintSolver"""

    def setUp(self):
        self.solver = ConstraintSolver()

    def test_solve_align_center_x(self):
        """Test center alignment on X axis"""
        solver = ConstraintSolver()
        target_bbox = BoundingBox(-10, 10, -10, 10, 0, 50)  # Center at (0,0,25)
        ref_bbox = BoundingBox(20, 40, -10, 10, 0, 50)     # Center at (30,0,25)

        translation = solver.solve_align_center(target_bbox, ref_bbox, "X")

        assert translation.x == 30.0
        assert translation.y == 0.0
        assert translation.z == 0.0

    def test_solve_align_center_xy(self):
        """Test center alignment on XY axes"""
        solver = ConstraintSolver()
        target_bbox = BoundingBox(-10, 10, -10, 10, 0, 50)  # Center at (0,0,25)
        ref_bbox = BoundingBox(10, 30, 20, 40, 0, 50)      # Center at (20,30,25)

        translation = solver.solve_align_center(target_bbox, ref_bbox, "XY")

        assert translation.x == 20.0
        assert translation.y == 30.0
        assert translation.z == 0.0

    def test_solve_align_center_xyz(self):
        """Test center alignment on all axes"""
        solver = ConstraintSolver()
        target_bbox = BoundingBox(0, 20, 0, 20, 0, 50)      # Center at (10,10,25)
        ref_bbox = BoundingBox(-10, 10, -10, 10, 100, 200)  # Center at (0,0,150)

        translation = solver.solve_align_center(target_bbox, ref_bbox, "XYZ")

        assert translation.x == -10.0
        assert translation.y == -10.0
        assert translation.z == 125.0

    def test_solve_align_min_z(self):
        """Test min face alignment on Z axis (bottom faces)"""
        solver = ConstraintSolver()
        target_bbox = BoundingBox(-10, 10, -10, 10, 10, 60)  # Bottom at z=10
        ref_bbox = BoundingBox(-10, 10, -10, 10, 0, 50)     # Bottom at z=0

        translation = solver.solve_align_min(target_bbox, ref_bbox, "Z")

        assert translation.x == 0.0
        assert translation.y == 0.0
        assert translation.z == -10.0  # Move down by 10 to align bottoms

    def test_solve_align_max_z(self):
        """Test max face alignment on Z axis (top faces)"""
        solver = ConstraintSolver()
        target_bbox = BoundingBox(-10, 10, -10, 10, 0, 50)  # Top at z=50
        ref_bbox = BoundingBox(-10, 10, -10, 10, 0, 100)   # Top at z=100

        translation = solver.solve_align_max(target_bbox, ref_bbox, "Z")

        assert translation.x == 0.0
        assert translation.y == 0.0
        assert translation.z == 50.0  # Move up by 50 to align tops


class TestExecutePartCode:
    """Test part code execution"""

    def test_execute_simple_code(self):
        """Test executing simple CadQuery code"""
        code = """import cadquery as cq
result = cq.Workplane("XY").box(10, 10, 10)"""

        obj = execute_part_code(code)
        assert obj is not None

        bbox = GeometryQuery.get_bounding_box(obj)
        assert abs(bbox.xmax - bbox.xmin - 10) < 0.1

    def test_execute_code_missing_result(self):
        """Test code without 'result' variable fails"""
        code = """import cadquery as cq
my_obj = cq.Workplane("XY").box(10, 10, 10)"""

        with pytest.raises(ValueError, match="must assign.*to 'result'"):
            execute_part_code(code)

    def test_execute_code_syntax_error(self):
        """Test code with syntax error fails"""
        code = """import cadquery as cq
result = cq.Workplane("XY").box(10, 10, 10"""  # Missing closing paren

        with pytest.raises(ValueError, match="Failed to execute"):
            execute_part_code(code)


class TestSolveAssemblyFromJSON:
    """Test complete assembly solving from JSON"""

    def test_solve_shaft_hub_assembly(self):
        """Test solving a shaft-hub assembly"""
        json_data = {
            "parts": [
                {
                    "id": "shaft_1",
                    "type": "generated",
                    "instruction": "Create a shaft",
                    "code": "import cadquery as cq\nresult = cq.Workplane('XY').circle(10).extrude(100)"
                },
                {
                    "id": "hub_1",
                    "type": "generated",
                    "instruction": "Create a hub",
                    "code": "import cadquery as cq\nresult = cq.Workplane('XY').circle(25).extrude(30).faces('>Z').workplane().hole(20)"
                }
            ],
            "constraints": [
                {"type": "align", "target": "hub_1", "reference": "shaft_1", "axis": "XY", "method": "center"},
                {"type": "align", "target": "hub_1", "reference": "shaft_1", "axis": "Z", "method": "center"}
            ]
        }

        json_str = json.dumps(json_data)
        assembly = solve_assembly_from_json(json_str, debug=False)

        # Check assembly has both parts
        assert "shaft_1" in assembly.objects
        assert "hub_1" in assembly.objects

    def test_solve_assembly_invalid_json(self):
        """Test solving with invalid JSON fails"""
        with pytest.raises(ValueError, match="Invalid JSON"):
            solve_assembly_from_json("{invalid json")

    def test_solve_assembly_no_parts(self):
        """Test solving with no parts fails"""
        json_data = {
            "parts": [],
            "constraints": []
        }

        json_str = json.dumps(json_data)

        with pytest.raises(Exception):  # Should fail validation
            solve_assembly_from_json(json_str)

    def test_solve_assembly_flange_shaft_hub(self):
        """Test solving a 3-part flange-shaft-hub assembly"""
        json_data = {
            "parts": [
                {
                    "id": "flange_1",
                    "type": "generated",
                    "instruction": "Create a flange",
                    "code": "import cadquery as cq\nresult = cq.Workplane('XY').circle(50).extrude(10)"
                },
                {
                    "id": "shaft_1",
                    "type": "generated",
                    "instruction": "Create a shaft",
                    "code": "import cadquery as cq\nresult = cq.Workplane('XY').circle(15).extrude(100)"
                },
                {
                    "id": "hub_1",
                    "type": "generated",
                    "instruction": "Create a hub",
                    "code": "import cadquery as cq\nresult = cq.Workplane('XY').circle(30).extrude(20).faces('>Z').workplane().hole(15.2)"
                }
            ],
            "constraints": [
                {"type": "align", "target": "shaft_1", "reference": "flange_1", "axis": "XY", "method": "center"},
                {"type": "align", "target": "shaft_1", "reference": "flange_1", "axis": "Z", "method": "max"},
                {"type": "align", "target": "hub_1", "reference": "shaft_1", "axis": "XY", "method": "center"},
                {"type": "align", "target": "hub_1", "reference": "shaft_1", "axis": "Z", "method": "center"}
            ]
        }

        json_str = json.dumps(json_data)
        assembly = solve_assembly_from_json(json_str, debug=False)

        # Check assembly has all three parts
        assert "flange_1" in assembly.objects
        assert "shaft_1" in assembly.objects
        assert "hub_1" in assembly.objects


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
