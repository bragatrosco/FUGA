import unreal

editor = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
if not world or not world.get_name().casefold().startswith("lv_fazenda_acucareira_teste"):
    raise RuntimeError("Abra a fazenda de teste e saia do modo Jogar.")

components = []
for actor in editor.get_selected_level_actors():
    if actor.get_class().get_name() != "SkeletalMeshActor":
        continue
    component = actor.get_component_by_class(unreal.SkeletalMeshComponent)
    mesh = component.get_editor_property("skeletal_mesh_asset") if component else None
    if mesh and mesh.get_path_name().startswith("/Game/Megaplant_Library/"):
        components.append(component)

if not components:
    raise RuntimeError("Selecione as plantas esqueleticas distantes da Megaplant_Library.")

pending = [component for component in components
           if not component.get_editor_property("no_skeleton_update")]
with unreal.ScopedEditorTransaction("Otimizar mata distante"):
    for component in pending:
        component.get_owner().modify()
        component.modify()
        component.set_editor_property("no_skeleton_update", True)

unreal.log(f"FUGA: {len(pending)} plantas ajustadas de {len(components)} selecionadas.")
