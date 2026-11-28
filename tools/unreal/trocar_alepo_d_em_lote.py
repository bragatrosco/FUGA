import unreal

def trocar_alepo_d(aplicar=False):
    editor = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if not world or world.get_name().casefold() != "lv_fazenda_acucareira_teste":
        raise RuntimeError("Abra LV_Fazenda_Acucareira_teste e saia do modo Jogar.")

    origem = "/Game/Megaplant_Library/Tree_Aleppo_Pine/Tree_Aleppo_Pine_01/Tree_Aleppo_Pine_01_D"
    nomes = {"sm_mata_alepo_01_d", "sm_mata_aleppo_01_d"}
    candidatos = [
        caminho for caminho in unreal.EditorAssetLibrary.list_assets("/Game", True, False)
        if caminho.rsplit("/", 1)[-1].split(".")[0].casefold() in nomes
    ]
    if len(candidatos) != 1:
        raise RuntimeError(f"Salve uma malha estatica SM_Mata_Aleppo_01_D. Encontradas: {candidatos}")
    malha = unreal.load_asset(candidatos[0])
    if not isinstance(malha, unreal.StaticMesh):
        raise RuntimeError(f"O recurso precisa ser uma malha estatica: {candidatos[0]}")
    alvos = []
    for ator in editor.get_all_level_actors():
        if ator.get_class().get_name() != "SkeletalMeshActor":
            continue
        componente = ator.get_component_by_class(unreal.SkeletalMeshComponent)
        recurso = componente.get_editor_property("skeletal_mesh_asset")
        if recurso and recurso.get_path_name().split(".")[0] == origem:
            alvos.append(ator)

    unreal.log(f"FUGA: {len(alvos)} pinheiros Alepo 01_D encontrados.")
    if not aplicar or not alvos:
        return

    novos = []
    with unreal.ScopedEditorTransaction("Trocar pinheiros Alepo por malhas estaticas"):
        try:
            for antigo in alvos:
                novo = editor.spawn_actor_from_object(
                    malha, antigo.get_actor_location(), antigo.get_actor_rotation())
                if not novo:
                    raise RuntimeError(f"Falha ao criar {antigo.get_actor_label()}.")
                novos.append(novo)
                if not editor.set_actor_transform(novo, antigo.get_actor_transform()):
                    raise RuntimeError(f"Falha ao posicionar {antigo.get_actor_label()}.")
                novo.set_folder_path("Mata_Alepo_D_Estatica")
        except Exception:
            editor.destroy_actors(novos)
            raise
        if not editor.destroy_actors(alvos):
            raise RuntimeError("Falha ao substituir todos os originais. Desfaca a transacao.")
    editor.set_selected_level_actors(novos)
    unreal.log(f"FUGA: {len(novos)} pinheiros estaticos selecionados para o metodo Lote.")

trocar_alepo_d()
