"""
Component Decomposer Module (Phase 1)
Decomposes user 3D object prompts into a structured anatomical/component hierarchy.
"""

import json
import re
from typing import List, Dict, Any, Optional, Literal
from pydantic import BaseModel, Field
from core.llm import LLMProvider

class Modifier(BaseModel):
    name: str = Field(description="Name for the modifier e.g. Subsurf_Mod")
    type: str = Field(description="Modifier type e.g. SUBSURF, MIRROR, BEVEL")
    properties: Dict[str, Any] = Field(default_factory=dict, description="Key-value pairs of modifier settings e.g. levels: 2")

class Component(BaseModel):
    name: str = Field(description="Unique descriptive name for the sub-part e.g. Head_Mesh, Left_Eye")
    type: Literal["retrieved_asset", "procedural_primitive"] = Field(
        description="Source type: 'retrieved_asset' for organic/complex shapes, 'procedural_primitive' for simple geometric shapes"
    )
    suggested_query: Optional[str] = Field(default=None, description="Search query string if type is retrieved_asset e.g. 'human head base mesh'")
    primitive_type: Optional[Literal["SPHERE", "CUBE", "CYLINDER", "CONE", "TORUS", "MONKEY"]] = Field(
        default="SPHERE", description="Primitive shape if type is procedural_primitive"
    )
    parent: Optional[str] = Field(default=None, description="Parent component name or root container name")
    relative_location: List[float] = Field(default_factory=lambda: [0.0, 0.0, 0.0], description="Local [X, Y, Z] offset relative to parent")
    relative_rotation: List[float] = Field(default_factory=lambda: [0.0, 0.0, 0.0], description="Local [Euler X, Y, Z] rotation in degrees")
    relative_scale: List[float] = Field(default_factory=lambda: [1.0, 1.0, 1.0], description="Local [Scale X, Y, Z]")
    modifiers: List[Modifier] = Field(default_factory=list, description="List of modifiers to apply to this component")
    color: List[float] = Field(default_factory=lambda: [0.8, 0.8, 0.8, 1.0], description="RGBA color tuple [R, G, B, A] normalized 0.0 to 1.0")

class ComponentPlan(BaseModel):
    root_object: str = Field(default="Root_Container", description="Main root object/container name")
    root_location: List[float] = Field(default_factory=lambda: [0.0, 0.0, 0.0])
    root_rotation: List[float] = Field(default_factory=lambda: [0.0, 0.0, 0.0])
    root_scale: List[float] = Field(default_factory=lambda: [1.0, 1.0, 1.0])
    components: List[Component] = Field(default_factory=list, description="Ordered list of sub-components comprising the 3D object")


DECOMPOSER_SYSTEM_PROMPT = """
You are an expert 3D Technical Director and Structural Decomposer for Blender 3D asset creation.
Your task is to analyze a user prompt and decompose the requested 3D object into a clean, structured component hierarchy.

Rules for Decomposition:
1. Break down the target 3D model into logical anatomical or structural sub-parts (e.g. for a stylized head: Head_Mesh, Left_Eye, Right_Eye, Left_Ear, Right_Ear, Nose, Mouth).
2. For organic or complex sculpted shapes (e.g. human face/head, hand, animal body), set `type` to "retrieved_asset" and provide a clear `suggested_query`.
3. For hard-surface, mechanical, or simple geometric shapes (e.g. eyes, horns, teeth, accessories), set `type` to "procedural_primitive" and choose a `primitive_type` ("SPHERE", "CUBE", "CYLINDER", "CONE", "TORUS").
4. Specify relative transforms (location, rotation, scale) to position each component relative to its parent or root container.
5. Add recommended modifiers (e.g. SUBSURF, MIRROR, BEVEL) to enhance geometry quality.
6. Provide distinct RGBA colors per component group for realistic or stylized material assignment.

OUTPUT FORMAT:
You MUST output ONLY a valid JSON object matching the following JSON Schema:
{schema}

Do not include any conversational prose or markdown surrounding the JSON object.
"""

class ComponentDecomposer:
    def __init__(self, llm_provider: LLMProvider):
        self.llm = llm_provider

    def decompose(self, prompt: str) -> ComponentPlan:
        """Decompose user prompt into a structured ComponentPlan."""
        schema_json = json.dumps(ComponentPlan.model_json_schema(), indent=2)
        system_msg = DECOMPOSER_SYSTEM_PROMPT.format(schema=schema_json)
        
        messages = [
            {"role": "system", "content": system_msg},
            {"role": "user", "content": f"Decompose the following 3D object request: '{prompt}'"}
        ]
        
        response_text = self.llm.chat(messages, temperature=0.1)
        return self._parse_response(response_text, prompt)

    def _parse_response(self, text: str, prompt: str) -> ComponentPlan:
        """Parse and validate LLM output into a ComponentPlan instance with fallback handling."""
        clean_text = text.strip()
        # Remove markdown code fences if present
        if "```" in clean_text:
            match = re.search(r"```(?:json)?\s*(.*?)\s*```", clean_text, re.DOTALL)
            if match:
                clean_text = match.group(1).strip()

        try:
            data = json.loads(clean_text)
            return ComponentPlan.model_validate(data)
        except Exception as e:
            print(f"[Decomposer Warning] Could not parse LLM response: {e}. Generating default fallback plan.")
            return self._generate_fallback_plan(prompt)

    def _generate_fallback_plan(self, prompt: str) -> ComponentPlan:
        """Create a default fallback ComponentPlan if LLM schema validation fails."""
        return ComponentPlan(
            root_object="Root_Container",
            root_location=[0.0, 0.0, 0.0],
            root_rotation=[0.0, 0.0, 0.0],
            root_scale=[1.0, 1.0, 1.0],
            components=[
                Component(
                    name="Head_Base",
                    type="retrieved_asset",
                    suggested_query="human head base mesh",
                    primitive_type="SPHERE",
                    parent="Root_Container",
                    relative_location=[0.0, 0.0, 0.0],
                    relative_rotation=[0.0, 0.0, 0.0],
                    relative_scale=[1.0, 1.0, 1.0],
                    modifiers=[Modifier(name="Subsurf_Head", type="SUBSURF", properties={"levels": 2})],
                    color=[0.85, 0.65, 0.55, 1.0]
                ),
                Component(
                    name="Left_Eye",
                    type="procedural_primitive",
                    primitive_type="SPHERE",
                    parent="Head_Base",
                    relative_location=[0.3, 0.7, 0.2],
                    relative_rotation=[0.0, 0.0, 0.0],
                    relative_scale=[0.15, 0.15, 0.15],
                    modifiers=[],
                    color=[1.0, 1.0, 1.0, 1.0]
                ),
                Component(
                    name="Right_Eye",
                    type="procedural_primitive",
                    primitive_type="SPHERE",
                    parent="Head_Base",
                    relative_location=[-0.3, 0.7, 0.2],
                    relative_rotation=[0.0, 0.0, 0.0],
                    relative_scale=[0.15, 0.15, 0.15],
                    modifiers=[],
                    color=[1.0, 1.0, 1.0, 1.0]
                ),
                Component(
                    name="Left_Ear",
                    type="procedural_primitive",
                    primitive_type="CYLINDER",
                    parent="Head_Base",
                    relative_location=[0.95, 0.0, 0.0],
                    relative_rotation=[0.0, 90.0, 0.0],
                    relative_scale=[0.15, 0.1, 0.3],
                    modifiers=[],
                    color=[0.85, 0.65, 0.55, 1.0]
                ),
                Component(
                    name="Right_Ear",
                    type="procedural_primitive",
                    primitive_type="CYLINDER",
                    parent="Head_Base",
                    relative_location=[-0.95, 0.0, 0.0],
                    relative_rotation=[0.0, -90.0, 0.0],
                    relative_scale=[0.15, 0.1, 0.3],
                    modifiers=[],
                    color=[0.85, 0.65, 0.55, 1.0]
                )
            ]
        )
