"""
Unit tests for Component Decomposer, Asset Retriever, and BPY Generator.
"""

import sys
import os
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from decomposer import ComponentDecomposer, ComponentPlan, Component, Modifier
from asset_retriever import LocalLibraryRetriever, ExternalApiRetriever, AssetRetrieverRouter
from bpy_generator import BPYGenerator
from tests.mock_blender import MockBlenderServer

class MockLLMProvider:
    def chat(self, messages, temperature=0.2):
        return """
        {
          "root_object": "Head_Container",
          "root_location": [0.0, 0.0, 0.0],
          "root_rotation": [0.0, 0.0, 0.0],
          "root_scale": [1.0, 1.0, 1.0],
          "components": [
            {
              "name": "Head_Mesh",
              "type": "retrieved_asset",
              "suggested_query": "human head base mesh",
              "parent": "Head_Container",
              "relative_location": [0.0, 0.0, 0.0],
              "relative_rotation": [0.0, 0.0, 0.0],
              "relative_scale": [1.0, 1.0, 1.0],
              "modifiers": [{"name": "Subsurf", "type": "SUBSURF", "properties": {"levels": 2}}],
              "color": [0.8, 0.6, 0.5, 1.0]
            },
            {
              "name": "Left_Eye",
              "type": "procedural_primitive",
              "primitive_type": "SPHERE",
              "parent": "Head_Mesh",
              "relative_location": [0.3, 0.7, 0.2],
              "relative_rotation": [0.0, 0.0, 0.0],
              "relative_scale": [0.15, 0.15, 0.15],
              "modifiers": [],
              "color": [1.0, 1.0, 1.0, 1.0]
            }
          ]
        }
        """

class Test3DRAGPipeline(unittest.TestCase):

    def test_decomposer_parsing(self):
        mock_llm = MockLLMProvider()
        decomposer = ComponentDecomposer(mock_llm)
        plan = decomposer.decompose("Create a stylized human head")
        
        self.assertEqual(plan.root_object, "Head_Container")
        self.assertEqual(len(plan.components), 2)
        self.assertEqual(plan.components[0].name, "Head_Mesh")
        self.assertEqual(plan.components[0].type, "retrieved_asset")

    def test_asset_retriever_matching_and_fallback(self):
        retriever = LocalLibraryRetriever()
        res = retriever.search("human head base mesh")
        self.assertTrue(res.found)
        self.assertEqual(res.source, "local")
        self.assertIn("human_head.blend", res.file_path)

        # Test fallback rule when query is missing or file path doesn't exist
        mock_plan = ComponentPlan(
            root_object="Root_Container",
            components=[
                Component(
                    name="Alien_Antenna",
                    type="retrieved_asset",
                    suggested_query="unknown_alien_antenna_query_xyz",
                    parent="Root_Container"
                )
            ]
        )
        router = AssetRetrieverRouter(local_retriever=retriever)
        resolved = router.resolve_plan(mock_plan)
        
        # Verify fallback switched component type to procedural_primitive
        comp = resolved.components[0]
        self.assertEqual(comp.type, "procedural_primitive")
        self.assertIsNotNone(comp.primitive_type)

    def test_bpy_generator_code_syntax(self):
        plan = ComponentPlan(
            root_object="Character_Head",
            components=[
                Component(
                    name="Eye_Sphere",
                    type="procedural_primitive",
                    primitive_type="SPHERE",
                    parent="Character_Head",
                    relative_location=[0.2, 0.5, 0.1],
                    color=[1.0, 1.0, 1.0, 1.0]
                )
            ]
        )
        generator = BPYGenerator(default_blend_file="character.blend")
        script = generator.generate_code(plan)

        self.assertIn("def build(bpy):", script)
        self.assertIn("Character_Head", script)
        self.assertIn("Eye_Sphere", script)
        self.assertIn("primitive_uv_sphere_add", script)

if __name__ == "__main__":
    unittest.main()
