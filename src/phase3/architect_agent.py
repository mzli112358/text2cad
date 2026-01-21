"""
Architect Agent for Phase 3: Hierarchical Assembly Planning.

This agent decomposes complex assemblies (4+ parts) into manageable sub-assemblies,
generating a hierarchical assembly tree that can be processed by the Phase 2 pipeline.
"""

from typing import List, Tuple, Optional
from dataclasses import dataclass
import json


@dataclass
class AssemblyNode:
    """
    Represents a node in the assembly tree.

    A node can be either:
    - A leaf (part): Actual CAD part with code
    - A branch (subassembly): Contains multiple children and constraints
    """
    id: str
    type: str  # "part" or "subassembly"
    children: List['AssemblyNode']
    constraints: List[dict]  # Constraints with parent/siblings
    description: str

    def is_leaf(self) -> bool:
        """Check if this is a leaf node (part)."""
        return self.type == "part"

    def get_all_parts(self) -> List[str]:
        """Recursively get all part IDs in this subtree."""
        if self.is_leaf():
            return [self.id]

        parts = []
        for child in self.children:
            parts.extend(child.get_all_parts())
        return parts


class AssemblyTree:
    """
    Hierarchical assembly tree structure.

    Represents a complex assembly as a tree of sub-assemblies and parts.
    """

    def __init__(self, root: AssemblyNode):
        """
        Initialize assembly tree.

        Args:
            root: Root node of the tree
        """
        self.root = root

    def to_flat_json(self) -> dict:
        """
        Flatten the tree into Phase 2 compatible JSON format.

        Returns:
            Dictionary with "parts" and "constraints" lists
        """
        all_parts = []
        all_constraints = []

        def traverse(node: AssemblyNode):
            """Recursively traverse tree and collect parts/constraints."""
            if node.is_leaf():
                # This part's code will be filled by the generator
                all_parts.append({
                    "id": node.id,
                    "type": "generated",
                    "instruction": node.description,
                    "code": ""  # To be filled
                })
            else:
                # Process children
                for child in node.children:
                    traverse(child)

                # Add this node's constraints
                all_constraints.extend(node.constraints)

        traverse(self.root)

        return {
            "parts": all_parts,
            "constraints": all_constraints
        }

    def visualize(self, indent: int = 0) -> str:
        """
        Generate text visualization of the tree.

        Args:
            indent: Current indentation level

        Returns:
            Multi-line string representation
        """
        def print_tree(node: AssemblyNode, level: int) -> List[str]:
            prefix = "  " * level
            lines = [f"{prefix}[{node.type}] {node.id}: {node.description}"]

            if node.constraints:
                lines.append(f"{prefix}  Constraints: {len(node.constraints)}")

            for child in node.children:
                lines.extend(print_tree(child, level + 1))

            return lines

        return "\n".join(print_tree(self.root, indent))


class ArchitectAgent:
    """
    Architect Agent: Plans complex assemblies hierarchically.

    Responsibilities:
    1. Analyze prompt complexity (estimate part count)
    2. Decide if hierarchical planning is needed (4+ parts)
    3. Decompose complex assemblies into sub-assemblies
    4. Generate assembly tree structure
    """

    def __init__(self, llm_model=None):
        """
        Initialize Architect Agent.

        Args:
            llm_model: Optional LLM for AI-powered decomposition
        """
        self.model = llm_model

    def analyze_complexity(self, prompt: str) -> int:
        """
        Estimate assembly complexity from prompt.

        Uses heuristics to count expected parts.

        Args:
            prompt: User's assembly request

        Returns:
            Estimated part count
        """
        # Simple keyword-based heuristic
        part_keywords = [
            "part", "component", "shaft", "hub", "flange", "gear",
            "bearing", "box", "housing", "plate", "bracket",
            "bolt", "nut", "washer", "base", "cover"
        ]

        prompt_lower = prompt.lower()
        count = 0

        for keyword in part_keywords:
            # Count occurrences
            count += prompt_lower.count(keyword)

        # Minimum 2 parts for any assembly
        return max(count, 2)

    def should_decompose(self, prompt: str) -> bool:
        """
        Determine if hierarchical planning is needed.

        Args:
            prompt: User's assembly request

        Returns:
            True if complexity requires decomposition (4+ parts)
        """
        complexity = self.analyze_complexity(prompt)
        return complexity >= 4

    def decompose_assembly(self, prompt: str) -> AssemblyTree:
        """
        Decompose complex assembly into hierarchical tree.

        Currently uses rule-based decomposition. In future, can be
        enhanced with LLM-powered intelligent decomposition.

        Args:
            prompt: User's assembly request

        Returns:
            AssemblyTree object
        """
        if self.model:
            return self._decompose_with_llm(prompt)
        else:
            return self._decompose_rule_based(prompt)

    def _decompose_rule_based(self, prompt: str) -> AssemblyTree:
        """
        Rule-based decomposition strategy.

        Simple strategy: Group related parts into sub-assemblies.

        Args:
            prompt: User's assembly request

        Returns:
            AssemblyTree object
        """
        # For demonstration: Create a simple 2-level tree
        # In production, this would use more sophisticated rules

        # Example: Gearbox assembly
        if "gearbox" in prompt.lower():
            # Create sub-assemblies
            input_subassembly = AssemblyNode(
                id="input_assembly",
                type="subassembly",
                description="Input shaft sub-assembly",
                children=[
                    AssemblyNode(
                        id="input_shaft",
                        type="part",
                        description="Input shaft with keyway",
                        children=[],
                        constraints=[]
                    ),
                    AssemblyNode(
                        id="input_gear",
                        type="part",
                        description="Input gear",
                        children=[],
                        constraints=[]
                    )
                ],
                constraints=[
                    {"type": "coaxial", "target": "input_gear",
                     "reference": "input_shaft", "offset": 10.0}
                ]
            )

            output_subassembly = AssemblyNode(
                id="output_assembly",
                type="subassembly",
                description="Output shaft sub-assembly",
                children=[
                    AssemblyNode(
                        id="output_shaft",
                        type="part",
                        description="Output shaft",
                        children=[],
                        constraints=[]
                    ),
                    AssemblyNode(
                        id="output_gear",
                        type="part",
                        description="Output gear",
                        children=[],
                        constraints=[]
                    )
                ],
                constraints=[
                    {"type": "coaxial", "target": "output_gear",
                     "reference": "output_shaft", "offset": 10.0}
                ]
            )

            # Root assembly
            root = AssemblyNode(
                id="gearbox_main",
                type="subassembly",
                description="Complete gearbox assembly",
                children=[input_subassembly, output_subassembly],
                constraints=[
                    {"type": "tangent", "target": "input_gear",
                     "reference": "output_gear", "axis": "Z"}
                ]
            )

            return AssemblyTree(root)

        else:
            # Default: Simple flat structure
            root = AssemblyNode(
                id="main_assembly",
                type="subassembly",
                description="Main assembly",
                children=[
                    AssemblyNode(
                        id="part_1",
                        type="part",
                        description="First part",
                        children=[],
                        constraints=[]
                    ),
                    AssemblyNode(
                        id="part_2",
                        type="part",
                        description="Second part",
                        children=[],
                        constraints=[]
                    )
                ],
                constraints=[
                    {"type": "align", "target": "part_2", "reference": "part_1",
                     "axis": "XY", "method": "center"}
                ]
            )

            return AssemblyTree(root)

    def _decompose_with_llm(self, prompt: str) -> AssemblyTree:
        """
        LLM-powered decomposition (future enhancement).

        Args:
            prompt: User's assembly request

        Returns:
            AssemblyTree object
        """
        # TODO: Implement LLM-powered decomposition
        # This would use the LLM to intelligently decompose the assembly
        raise NotImplementedError("LLM-powered decomposition not yet implemented")

    def plan_assembly(self, prompt: str) -> Tuple[bool, any]:
        """
        Main entry point: Plan an assembly.

        Args:
            prompt: User's assembly request

        Returns:
            Tuple of (is_complex, result)
            - If simple (2-3 parts): (False, {"direct_prompt": prompt})
            - If complex (4+ parts): (True, AssemblyTree)
        """
        if not self.should_decompose(prompt):
            # Simple assembly: Pass directly to Phase 2
            return False, {"direct_prompt": prompt}

        # Complex assembly: Hierarchical planning
        tree = self.decompose_assembly(prompt)
        return True, tree


def demo_architect_agent():
    """Demonstrate the Architect Agent."""
    print("=== Architect Agent Demo ===\n")

    agent = ArchitectAgent()

    # Test 1: Simple assembly
    simple_prompt = "Create a shaft-hub assembly"
    print(f"Prompt: {simple_prompt}")
    is_complex, result = agent.plan_assembly(simple_prompt)
    print(f"Complex: {is_complex}")
    if not is_complex:
        print(f"Result: Direct to Phase 2\n")

    # Test 2: Complex assembly
    complex_prompt = "Design a gearbox with input shaft, output shaft, two gears, and housing"
    print(f"Prompt: {complex_prompt}")
    is_complex, result = agent.plan_assembly(complex_prompt)
    print(f"Complex: {is_complex}")
    if is_complex:
        tree = result
        print("Assembly Tree:")
        print(tree.visualize())
        print("\nFlattened JSON:")
        print(json.dumps(tree.to_flat_json(), indent=2))


if __name__ == "__main__":
    demo_architect_agent()
