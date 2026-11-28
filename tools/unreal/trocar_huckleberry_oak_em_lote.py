import unreal

def trocar_huckleberry_oak(variante="A", aplicar=False, nome_destino=None, caminho_destino=None):
    editor = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if not world or world.get_name().casefold() != "lv_fazenda_acucareira_teste":
        raise RuntimeError("Abra LV_Fazenda_Acucareira_teste e saia do modo Jogar.")

    variante = variante.strip().upper()
    if variante not in ("A", "B", "C", "D"):
        raise ValueError("Use uma variante entre A e D.")
    nome_origem = f"Shrub_Huckleberry_Oak_01_{variante}"
    origem = f"/Game/Megaplant_Library/Shrub_Huckleberry_Oak/Shrub_Huckleberry_Oak_01/{nome_origem}"
    nome_destino = nome_destino or f"SM_Mata_Huckleberry_Oak_01_{variante}"
    caminho_destino = caminho_destino or f"/Game/Megaplant_Library/Shrub_Huckleberry_Oak/SM_Mata_Huckleberry_Oak_01/{nome_destino}.{nome_destino}"
    alvos = []
    for ator in editor.get_all_level_actors():
        if ator.get_class().get_name() != "SkeletalMeshActor":
            continue
        componente = ator.get_component_by_class(unreal.SkeletalMeshComponent)
        recurso = componente.get_editor_property("skeletal_mesh_asset")
        if recurso and recurso.get_path_name().split(".")[0] == origem:
            alvos.append(ator)

    unreal.log(f"FUGA: {len(alvos)} arbustos {nome_origem} encontradas.")
    if not alvos:
        return

    candidatos = [
        caminho for caminho in unreal.EditorAssetLibrary.list_assets("/Game", True, False)
        if (not caminho_destino or caminho == caminho_destino)
        and caminho.rsplit("/", 1)[-1].split(".")[0].casefold() == nome_destino.casefold()
    ]
    if len(candidatos) != 1:
        mensagem = f"Esperada uma malha {nome_destino}. Encontradas: {candidatos}"
        if aplicar:
            raise RuntimeError(mensagem)
        unreal.log_warning(mensagem)
        return
    malha = unreal.load_asset(candidatos[0])
    if not isinstance(malha, unreal.StaticMesh):
        raise RuntimeError(f"O recurso precisa ser uma malha estatica: {candidatos[0]}")
    unreal.log(f"FUGA: malha estatica confirmada: {candidatos[0]}.")
    if not aplicar:
        return

    novos = []
    with unreal.ScopedEditorTransaction("Trocar arbustos por malhas estaticas"):
        try:
            for antigo in alvos:
                novo = editor.spawn_actor_from_object(
                    malha, antigo.get_actor_location(), antigo.get_actor_rotation())
                if not novo:
                    raise RuntimeError(f"Falha ao criar {antigo.get_actor_label()}.")
                novos.append(novo)
                if not editor.set_actor_transform(novo, antigo.get_actor_transform()):
                    raise RuntimeError(f"Falha ao posicionar {antigo.get_actor_label()}.")
                novo.set_folder_path(f"Mata_Huckleberry_Oak_{variante}_Estatica")
        except Exception:
            editor.destroy_actors(novos)
            raise
        if not editor.destroy_actors(alvos):
            raise RuntimeError("Falha ao substituir todos os originais. Desfaca a transacao.")
    editor.set_selected_level_actors(novos)
    unreal.log(f"FUGA: {len(novos)} arbustos estaticos selecionados para o metodo Lote.")

if __name__ == "__main__":
    for variante in ("A", "B", "C", "D"):
        trocar_huckleberry_oak(variante)







