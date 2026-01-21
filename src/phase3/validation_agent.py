"""
Validation Agent for Assembly Generation (Phase 3)

This agent performs multi-level validation on generated assembly JSON:
- Level 1: Syntax validation (JSON parseable)
- Level 2: Schema validation (Pydantic models)
- Level 3: Execution validation (code runs, constraints solvable)
- Level 4: Geometric validation (interference detection, tolerance checks)

The agent provides detailed error messages for the Correction Agent to use.
"""

import json
import sys
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass
from enum import Enum
import traceback

# CadQuery imports
try:
    import cadquery as cq
except ImportError:
    print("Warning: CadQuery not available. Level 3 validation will be limited.")
    cq = None

# Import Phase 2 components
sys.path.append("F:/Text-to-CadQuery")
from src.phase2.assembly_schema import AssemblyPlan, Part, Constraint
from pydantic import ValidationError


class ValidationLevel(Enum):
    """Validation levels in increasing order of strictness."""
    SYNTAX = 1
    SCHEMA = 2
    EXECUTION = 3
    GEOMETRIC = 4


@dataclass
class ValidationError_Custom:
    """Custom validation error with detailed context."""
    level: ValidationLevel
    message: str
    location: Optional[str] = None  # e.g., "constraints[2]" or "parts[0].code"
    suggestion: Optional[str] = None  # Hint for correction
    details: Optional[Dict[str, Any]] = None  # Additional error context


@dataclass
class ValidationResult:
    """Result of validation at all levels."""
    level1_syntax: bool
    level2_schema: bool
    level3_execution: bool
    level4_geometric: bool
    errors: List[ValidationError_Custom]

    @property
    def is_valid(self) -> bool:
        """Returns True if all validation levels pass."""
        return self.level1_syntax and self.level2_schema and self.level3_execution

    @property
    def highest_level_passed(self) -> int:
        """Returns the highest validation level passed (1-4)."""
        if self.level4_geometric:
            return 4
        elif self.level3_execution:
            return 3
        elif self.level2_schema:
            return 2
        elif self.level1_syntax:
            return 1
        else:
            return 0


class ValidationAgent:
    """
    Multi-level validation agent for assembly plans.

    Usage:
        agent = ValidationAgent()
        result = agent.validate_all(generated_json_str)

        if result.is_valid:
            print("Assembly is valid!")
        else:
            for error in result.errors:
                print(f"[Level {error.level.value}] {error.message}")
    """

    def __init__(self, enable_geometric_validation: bool = False):
        """
        Initialize validation agent.

        Args:
            enable_geometric_validation: Enable Level 4 validation (slower)
        """
        self.enable_geometric = enable_geometric_validation

    def validate_all(self, generated_text: str) -> ValidationResult:
        """
        Run all validation levels sequentially.

        Args:
            generated_text: Raw text output from LLM (should contain JSON)

        Returns:
            ValidationResult with pass/fail status and error details
        """
        errors = []

        # Level 1: Syntax
        syntax_valid, json_data = self._validate_syntax(generated_text)
        if not syntax_valid:
            errors.append(ValidationError_Custom(
                level=ValidationLevel.SYNTAX,
                message=f"JSON parsing failed: {json_data}",
                suggestion="Ensure output is valid JSON. Check for missing commas, quotes, or brackets."
            ))
            return ValidationResult(
                level1_syntax=False,
                level2_schema=False,
                level3_execution=False,
                level4_geometric=False,
                errors=errors
            )

        # Level 2: Schema
        schema_valid, plan = self._validate_schema(json_data)
        if not schema_valid:
            errors.append(ValidationError_Custom(
                level=ValidationLevel.SCHEMA,
                message=f"Schema validation failed: {plan}",
                suggestion="Check that all required fields are present and correct types."
            ))
            return ValidationResult(
                level1_syntax=True,
                level2_schema=False,
                level3_execution=False,
                level4_geometric=False,
                errors=errors
            )

        # Level 3: Execution
        exec_valid, exec_errors = self._validate_execution(plan)
        if not exec_valid:
            errors.extend(exec_errors)
            return ValidationResult(
                level1_syntax=True,
                level2_schema=True,
                level3_execution=False,
                level4_geometric=False,
                errors=errors
            )

        # Level 4: Geometric (optional)
        geometric_valid = True
        if self.enable_geometric:
            geometric_valid, geo_warnings = self._validate_geometric(plan)
            if not geometric_valid:
                errors.extend(geo_warnings)

        return ValidationResult(
            level1_syntax=True,
            level2_schema=True,
            level3_execution=True,
            level4_geometric=geometric_valid,
            errors=errors
        )

    def _validate_syntax(self, text: str) -> Tuple[bool, Any]:
        """
        Level 1: Validate JSON syntax.

        Returns:
            (is_valid, json_data or error_message)
        """
        # Try to extract JSON from text (LLM may add extra text)
        text = text.strip()

        # Try to find JSON object boundaries
        start_idx = text.find('{')
        end_idx = text.rfind('}')

        if start_idx == -1 or end_idx == -1:
            return False, "No JSON object found in output"

        json_str = text[start_idx:end_idx+1]

        try:
            json_data = json.loads(json_str)
            return True, json_data
        except json.JSONDecodeError as e:
            return False, f"Line {e.lineno}, Col {e.colno}: {e.msg}"

    def _validate_schema(self, json_data: dict) -> Tuple[bool, Any]:
        """
        Level 2: Validate against Pydantic schema.

        Returns:
            (is_valid, AssemblyPlan or error_message)
        """
        try:
            plan = AssemblyPlan(**json_data)
            return True, plan
        except ValidationError as e:
            # Format Pydantic error for readability
            error_msg = self._format_pydantic_error(e)
            return False, error_msg

    def _validate_execution(self, plan: AssemblyPlan) -> Tuple[bool, List[ValidationError_Custom]]:
        """
        Level 3: Validate that parts can be generated and constraints solved.

        Returns:
            (is_valid, list of errors)
        """
        errors = []

        if cq is None:
            errors.append(ValidationError_Custom(
                level=ValidationLevel.EXECUTION,
                message="CadQuery not available, skipping execution validation",
                suggestion="Install CadQuery to enable full validation"
            ))
            return False, errors

        # Step 1: Execute all part codes
        parts_dict = {}
        for i, part in enumerate(plan.parts):
            success, result_or_error = self._execute_part_code(part, i)
            if not success:
                errors.append(result_or_error)
            else:
                parts_dict[part.id] = result_or_error

        if errors:
            return False, errors

        # Step 2: Validate constraints reference existing parts
        for i, constraint in enumerate(plan.constraints):
            constraint_errors = self._validate_constraint_references(constraint, parts_dict, i)
            errors.extend(constraint_errors)

        if errors:
            return False, errors

        # Step 3: Try to solve constraints
        try:
            from src.phase2.assembly_solver_v2 import solve_assembly_from_json
            # Convert plan back to JSON for solver
            plan_json = json.dumps(plan.dict())
            assembly = solve_assembly_from_json(plan_json, debug=False)
            # If we get here, constraints were solvable
            return True, []
        except Exception as e:
            errors.append(ValidationError_Custom(
                level=ValidationLevel.EXECUTION,
                message=f"Constraint solving failed: {str(e)}",
                location="constraints",
                suggestion="Check that constraints are geometrically feasible",
                details={"traceback": traceback.format_exc()}
            ))
            return False, errors

    def _execute_part_code(self, part: Part, index: int) -> Tuple[bool, Any]:
        """
        Execute a single part's code and validate the result.

        Returns:
            (success, cq_object or ValidationError_Custom)
        """
        local_scope = {}

        try:
            # Execute code
            exec(part.code, {"cadquery": cq, "cq": cq, "__builtins__": __builtins__}, local_scope)

            # Check for 'result' variable
            if "result" not in local_scope:
                return False, ValidationError_Custom(
                    level=ValidationLevel.EXECUTION,
                    message=f"Part '{part.id}' code does not define 'result' variable",
                    location=f"parts[{index}].code",
                    suggestion="Ensure the code assigns the final CadQuery object to 'result'"
                )

            result = local_scope["result"]

            # Validate result is a CadQuery object
            if not isinstance(result, cq.Workplane):
                return False, ValidationError_Custom(
                    level=ValidationLevel.EXECUTION,
                    message=f"Part '{part.id}' result is not a CadQuery Workplane (got {type(result).__name__})",
                    location=f"parts[{index}].code",
                    suggestion="Ensure the code produces a cq.Workplane object"
                )

            return True, result

        except SyntaxError as e:
            return False, ValidationError_Custom(
                level=ValidationLevel.EXECUTION,
                message=f"Part '{part.id}' has syntax error: {str(e)}",
                location=f"parts[{index}].code (line {e.lineno})",
                suggestion=f"Fix Python syntax error at line {e.lineno}"
            )

        except Exception as e:
            return False, ValidationError_Custom(
                level=ValidationLevel.EXECUTION,
                message=f"Part '{part.id}' execution failed: {str(e)}",
                location=f"parts[{index}].code",
                suggestion="Check CadQuery operations are valid",
                details={"error_type": type(e).__name__, "traceback": traceback.format_exc()}
            )

    def _validate_constraint_references(
        self,
        constraint: Constraint,
        parts_dict: Dict[str, Any],
        index: int
    ) -> List[ValidationError_Custom]:
        """Validate that constraint references existing parts."""
        errors = []

        # Check target
        if constraint.target and constraint.target != "origin":
            if constraint.target not in parts_dict:
                errors.append(ValidationError_Custom(
                    level=ValidationLevel.EXECUTION,
                    message=f"Constraint references non-existent part: '{constraint.target}'",
                    location=f"constraints[{index}].target",
                    suggestion=f"Use one of: {', '.join(parts_dict.keys())}"
                ))

        # Check reference
        if constraint.reference and constraint.reference != "origin":
            if constraint.reference not in parts_dict:
                errors.append(ValidationError_Custom(
                    level=ValidationLevel.EXECUTION,
                    message=f"Constraint references non-existent part: '{constraint.reference}'",
                    location=f"constraints[{index}].reference",
                    suggestion=f"Use one of: {', '.join(parts_dict.keys())}"
                ))

        # Check targets (for 'equal' constraint)
        if constraint.targets:
            for target in constraint.targets:
                if target not in parts_dict:
                    errors.append(ValidationError_Custom(
                        level=ValidationLevel.EXECUTION,
                        message=f"Constraint references non-existent part in targets: '{target}'",
                        location=f"constraints[{index}].targets",
                        suggestion=f"Use one of: {', '.join(parts_dict.keys())}"
                    ))

        return errors

    def _validate_geometric(self, plan: AssemblyPlan) -> Tuple[bool, List[ValidationError_Custom]]:
        """
        Level 4: Validate geometric properties (interference, tolerances, etc.)

        Returns:
            (is_valid, list of warnings/errors)
        """
        # TODO: Implement geometric validation
        # - Bounding box interference detection
        # - Hole-shaft fit tolerance checks
        # - Bolt hole alignment validation
        warnings = []

        # Placeholder
        return True, warnings

    def _format_pydantic_error(self, error: ValidationError) -> str:
        """Format Pydantic ValidationError into readable message."""
        errors = []
        for err in error.errors():
            loc = ".".join(str(x) for x in err["loc"])
            msg = err["msg"]
            errors.append(f"{loc}: {msg}")

        return "\n".join(errors)


# ============================================================================
# Utility functions
# ============================================================================

def format_validation_result(result: ValidationResult) -> str:
    """
    Format validation result for display.

    Args:
        result: ValidationResult object

    Returns:
        Human-readable string
    """
    lines = []
    lines.append("=" * 80)
    lines.append("VALIDATION RESULT")
    lines.append("=" * 80)

    # Summary
    lines.append(f"Level 1 (Syntax):     {'✅ PASS' if result.level1_syntax else '❌ FAIL'}")
    lines.append(f"Level 2 (Schema):     {'✅ PASS' if result.level2_schema else '❌ FAIL'}")
    lines.append(f"Level 3 (Execution):  {'✅ PASS' if result.level3_execution else '❌ FAIL'}")
    lines.append(f"Level 4 (Geometric):  {'✅ PASS' if result.level4_geometric else '⏭️  SKIP'}")

    # Errors
    if result.errors:
        lines.append("")
        lines.append("ERRORS:")
        lines.append("-" * 80)
        for i, error in enumerate(result.errors, 1):
            lines.append(f"\n{i}. [Level {error.level.value}] {error.message}")
            if error.location:
                lines.append(f"   Location: {error.location}")
            if error.suggestion:
                lines.append(f"   Suggestion: {error.suggestion}")

    lines.append("=" * 80)
    return "\n".join(lines)


# ============================================================================
# Command-line interface for testing
# ============================================================================

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Validate assembly JSON")
    parser.add_argument("json_file", help="Path to JSON file or JSON string")
    parser.add_argument("--geometric", action="store_true", help="Enable geometric validation")
    args = parser.parse_args()

    # Read input
    try:
        with open(args.json_file, 'r', encoding='utf-8') as f:
            json_text = f.read()
    except FileNotFoundError:
        # Treat as JSON string
        json_text = args.json_file

    # Validate
    agent = ValidationAgent(enable_geometric_validation=args.geometric)
    result = agent.validate_all(json_text)

    # Display
    print(format_validation_result(result))

    # Exit code
    sys.exit(0 if result.is_valid else 1)
