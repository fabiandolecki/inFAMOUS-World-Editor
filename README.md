# inFAMOUS · World Editor

Inspect world records and experiment with geometry and placement for BCUS98119. Start with [native_world_editor.py](tools/native_world_editor.py) and the [map research log](https://github.com/fabiandolecki/inFAMOUS-Map-Progress).

## Scope

This snapshot preserves the original tools and tests layout. Shared Python imports are copied into tools. Some scripts depend on local project settings, staged files, Blender or capture data excluded from Git. Review paths before running scripts that write files.

## Primary tools

- [asset_scale_probe.py](tools/asset_scale_probe.py)
- [build_c18_blender_probe.py](tools/build_c18_blender_probe.py)
- [build_c18_geometry_test.py](tools/build_c18_geometry_test.py)
- [build_geometry_experiment.py](tools/build_geometry_experiment.py)
- [build_merged_geometry_test.py](tools/build_merged_geometry_test.py)
- [build_scene_translation.py](tools/build_scene_translation.py)
- [gurney_geometry_probe.py](tools/gurney_geometry_probe.py)
- [inspect_a16_targets.py](tools/inspect_a16_targets.py)
- [investigate_world.py](tools/investigate_world.py)
- [native_mesh_patch.py](tools/native_mesh_patch.py)
- [native_scene.py](tools/native_scene.py)
- [native_world_editor.py](tools/native_world_editor.py)
- [placement_probe.py](tools/placement_probe.py)
- [probe_mesh_edit.py](tools/probe_mesh_edit.py)
- [scene_family_census.py](tools/scene_family_census.py)
- [scene_record_probe.py](tools/scene_record_probe.py)
- [world_census.py](tools/world_census.py)
- [world_registration_leads.py](tools/world_registration_leads.py)

## Local setup

Open PowerShell in the repository root. Create a Python environment with `python -m venv .venv` and activate it with `.\.venv\Scripts\Activate.ps1`. Check the imports of the selected script for optional libraries. Blender scripts require Blender’s Python environment. Keep local inputs in the relative staging layout expected by each script. Generated reports, exports and game data stay outside Git.
