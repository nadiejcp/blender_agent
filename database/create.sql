-- Database Schema for Blender AI Agent Component Decomposer

-- Table: component_plans
CREATE TABLE IF NOT EXISTS component_plans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    plan_name VARCHAR(255) NOT NULL,
    root_object VARCHAR(255) NOT NULL DEFAULT 'Root_Container',
    root_location TEXT NOT NULL DEFAULT '[0.0, 0.0, 0.0]',
    root_rotation TEXT NOT NULL DEFAULT '[0.0, 0.0, 0.0]',
    root_scale TEXT NOT NULL DEFAULT '[1.0, 1.0, 1.0]',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Table: components
CREATE TABLE IF NOT EXISTS components (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    plan_id INTEGER,
    name VARCHAR(255) NOT NULL,
    type VARCHAR(50) NOT NULL CHECK (type IN ('retrieved_asset', 'procedural_primitive')),
    suggested_query VARCHAR(255),
    primitive_type VARCHAR(50) CHECK (primitive_type IS NULL OR primitive_type IN ('SPHERE', 'CUBE', 'CYLINDER', 'CONE', 'TORUS', 'MONKEY')),
    parent VARCHAR(255),
    relative_location TEXT NOT NULL DEFAULT '[0.0, 0.0, 0.0]',
    relative_rotation TEXT NOT NULL DEFAULT '[0.0, 0.0, 0.0]',
    relative_scale TEXT NOT NULL DEFAULT '[1.0, 1.0, 1.0]',
    modifiers TEXT NOT NULL DEFAULT '[]',
    color TEXT NOT NULL DEFAULT '[0.8, 0.8, 0.8, 1.0]',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (plan_id) REFERENCES component_plans(id) ON DELETE CASCADE
);
