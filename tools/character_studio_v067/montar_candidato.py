import hashlib
import json
import argparse
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from verificar_snapshot import ROOT, digest, write_json


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--integracao", action="store_true")
    parser.add_argument("--previa", action="store_true")
    parser.add_argument("--final", action="store_true")
    args = parser.parse_args()
    integrated = args.integracao or args.previa or args.final
    def read(name):
        return json.loads((ROOT / name).read_text(encoding="utf-8"))

    snapshot = read("snapshot_sha256.json")
    arrays = read("validation_C4323_isolada.json")
    namespace = read("validation_namespace_isolada.json")
    functions = read("validation_funcoes_isolada.json")
    if (len(snapshot) < 4956 or not arrays["aprovada"] or not namespace["aprovada"]
            or not functions["aprovada"]
            or digest(ROOT / "config_C4323.json") != arrays["config_sha256"]
            or digest(ROOT / "unified_array_restorer.py") != arrays["modulo_sha256"]
            or digest(ROOT / "namespace_complementar.py") != namespace["modulo_sha256"]):
        raise RuntimeError("Checkpoints de preservacao ou validacao invalidos")

    name = "fuga_character_studio_v067"
    label = "final" if args.final else "previa_visual" if args.previa else "integracao_isolada" if integrated else "candidato"
    archive = ROOT / f"FUGA_Character_Studio_V067_{label}.zip"
    partial = archive.with_suffix(".partial")
    inputs = {
        "__init__.py": "addon_init.py",
        **{file: file for file in (
            "unified_array_restorer.py", "namespace_complementar.py", "integracao_privada.py",
            "painel_anatomia.py",
            "config_C4323.json", "validation_C4323_isolada.json",
            "validation_namespace_isolada.json", "validation_funcoes_isolada.json",
        )},
    }
    if integrated:
        report_name = "validation_integracao_privada.json"
        report = read(report_name)
        if (not report["aprovada"] or not report["cena_preservada"]
                or report["motor_executado"] or not report["identidade_tripla"]
                or report["ancoras"] != 2588 or report["celulas_vinculadas"] != 490):
            raise RuntimeError("A integracao isolada ainda nao foi aprovada")
        inputs[report_name] = report_name
    if args.previa or args.final:
        motor = read("validation_motor_isolado.json")
        if not motor["aprovada"] or not motor["cena_preservada"] or not motor.get("previa_visual"):
            raise RuntimeError("A amostra do motor ainda nao foi validada")
        inputs["validation_motor_isolado.json"] = "validation_motor_isolado.json"
    if args.final:
        final = read("validation_restauracao_final.json")
        if (not final["aprovada"] or final["celulas_vinculadas"] != 491
                or len(final["configuracoes_testadas"]) != 33
                or digest(ROOT / final["blend"]) != final["blend_sha256"]):
            raise RuntimeError("Restauracao final sem validacao integral")
        inputs["validation_restauracao_final.json"] = "validation_restauracao_final.json"
        for file in ("__init__.py", "cilios.py", "sobrancelhas.py"):
            inputs[f"fuga_character_studio/{file}"] = f"studio_original/{file}"

    def zip_path(target):
        return target if "/" in target else f"{name}/{target}"
    with ZipFile(partial, "w", ZIP_DEFLATED) as bundle:
        for target, source in inputs.items():
            data = (ROOT / source).read_bytes()
            if target.endswith(".py"):
                compile(data, target, "exec")
            entry = ZipInfo(zip_path(target))
            bundle.writestr(entry, data, compress_type=ZIP_DEFLATED)
    with ZipFile(partial) as bundle:
        if bundle.testzip() is not None:
            raise RuntimeError("ZIP corrompido")
        for target, source in inputs.items():
            if hashlib.sha256(bundle.read(zip_path(target))).hexdigest() != digest(ROOT / source):
                raise RuntimeError(f"Arquivo divergente no ZIP: {target}")
    partial.replace(archive)
    write_json(ROOT / f"checkpoint_{label}.json", {
        "zip": archive.name, "sha256": digest(archive), "artefatos": inputs,
        "validacao_namespace_estrutural": True, "integracao_real_validada": integrated,
    })
    print(archive)


if __name__ == "__main__":
    main()
