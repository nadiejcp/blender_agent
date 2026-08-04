-- Initial Data Insertion for Component Decomposer Fallback Plan

INSERT INTO component_plans (id, plan_name, root_object, root_location, root_rotation, root_scale)
VALUES (1, 'Default Head Plan', 'Root_Container', '[0.0, 0.0, 0.0]', '[0.0, 0.0, 0.0]', '[1.0, 1.0, 1.0]');

INSERT INTO components (plan_id, name, type, suggested_query, primitive_type, parent, relative_location, relative_rotation, relative_scale, modifiers, color)
VALUES 
(1, 'Head_Base', 'retrieved_asset', 'human head base mesh', 'SPHERE', 'Root_Container', '[0.0, 0.0, 0.0]', '[0.0, 0.0, 0.0]', '[1.0, 1.0, 1.0]', '[{"name": "Subsurf_Head", "type": "SUBSURF", "properties": {"levels": 2}}]', '[0.85, 0.65, 0.55, 1.0]'),
(1, 'Left_Eye', 'procedural_primitive', NULL, 'SPHERE', 'Head_Base', '[0.3, 0.7, 0.2]', '[0.0, 0.0, 0.0]', '[0.15, 0.15, 0.15]', '[]', '[1.0, 1.0, 1.0, 1.0]'),
(1, 'Right_Eye', 'procedural_primitive', NULL, 'SPHERE', 'Head_Base', '[-0.3, 0.7, 0.2]', '[0.0, 0.0, 0.0]', '[0.15, 0.15, 0.15]', '[]', '[1.0, 1.0, 1.0, 1.0]'),
(1, 'Left_Ear', 'procedural_primitive', NULL, 'CYLINDER', 'Head_Base', '[0.95, 0.0, 0.0]', '[0.0, 90.0, 0.0]', '[0.15, 0.1, 0.3]', '[]', '[0.85, 0.65, 0.55, 1.0]'),
(1, 'Right_Ear', 'procedural_primitive', NULL, 'CYLINDER', 'Head_Base', '[-0.95, 0.0, 0.0]', '[0.0, -90.0, 0.0]', '[0.15, 0.1, 0.3]', '[]', '[0.85, 0.65, 0.55, 1.0]');
