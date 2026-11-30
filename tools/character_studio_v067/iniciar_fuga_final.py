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
    with ZipFile(archive) as bundle:
        for member in bundle.namelist():
            parts = Path(member).parts
            if len(parts) != 2 or parts[0] != MODULE or parts[1] in (".", ".."):
                raise ValueError("Entrada inesperada no pacote")
            target = directory / member
            target.parent.mkdir(parents=True, exist_ok=True)
            data = bundle.read(member)
            if not target.exists() or target.read_bytes() != data:
                pending = target.with_suffix(target.suffix + ".partial")
                pending.write_bytes(data)
                pending.replace(target)
    sys.path.insert(0, str(directory))
    addon = (sys.modules.get(MODULE) if addon_utils.check(MODULE)[1]
             else addon_utils.enable(MODULE, default_set=True))
    if addon is None or Path(addon.__file__).resolve().parent != directory / MODULE:
        raise RuntimeError("O Blender nao carregou o pacote instalado")
    return addon, checkpoint["sha256"]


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
        runtime = {}
        operation, base, historical_base, configurations, visualize, _ = run(
            runtime, lambda stage: print(f"FUGA: {stage}", flush=True), legacy_key=key,
        )
        addon.attach_live_calculator(operation, base)
        addon.attach_history(historical_base, configurations)
        if addon.attach_lab(bpy.context.scene, historical_base) is None:
            raise RuntimeError("Base do laboratorio divergente")
        addon.attach_legacy(key, visualize)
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
        if mode == "install":
            bpy.ops.wm.save_userpref()
        if mode == "verify" and not status["preferencia_ja_ativa"]:
            raise RuntimeError("Ativacao nao persistiu entre instancias")
        if digest(SCENE) != disk_before:
            raise RuntimeError("Arquivo final alterado durante o teste")
        status.update(aprovada=True, celulas_vinculadas=runtime["celulas_vinculadas"],
                      configuracoes=len(configurations), blend_sha256=disk_before,
                      painel_registrado=True)
        print("FUGA: Character Studio V0.6.7 pronto", flush=True)
    except Exception as exc:
        status["erro"] = repr(exc)
        raise
    finally:
        write_json(status_path, status)


main()
