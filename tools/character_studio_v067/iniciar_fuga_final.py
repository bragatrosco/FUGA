"""Install the verified V0.6.7 package in the project profile and bind the production scene."""

import json
import sys
from pathlib import Path
from zipfile import ZipFile

import addon_utils
import bpy
import numpy as np


ROOT = Path(__file__).resolve().parent
MODULE = "fuga_character_studio_v067"
ORIGINAL = "fuga_character_studio"
PROFILE = ROOT / "blender_isolado"
SCENE = ROOT / "FUGA_Character_Studio_V067.blend"
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT))
from restaurar_shape_key import NAME, coordinates, preserved_state
from validar_integracao import run
from verificar_snapshot import digest, write_json


def install():
    checkpoint = json.loads((ROOT / "checkpoint_final.json").read_text(encoding="utf-8"))
    archive = ROOT / checkpoint["zip"]
    if digest(archive) != checkpoint["sha256"]:
        raise ValueError("SHA-256 do add-on divergente")
    directory = PROFILE / "scripts" / "addons"
    directory.mkdir(parents=True, exist_ok=True)
    changed = set()
    with ZipFile(archive) as bundle:
        for member in bundle.namelist():
            parts = Path(member).parts
            if len(parts) != 2 or parts[0] not in (MODULE, ORIGINAL) or parts[1] in (".", ".."):
                raise ValueError("Entrada inesperada no pacote")
            target = directory / member
            target.parent.mkdir(parents=True, exist_ok=True)
            data = bundle.read(member)
            if not target.exists() or target.read_bytes() != data:
                pending = target.with_suffix(target.suffix + ".partial")
                pending.write_bytes(data)
                pending.replace(target)
                changed.add(parts[0])
    sys.path.insert(0, str(directory))
    for name in changed:
        if addon_utils.check(name)[1]:
            addon_utils.disable(name, default_set=False)
        for loaded in tuple(sys.modules):
            if loaded == name or loaded.startswith(name + "."):
                sys.modules.pop(loaded)
    addon = (sys.modules.get(MODULE) if addon_utils.check(MODULE)[1]
             else addon_utils.enable(MODULE, default_set=True))
    if addon is None or Path(addon.__file__).resolve().parent != directory / MODULE:
        raise RuntimeError("O Blender nao carregou o pacote instalado")
    return addon, checkpoint["sha256"]


def show_panel(lab, status, status_path):
    from math import pi
    from mathutils import Euler, Vector

    def show():
        window = bpy.context.window
        if window is None:
            return None
        area = next((item for item in window.screen.areas if item.type == "VIEW_3D"), None)
        if area is None:
            area = next((item for item in window.screen.areas if item.type == "CONSOLE"), None)
            if area is None:
                return None
            area.type = "VIEW_3D"
        space = area.spaces.active
        space.show_region_ui = True
        view = space.region_3d
        view.view_rotation = Euler((pi / 2, 0, 0)).to_quaternion()
        view.view_location = lab.matrix_world @ (
            sum((Vector(corner) for corner in lab.bound_box), Vector((0, 0, 0))) / 8
        )
        view.view_distance = 2.7
        view.view_perspective = "ORTHO"
        area.tag_redraw()
        status["barra_lateral_aberta"] = space.show_region_ui
        write_json(status_path, status)
        return None

    bpy.app.timers.register(show, first_interval=0.3)


def main():
    if (Path(bpy.data.filepath).resolve() != SCENE
            or Path(bpy.utils.resource_path("USER")).resolve() != PROFILE):
        raise RuntimeError("Use a cena final e o perfil dedicado do projeto")
    mode = "install" if "--install" in ARGS else "verify" if "--verify" in ARGS else "open"
    status_path = ROOT / f"validation_fuga_final_{mode}.json"
    lab, human = (bpy.data.objects[name] for name in ("FUGA_Human_Laboratorio_V067", "Human"))
    key = lab.data.shape_keys.key_blocks.get(NAME)
    if key is None or len(key.data) != 19158:
        raise RuntimeError("Shape key restaurada ausente")
    disk_before = digest(SCENE)
    before = preserved_state(lab, human)
    status = {"aprovada": False, "perfil_dedicado": True,
              "preferencia_ja_ativa": bool(addon_utils.check(MODULE)[1])}
    try:
        addon, status["sha256_zip"] = install()
        runtime, controls = {}, {}
        operation, base, historical_base, configurations, visualize, _ = run(
            runtime, lambda stage: print(f"FUGA: {stage}", flush=True), legacy_key=key,
            panel_functions=controls,
        )
        original = (sys.modules.get(ORIGINAL) if addon_utils.check(ORIGINAL)[1]
                    else addon_utils.enable(ORIGINAL, default_set=True))
        if original is None or not original.FUGA_PT_CharacterStudio.is_registered:
            raise RuntimeError("O painel original do Character Studio nao foi registrado")
        addon.attach_live_calculator(operation, base)
        addon.attach_history(historical_base, configurations)
        if addon.attach_lab(bpy.context.scene, historical_base) is None:
            raise RuntimeError("Base do laboratorio divergente")
        addon.attach_legacy(key, visualize, controls["anatomia"], controls["assimetria"])
        if not addon.FUGA_PT_recovery.is_registered or not addon.FUGA_OT_apply_history.poll(bpy.context):
            raise RuntimeError("Painel final ou operador de aplicacao indisponivel")
        if mode in ("install", "verify"):
            area = next((area for area in bpy.context.screen.areas if area.type == "VIEW_3D"), None)
            if area is None:
                area = next(area for area in bpy.context.screen.areas if area.type == "CONSOLE")
                area.type = "VIEW_3D"
            region = next(region for region in area.regions if region.type == "WINDOW")
            with bpy.context.temp_override(area=area, region=region):
                selected = bpy.ops.fuga.historical_preview(configuration="PROJECAO_AMPLIADA")
                applied = bpy.ops.fuga.apply_history()
                if selected != {"FINISHED"} or applied != {"FINISHED"} or key.value != 1:
                    raise RuntimeError("Aplicacao pelo painel falhou")
                if np.array_equal(coordinates(key.data, 19158), coordinates(key.relative_key.data, 19158)):
                    raise RuntimeError("A aplicacao nao produziu deslocamento")
                reset = bpy.ops.fuga.apply_history(reset=True)
            if (reset != {"FINISHED"} or key.value != 0
                    or not np.array_equal(coordinates(key.data, 19158), coordinates(key.relative_key.data, 19158))
                    or preserved_state(lab, human) != before):
                raise RuntimeError("Retorno a referencia neutra falhou")
            status["aplicacao_e_restauracao"] = True
            bpy.context.view_layer.objects.active = lab
            settings = bpy.context.scene.fuga_v067_breasts
            settings.assimetria_projecao = 0.1
            asymmetry_key = lab.data.shape_keys.key_blocks["FUGA_V067_Assimetria_Anatomica"]
            with bpy.context.temp_override(area=area, region=region):
                asymmetric = bpy.ops.fuga.apply_breast_anatomy_v067(asymmetry=True)
                if (asymmetric != {"FINISHED"} or
                        np.array_equal(coordinates(asymmetry_key.data, 19158),
                                       coordinates(asymmetry_key.relative_key.data, 19158))):
                    raise RuntimeError("Controle de assimetria nao produziu deslocamento")
                symmetric = bpy.ops.fuga.apply_breast_anatomy_v067(asymmetry=True, neutral=True)
                if (symmetric != {"FINISHED"} or not np.array_equal(coordinates(asymmetry_key.data, 19158),
                                                                  coordinates(asymmetry_key.relative_key.data, 19158))):
                    raise RuntimeError("Restauracao de simetria falhou")
            status["assimetria_testada"] = True
            for name, value in {
                "volume": .65, "firmeza": .4, "projecao": .2, "separacao": -.2,
                "posicao": -.25, "distribuicao": -.25, "largura_toracica": -.25,
                "circunferencia_busto": .5, "circunferencia_inframamaria": -.2,
                "projecao_mamilos": .3, "dimensao_mamilos": .5, "contorno_peitoral": -.2,
            }.items():
                setattr(settings, name, value)
            with bpy.context.temp_override(area=area, region=region):
                before_display = addon.painel_anatomia.displayed_coordinates(lab, bpy.context)
                custom = bpy.ops.fuga.apply_breast_anatomy_v067()
                after_display = addon.painel_anatomia.displayed_coordinates(lab, bpy.context)
                if (custom != {"FINISHED"} or np.array_equal(before_display, after_display)
                        or bpy.context.view_layer.objects.active != lab):
                    raise RuntimeError("Controles mamarios nao produziram mudanca")
                neutral = bpy.ops.fuga.apply_breast_anatomy_v067(neutral=True)
                if neutral != {"FINISHED"} or preserved_state(lab, human)[1] != before[1]:
                    raise RuntimeError("Restauracao mamaria falhou ou Human foi alterado")
                settings.volume = 0.931
                visible_before = addon.painel_anatomia.displayed_coordinates(lab, bpy.context)
                try:
                    volume_test = bpy.ops.fuga.apply_breast_anatomy_v067()
                    volume_message = None
                except RuntimeError as exc:
                    volume_test = {"CANCELLED"}
                    volume_message = str(exc).strip()
                visible_after = addon.painel_anatomia.displayed_coordinates(lab, bpy.context)
                changed = int(np.count_nonzero(np.linalg.norm(visible_after - visible_before, axis=1) > 1e-6))
                if (volume_test == {"FINISHED"}) != bool(changed):
                    raise RuntimeError("Resultado de volume 0,931 diverge da malha visivel")
                status["volume_0931"] = {"resultado": sorted(volume_test), "vertices_visiveis": changed,
                                          "mensagem": volume_message}
                if changed:
                    bpy.ops.fuga.apply_breast_anatomy_v067(neutral=True)
                lab_before = preserved_state(lab, human)[0]
                human.hide_set(False)
                human.hide_viewport = False
                human.select_set(True)
                bpy.context.view_layer.objects.active = human
                human_before = addon.painel_anatomia.displayed_coordinates(human, bpy.context)
                settings.volume = 0.65
                settings.firmeza = 0.4
                settings.projecao = 0.2
                selected = bpy.ops.fuga.apply_breast_anatomy_v067()
                human_after = addon.painel_anatomia.displayed_coordinates(human, bpy.context)
                if (selected != {"FINISHED"} or np.array_equal(human_before, human_after)
                        or preserved_state(lab, human)[0] != lab_before):
                    raise RuntimeError("A selecao de Human nao foi respeitada")
                status["selecao_human_validada"] = True
            status["controles_mamarios_testados"] = len(addon.painel_anatomia.FIELDS)
        if mode == "install":
            bpy.ops.wm.save_userpref()
        if mode == "verify" and not status["preferencia_ja_ativa"]:
            raise RuntimeError("Ativacao nao persistiu entre instancias")
        if digest(SCENE) != disk_before:
            raise RuntimeError("Arquivo final alterado durante o teste")
        status.update(aprovada=True, celulas_vinculadas=runtime["celulas_vinculadas"],
                      configuracoes=len(configurations), blend_sha256=disk_before,
                      painel_registrado=True, painel_original_registrado=True)
        if mode == "open" and not bpy.app.background:
            show_panel(lab, status, status_path)
        print("FUGA: Character Studio V0.6.7 pronto", flush=True)
    except Exception as exc:
        status["erro"] = repr(exc)
        raise
    finally:
        write_json(status_path, status)


main()
