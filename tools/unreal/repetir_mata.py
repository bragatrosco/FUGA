import unreal

world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
editor = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
if not world or world.get_name().lower() != "lv_fazenda_acucareira_teste":
    raise RuntimeError("Abra LV_Fazenda_Acucareira_teste.")

actors = editor.get_all_level_actors()
selection = editor.get_selected_level_actors()
markers = [a for a in actors if a.get_actor_label().strip().casefold() == "destino_mata"]
if len(markers) != 1:
    raise RuntimeError(f"Esperado um Target Point chamado Destino_Mata no Organizador. Encontrados: {len(markers)}.")
marker = markers[0]
if marker.get_class().get_name() != "TargetPoint":
    raise RuntimeError(f"Destino_Mata precisa ser Target Point. Tipo atual: {marker.get_class().get_name()}.")
plants = [a for a in selection if a != marker]
if not plants:
    raise RuntimeError("Selecione pelo menos uma planta de referencia no Organizador antes de executar.")
invalid = []
for actor in plants:
    static = actor.get_component_by_class(unreal.StaticMeshComponent)
    skeletal = actor.get_component_by_class(unreal.SkeletalMeshComponent)
    mesh = static.get_editor_property("static_mesh") if static else (
        skeletal.get_editor_property("skeletal_mesh_asset") if skeletal else None)
    if (actor.get_class().get_name() not in ("StaticMeshActor", "SkeletalMeshActor")
            or mesh is None or not mesh.get_path_name().startswith((
                "/Game/Fab/", "/Game/Megaplant_Library/", "/Game/Mobile_Trees_44/", "/Game/Tree/"))):
        asset_path = mesh.get_path_name() if mesh else "sem malha"
        invalid.append(f"{actor.get_actor_label()} ({actor.get_class().get_name()}, {asset_path})")
if invalid:
    raise RuntimeError("Selecao invalida: " + " | ".join(invalid))

landscape_classes = ("Landscape", "LandscapeStreamingProxy")
ignore = [a for a in actors if a.get_class().get_name() not in landscape_classes]

def ground(location):
    hit = unreal.SystemLibrary.line_trace_single(
        world, unreal.Vector(location.x, location.y, location.z + 50000),
        unreal.Vector(location.x, location.y, location.z - 50000),
        unreal.TraceTypeQuery.ECC_VISIBILITY, False, ignore,
        unreal.DrawDebugTrace.NONE, True)
    if hit is None:
        raise RuntimeError(f"Sem terreno em X={location.x:.0f}, Y={location.y:.0f}.")
    return hit.to_dict()["impact_point"].z

locations = [a.get_actor_location() for a in plants]
center_x = sum(p.x for p in locations) / len(locations)
center_y = sum(p.y for p in locations) / len(locations)
target = marker.get_actor_location()
offset = unreal.Vector(target.x - center_x, target.y - center_y, 0)
targets = []
for location in locations:
    new_location = location + offset
    new_location.z = ground(new_location) + location.z - ground(location)
    if any((old.x - new_location.x)**2 + (old.y - new_location.y)**2 < 100**2
           for old in locations):
        raise RuntimeError("O destino sobrepoe o grupo de referencia. Afaste o marcador.")
    targets.append(new_location)

copies = []
with unreal.ScopedEditorTransaction("Repetir trecho de mata"):
    try:
        for actor, original, destination in zip(plants, locations, targets):
            copy = editor.duplicate_actor(actor, world, destination - original)
            if copy is None:
                raise RuntimeError(f"Falha ao duplicar {actor.get_actor_label()}.")
            copies.append(copy)
            copy.set_folder_path("Mata_Expansao")
    except Exception:
        editor.destroy_actors(copies)
        raise
editor.set_selected_level_actors(copies)
unreal.log(f"FUGA: {len(copies)} plantas duplicadas na pasta Mata_Expansao.")
