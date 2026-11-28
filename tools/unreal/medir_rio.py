import json
from pathlib import Path
import unreal

level = "/Game/FUGA/Maps/LV_Fazenda_Acucareira"
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
if world is None or world.get_name() != "LV_Fazenda_Acucareira":
    raise RuntimeError("Abra LV_Fazenda_Acucareira antes de medir o rio.")
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
rivers = [a for a in actors if a.get_class().get_name() == "WaterBodyRiver"]
land = [a for a in actors if a.get_class().get_name() in ("Landscape", "LandscapeStreamingProxy")]
result = {"landscape": [a.get_actor_label() for a in land], "rivers": []}
for river in rivers:
    spline = river.get_component_by_class(unreal.SplineComponent)
    points = []
    for i in range(spline.get_number_of_spline_points()):
        loc = spline.get_location_at_spline_point(i, unreal.SplineCoordinateSpace.WORLD)
        points.append([loc.x, loc.y, loc.z])
    sections = []
    ignore = [a for a in actors if a not in land]
    length = spline.get_spline_length()
    space = unreal.SplineCoordinateSpace.WORLD
    for step in range(21):
        distance = length * step / 20
        center = spline.get_location_at_distance_along_spline(distance, space)
        tangent = spline.get_direction_at_distance_along_spline(distance, space)
        elevations = {}
        for offset in range(-2000, 2001, 200):
            x, y = center.x - tangent.y * offset, center.y + tangent.x * offset
            hit = unreal.SystemLibrary.line_trace_single(
                world, unreal.Vector(x, y, center.z + 50000),
                unreal.Vector(x, y, center.z - 50000), unreal.TraceTypeQuery.ECC_VISIBILITY,
                False, ignore, unreal.DrawDebugTrace.NONE, True)
            if hit is None:
                elevations[offset] = None
                continue
            fields = hit.to_dict()
            if "impact_point" not in fields:
                raise RuntimeError(f"Campos de HitResult disponíveis: {list(fields)}")
            elevations[offset] = fields["impact_point"].z
        sections.append({"distance_cm": distance, "water_z": center.z, "terrain_z_by_offset_cm": elevations})
    result["rivers"].append({"label": river.get_actor_label(), "points_cm": points, "sections": sections})
Path(__file__).with_name("medicao_rio.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
