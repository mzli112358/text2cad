"""
Unit tests for assembly schema v3 (extended constraint types).

Tests the new constraint types: coaxial, distance, equal, mate, tangent
"""

import pytest
import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.phase2.assembly_schema import Constraint, AssemblyPlan, Part


class TestCoaxialConstraint:
    """Test coaxial constraint validation."""

    def test_coaxial_valid(self):
        """Valid coaxial constraint."""
        constraint = Constraint(
            type="coaxial",
            target="gear_1",
            reference="shaft_1",
            offset=10.0
        )
        assert constraint.type == "coaxial"
        assert constraint.offset == 10.0

    def test_coaxial_missing_target(self):
        """Coaxial constraint missing target."""
        with pytest.raises(ValueError, match="coaxial constraint requires"):
            Constraint(
                type="coaxial",
                reference="shaft_1"
            )


class TestDistanceConstraint:
    """Test distance constraint validation."""

    def test_distance_valid(self):
        """Valid distance constraint."""
        constraint = Constraint(
            type="distance",
            target="bearing_1",
            reference="shaft_1",
            direction="Z",
            distance_value=5.0
        )
        assert constraint.direction == "Z"
        assert constraint.distance_value == 5.0

    def test_distance_missing_value(self):
        """Distance constraint missing distance_value."""
        with pytest.raises(ValueError, match="distance constraint requires"):
            Constraint(
                type="distance",
                target="bearing_1",
                reference="shaft_1",
                direction="Z"
            )


class TestEqualConstraint:
    """Test equal constraint validation."""

    def test_equal_valid(self):
        """Valid equal constraint."""
        constraint = Constraint(
            type="equal",
            targets=["part_1", "part_2", "part_3"],
            axis="Z",
            coordinate="min"
        )
        assert len(constraint.targets) == 3
        assert constraint.axis == "Z"

    def test_equal_insufficient_targets(self):
        """Equal constraint with <2 targets."""
        with pytest.raises(ValueError, match="equal constraint requires"):
            Constraint(
                type="equal",
                targets=["part_1"],
                axis="Z",
                coordinate="min"
            )


class TestMateConstraint:
    """Test mate constraint validation."""

    def test_mate_valid(self):
        """Valid mate constraint."""
        constraint = Constraint(
            type="mate",
            target="flange_1",
            reference="base_1",
            target_face="bottom",
            reference_face="top",
            offset=0.0
        )
        assert constraint.target_face == "bottom"
        assert constraint.reference_face == "top"

    def test_mate_missing_face(self):
        """Mate constraint missing face."""
        with pytest.raises(ValueError, match="mate constraint requires"):
            Constraint(
                type="mate",
                target="flange_1",
                reference="base_1",
                target_face="bottom"
            )


class TestTangentConstraint:
    """Test tangent constraint validation."""

    def test_tangent_valid(self):
        """Valid tangent constraint."""
        constraint = Constraint(
            type="tangent",
            target="gear_1",
            reference="gear_2",
            axis="Z"
        )
        assert constraint.axis == "Z"

    def test_tangent_missing_axis(self):
        """Tangent constraint missing axis."""
        with pytest.raises(ValueError, match="tangent constraint requires"):
            Constraint(
                type="tangent",
                target="gear_1",
                reference="gear_2"
            )


class TestAssemblyPlanWithNewConstraints:
    """Test complete assembly plans with new constraint types."""

    def test_assembly_with_coaxial(self):
        """Assembly using coaxial constraint."""
        plan = AssemblyPlan(
            parts=[
                Part(id="shaft_1", instruction="Shaft", code="test"),
                Part(id="gear_1", instruction="Gear", code="test")
            ],
            constraints=[
                Constraint(
                    type="coaxial",
                    target="gear_1",
                    reference="shaft_1",
                    offset=0.0
                )
            ]
        )
        assert len(plan.constraints) == 1

    def test_assembly_with_equal(self):
        """Assembly using equal constraint."""
        plan = AssemblyPlan(
            parts=[
                Part(id="layer_1", instruction="Layer 1", code="test"),
                Part(id="layer_2", instruction="Layer 2", code="test"),
                Part(id="layer_3", instruction="Layer 3", code="test")
            ],
            constraints=[
                Constraint(
                    type="equal",
                    targets=["layer_1", "layer_2", "layer_3"],
                    axis="Z",
                    coordinate="min"
                )
            ]
        )
        assert len(plan.parts) == 3

    def test_assembly_with_mate(self):
        """Assembly using mate constraint."""
        plan = AssemblyPlan(
            parts=[
                Part(id="base", instruction="Base", code="test"),
                Part(id="cover", instruction="Cover", code="test")
            ],
            constraints=[
                Constraint(
                    type="mate",
                    target="cover",
                    reference="base",
                    target_face="bottom",
                    reference_face="top",
                    offset=0.0
                )
            ]
        )
        assert plan.constraints[0].target_face == "bottom"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
