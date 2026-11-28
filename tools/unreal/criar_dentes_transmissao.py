"""Executar no console Python do Unreal, com BP_Moenda salvo."""
import math
from datetime import datetime
import unreal

CAMINHO = "/Game/FUGA/Maps/BP_Moenda"
MATERIAL = "/Game/MeshRift_CW_MaterialPackSample/Materials/Instances/MI_Chiselled_Chipped"
CONFIGURACOES = (
    ("Transmissao_Central", "Dentes_Auto_Central", 45, "face"),
    ("Transmissao_Lateral", "Dentes_Auto_Lateral", 24, "radial"),
)


def criar_dentes():
    editor = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
    mundo = editor.get_editor_world()
    if not mundo or mundo.get_name().casefold() != "lv_fazenda_acucareira_teste":
        raise RuntimeError("Abra LV_Fazenda_Acucareira_teste, fora do modo Jogar.")
    blueprint = unreal.load_asset(CAMINHO)
    malha = unreal.load_asset("/Engine/BasicShapes/Cylinder")
    material = unreal.load_asset(MATERIAL)
    if not blueprint or not malha or not material:
        raise RuntimeError("Nao foi possivel carregar Blueprint, cilindro ou madeira.")

    sistema = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    biblioteca = unreal.SubobjectDataBlueprintFunctionLibrary
    itens = {}
    for handle in sistema.k2_gather_subobject_data_for_blueprint(blueprint):
        dados = biblioteca.get_data(handle)
        objeto = biblioteca.get_object_for_blueprint(dados, blueprint)
        if objeto:
            itens[str(biblioteca.get_variable_name(dados))] = (handle, objeto)

    for disco, nome, quantidade, tipo in CONFIGURACOES:
        if disco not in itens:
            raise RuntimeError(f"Componente ausente: {disco}.")


    backup = CAMINHO + "_AntesDentes_" + datetime.now().strftime("%Y%m%d_%H%M%S")
    if not unreal.EditorAssetLibrary.duplicate_asset(CAMINHO, backup):
        raise RuntimeError("Falha ao criar copia de seguranca.")
    if not unreal.EditorAssetLibrary.save_asset(backup):
        raise RuntimeError("Falha ao salvar copia de seguranca.")

    for disco, nome, quantidade, tipo in CONFIGURACOES:
        if nome in itens:
            dados_antigos = biblioteca.get_data(itens[nome][0])
            if not sistema.delete_subobject(biblioteca.get_parent_handle(dados_antigos), itens[nome][0], blueprint):
                raise RuntimeError(f"Falha ao reparar {nome}.")
        if any(chave.startswith(nome + "_Pino_") for chave in itens):
            raise RuntimeError(f"Os pinos individuais de {nome} ja existem.")
    criados = []
    try:
        with unreal.ScopedEditorTransaction("Adicionar dentes da transmissao"):
            for disco, nome, quantidade, tipo in CONFIGURACOES:
                pai, componente_disco = itens[disco]
                escala = componente_disco.get_editor_property("relative_scale3d")
                if min(escala.x, escala.y, escala.z) <= 0:
                    raise RuntimeError(f"Escala invalida em {disco}.")
                handle, motivo = sistema.add_new_subobject(unreal.AddNewSubobjectParams(
                    parent_handle=pai,
                    new_class=unreal.SceneComponent,
                    blueprint_context=blueprint,
                    conform_transform_to_parent=True,
                ))
                dados = biblioteca.get_data(handle)
                componente = biblioteca.get_object_for_blueprint(dados, blueprint)
                if not componente:
                    raise RuntimeError(f"Falha ao criar {nome}: {motivo}")
                criados.append(handle)
                if not sistema.rename_subobject(handle, unreal.Text(nome)):
                    raise RuntimeError(f"Falha ao nomear {nome}.")
                componente.set_editor_property("relative_location", unreal.Vector(0, 0, 0))
                componente.set_editor_property("relative_rotation", unreal.Rotator(0, 0, 0))
                # Neutraliza a escala achatada do disco. As instancias usam centimetros.
                componente.set_editor_property("relative_scale3d", unreal.Vector(
                    1 / escala.x, 1 / escala.y, 1 / escala.z))
                componente.set_mobility(unreal.ComponentMobility.MOVABLE)
                raio = 50 * escala.x
                for indice in range(quantidade):
                    angulo = math.tau * indice / quantidade
                    c, s = math.cos(angulo), math.sin(angulo)
                    if tipo == "face":
                        # Pinos na face inferior do disco horizontal.
                        posicao = unreal.Vector((raio - 6) * c, (raio - 6) * s,
                                                -50 * escala.z - 5)
                        rotacao = unreal.Rotator(0, 0, 0)
                        comprimento = 14
                    else:
                        # Pinos radiais em torno do disco vertical.
                        posicao = unreal.Vector((raio + 3) * c, (raio + 3) * s, 0)
                        rotacao = unreal.Rotator(90, math.degrees(angulo), 0)
                        comprimento = 14
                    pino_handle, motivo = sistema.add_new_subobject(unreal.AddNewSubobjectParams(
                        parent_handle=handle, new_class=unreal.StaticMeshComponent,
                        blueprint_context=blueprint, conform_transform_to_parent=True))
                    pino = biblioteca.get_object_for_blueprint(biblioteca.get_data(pino_handle), blueprint)
                    if not pino:
                        raise RuntimeError(f"Falha ao criar pino: {motivo}")
                    criados.append(pino_handle)
                    sistema.rename_subobject(pino_handle, unreal.Text(f"{nome}_Pino_{indice + 1:02d}"))
                    pino.set_mobility(unreal.ComponentMobility.MOVABLE)
                    pino.set_static_mesh(malha)
                    pino.set_material(0, material)
                    pino.set_editor_property("relative_location", posicao)
                    pino.set_editor_property("relative_rotation", rotacao)
                    pino.set_editor_property("relative_scale3d", unreal.Vector(0.045, 0.045, comprimento / 100))
                    pino.set_visibility(True)
                    pino.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
                unreal.log(f"FUGA: {nome}: {quantidade} dentes, passo {360 / quantidade:.3f} graus.")
        unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
    except Exception:
        for handle in reversed(criados):
            sistema.delete_subobject(biblioteca.get_parent_handle(biblioteca.get_data(handle)), handle, blueprint)
        unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
        raise

    unreal.log(f"FUGA: dentes adicionados ao Blueprint. Backup: {backup}")
    unreal.log("FUGA: confira no Viewport e salve BP_Moenda quando aprovar o encaixe.")


if __name__ == "__main__":
    criar_dentes()
