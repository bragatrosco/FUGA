"""Reconstruct the temporary key on a separate production copy and test the legacy callbacks."""

import hashlib
import json
import sys
from pathlib import Path

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT))
from validar_integracao import run
from verificar_snapshot import digest, write_json


SOURCE = ROOT / "FUGA_V067_RECUPERACAO_20261129.blend"
DESTINATION = ROOT / "FUGA_Character_Studio_V067.blend"
NAME = "FUGA_V067_Visualizacao_Temporaria"
REPORT = ROOT / "validation_restauracao_final.json"


def coordinates(collection, count):
    result = np.empty((count, 3), dtype=np.float32)
    collection.foreach_get("co", result.ravel())
    return result


def preserved_state(lab, human):
    result = []
    for obj in (lab, human):
        count = len(obj.data.vertices)
        checksum = hashlib.sha256(coordinates(obj.data.vertices, count))
        keys = obj.data.shape_keys
        if keys is not None:
            for key in keys.key_blocks:
                if key.name != NAME:
                    checksum.update(key.name.encode())
                    checksum.update(coordinates(key.data, count))
                    checksum.update(str((key.value, key.mute)).encode())
        result.append(checksum.hexdigest())
    return result


def create_key(lab):
    key = lab.shape_key_add(name=NAME, from_mix=False)
    key.relative_key = lab.data.shape_keys.reference_key
    key.value = 0.0
    return key


def main():
    if not bpy.app.background or Path(bpy.data.filepath).resolve() != SOURCE:
        raise RuntimeError("Abra somente a copia de recuperacao em segundo plano")
    if DESTINATION.exists():
        raise RuntimeError("A copia final ja existe; preserve-a e valide-a sem sobrescrever")
    source_hash = digest(SOURCE)
    if source_hash.lower() != SOURCE.with_suffix(".blend.sha256").read_text().strip().lower():
        raise RuntimeError("SHA-256 da origem divergente")
    lab = bpy.data.objects["FUGA_Human_Laboratorio_V067"]
    human = bpy.data.objects["Human"]
    if lab.data == human.data or NAME in lab.data.shape_keys.key_blocks:
        raise RuntimeError("Estado inicial inesperado")
    report = {"aprovada": False, "shape_key": NAME, "origem_sha256": source_hash,
              "configuracoes_testadas": [], "valores_neutralizados": {}}

    def checkpoint(stage):
        report["etapa"] = stage
        write_json(REPORT, report)
        print(f"FUGA: {stage}", flush=True)

    try:
        for key in lab.data.shape_keys.key_blocks:
            if key.name.startswith("FUGA_V067_") and key.value:
                report["valores_neutralizados"][key.name] = key.value
                key.value = 0.0
        bpy.context.view_layer.update()
        baseline = preserved_state(lab, human)
        initial_namespace = {name: id(value) for name, value in bpy.app.driver_namespace.items()}
        modifiers = [(mod.name, mod.show_viewport) for mod in lab.modifiers]
        temporary = create_key(lab)
        _, _, _, catalog, visualize, close = run(report, checkpoint, legacy_key=temporary)
        for index, name in enumerate(catalog, 1):
            visualize(name)
            report["configuracoes_testadas"].append(name)
            if index % 5 == 0:
                checkpoint("visualizador_legado")
        close()
        if NAME in lab.data.shape_keys.key_blocks or len(report["configuracoes_testadas"]) != 33:
            raise RuntimeError("O encerramento nao restaurou o laboratorio")
        if (preserved_state(lab, human) != baseline
                or [(mod.name, mod.show_viewport) for mod in lab.modifiers] != modifiers
                or {name: id(value) for name, value in bpy.app.driver_namespace.items()} != initial_namespace):
            raise RuntimeError("Estado da cena alterado durante os testes")
        key = create_key(lab)
        if not np.array_equal(coordinates(key.data, 19158), coordinates(key.relative_key.data, 19158)):
            raise RuntimeError("A shape key neutra diverge da Basis")
        pending = ROOT / "FUGA_Character_Studio_V067.partial.blend"
        bpy.ops.wm.save_as_mainfile(filepath=str(pending), check_existing=False)
        bpy.ops.wm.open_mainfile(filepath=str(pending), load_ui=False, use_scripts=False)
        lab, human = (bpy.data.objects[name] for name in ("FUGA_Human_Laboratorio_V067", "Human"))
        key = lab.data.shape_keys.key_blocks.get(NAME)
        if (key is None or key.value != 0 or len(key.data) != 19158
                or preserved_state(lab, human) != baseline or digest(SOURCE) != source_hash):
            raise RuntimeError("A copia reaberta diverge da restauracao")
        pending.rename(DESTINATION)
        report.update(aprovada=True, blend_sha256=digest(DESTINATION), blend=DESTINATION.name,
                      vertices=len(key.data), encerramento_validado=True)
        checkpoint("concluida")
    except Exception as exc:
        report["erro"] = repr(exc)
        write_json(REPORT, report)
        raise


if __name__ == "__main__":
    main()
