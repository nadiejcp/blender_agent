bl_info = {
    "name": "Blender AI Agent Bridge",
    "author": "Antigravity",
    "version": (1, 0, 0),
    "blender": (3, 0, 0),
    "location": "View3D > Sidebar > AI Agent",
    "description": "Bridge server for controlling Blender via local AI agent host",
    "category": "Development",
}

import bpy
from blender_addon.bridge_server import start_server, stop_server, is_running

class MESH_OT_start_agent_bridge(bpy.types.Operator):
    bl_idname = "wm.start_agent_bridge"
    bl_label = "Start Agent Bridge"
    bl_description = "Start the local socket server bridge for AI Agent"

    def execute(self, context):
        msg = start_server()
        self.report({'INFO'}, msg)
        return {'FINISHED'}

class MESH_OT_stop_agent_bridge(bpy.types.Operator):
    bl_idname = "wm.stop_agent_bridge"
    bl_label = "Stop Agent Bridge"
    bl_description = "Stop the local socket server bridge for AI Agent"

    def execute(self, context):
        msg = stop_server()
        self.report({'INFO'}, msg)
        return {'FINISHED'}

class VIEW3D_PT_agent_bridge_panel(bpy.types.Panel):
    bl_label = "Blender AI Agent"
    bl_idname = "VIEW3D_PT_agent_bridge_panel"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'AI Agent'

    def draw(self, context):
        layout = self.layout
        running = is_running()
        
        status_text = "Status: RUNNING (Port 9876)" if running else "Status: STOPPED"
        icon = 'CHECKBOX_HLT' if running else 'CHECKBOX_DEHLT'
        
        layout.label(text=status_text, icon=icon)
        
        if not running:
            layout.operator("wm.start_agent_bridge", icon='PLAY')
        else:
            layout.operator("wm.stop_agent_bridge", icon='PAUSE')

classes = (
    MESH_OT_start_agent_bridge,
    MESH_OT_stop_agent_bridge,
    VIEW3D_PT_agent_bridge_panel,
)

def register():
    for cls in classes:
        bpy.utils.register_class(cls)

def unregister():
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
    stop_server()

if __name__ == "__main__":
    register()
