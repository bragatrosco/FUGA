import math
import unreal

blueprint = unreal.load_asset("/Game/FUGA/Maps/BP_Moenda")
if not blueprint:
    raise RuntimeError("BP_Moenda ausente.")
sistema = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
biblioteca = unreal.SubobjectDataBlueprintFunctionLibrary
itens = {}
for handle in sistema.k2_gather_subobject_data_for_blueprint(blueprint):
    dados = biblioteca.get_data(handle)
    itens[str(biblioteca.get_variable_name(dados))] = dados

prefixo = "Dentes_Auto_Lateral_Pino_"
grupo = itens.get("Dentes_Auto_Lateral")
pinos = []
for numero in range(1, 25):
    dados = itens.get(f"{prefixo}{numero:02d}")
    if dados is None or grupo is None:
        raise RuntimeError("Grupo lateral ou um dos 24 pinos esta ausente.")
    pai = biblioteca.get_data(biblioteca.get_parent_handle(dados))
    if str(biblioteca.get_variable_name(pai)) != "Dentes_Auto_Lateral":
        raise RuntimeError(f"Pino {numero} fora do grupo lateral.")
    pino = biblioteca.get_object_for_blueprint(dados, blueprint)
    if not isinstance(pino, unreal.StaticMeshComponent):
        raise RuntimeError(f"Pino {numero} sem componente de malha.")
    pinos.append(pino)

referencia = pinos[12]
local = referencia.get_editor_property("relative_location")
rotacao = referencia.get_editor_property("relative_rotation")
escala = referencia.get_editor_property("relative_scale3d")
# Representacoes diferentes do Rotator podem apontar para o mesmo eixo.
eixo_axial = abs(math.cos(math.radians(rotacao.pitch)) *
                 math.cos(math.radians(rotacao.roll)))
usar_encaixe_aprovado = eixo_axial < 0.999
if usar_encaixe_aprovado:
    unreal.log_warning("FUGA: Pino_13 do Blueprint ainda radial. Aplicando o encaixe aprovado na captura.")
    local = unreal.Vector(-89, 0, -10)
    rotacao = unreal.Rotator(0, 180, 0)
    escala = unreal.Vector(0.045, 0.045, 0.14)
raio = math.hypot(local.x, local.y)
if raio <= 0:
    raise RuntimeError("Pino_13 esta no centro do disco.")
fase = math.atan2(local.y, local.x)

with unreal.ScopedEditorTransaction("Alinhar pinos da transmissao lateral"):
    blueprint.modify()
    for numero, pino in enumerate(pinos, start=1):
        if numero == 13 and not usar_encaixe_aprovado:
            continue
        angulo = fase + math.tau * (numero - 13) / len(pinos)
        pino.modify()
        pino.set_editor_property("relative_location", unreal.Vector(
            raio * math.cos(angulo), raio * math.sin(angulo), local.z))
        pino.set_editor_property("relative_rotation", rotacao)
        pino.set_editor_property("relative_scale3d", escala)
    unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)

unreal.log(f"FUGA: 24 pinos laterais a cada 15 graus, raio {raio:.2f} cm, Z {local.z:.2f}.")
