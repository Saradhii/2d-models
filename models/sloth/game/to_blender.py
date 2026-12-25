"""Optional last step: open sloth.glb in Blender and save sloth_game.blend, so the movements can be changed by hand."""
import os,bpy;H=os.path.dirname(os.path.abspath(__file__))
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.scene.render.fps=30
bpy.ops.import_scene.gltf(filepath=H+'/sloth.glb',disable_bone_shape=True)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=H+'/sloth_game.blend',compress=True)
print([(o.name,o.type) for o in bpy.data.objects],[a.name for a in bpy.data.actions])
