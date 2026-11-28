import unreal

editor = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
def eh_moenda(ator):
    nomes = {componente.get_name() for componente in ator.get_components_by_class(unreal.SceneComponent)}
    return {"Transmissao_Central", "Transmissao_Lateral"}.issubset(nomes)

selecionados = [ator for ator in editor.get_selected_level_actors() if eh_moenda(ator)]
atores = selecionados or [ator for ator in editor.get_all_level_actors() if eh_moenda(ator)]
if len(atores) != 1:
    raise RuntimeError(f"Encontradas {len(atores)} moendas. Volte ao mapa e selecione a instancia desejada.")
ator = atores[0]
unreal.log(f"FUGA DENTES: ator={ator.get_actor_label()} classe={ator.get_class().get_path_name()}")
for componente in ator.get_components_by_class(unreal.SceneComponent):
    pai = componente.get_attach_parent()
    malha = componente.get_editor_property("static_mesh") if isinstance(componente, unreal.StaticMeshComponent) else None
    materiais = [material.get_path_name() if material else None for material in componente.get_materials()] if malha else []
    unreal.log(
        f"FUGA DENTES: componente={componente.get_name()} "
        f"pai={pai.get_name() if pai else None} "
        f"local={componente.get_editor_property('relative_location')} "
        f"rotacao={componente.get_editor_property('relative_rotation')} "
        f"escala={componente.get_editor_property('relative_scale3d')} "
        f"malha={malha.get_path_name() if malha else None} materiais={materiais}"
    )
