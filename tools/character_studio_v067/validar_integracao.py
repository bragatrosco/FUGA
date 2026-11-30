"""Validate the private recovery graph in a separate Blender process."""
import importlib.util
import hashlib
import json
import marshal
import math
import sys
from pathlib import Path
from types import CodeType
from array import array

import bpy
import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from integracao_privada import adaptar_arrays_a3, restaurar_namespace_privado
from unified_array_restorer import UnifiedArrayRestorer
from verificar_snapshot import ROOT, SNAPSHOT, digest, write_json


def run(report, checkpoint, test_engine=False, legacy_key=None, panel_functions=None):
    manifest = json.loads((ROOT / "snapshot_sha256.json").read_text(encoding="utf-8"))

    def verify(relative, expected=None):
        path = (SNAPSHOT / relative).resolve()
        name = path.relative_to(SNAPSHOT).as_posix()
        actual = digest(path)
        if actual != manifest[name]["sha256"] or (expected and expected != actual):
            raise RuntimeError(f"Hash divergente: {name}")
        return path

    def find(name, directory=""):
        matches = [key for key in manifest if Path(key).name == name and directory in key]
        if len(matches) != 1:
            raise ValueError(f"Arquivo ausente ou ambiguo: {name}")
        return verify(matches[0])

    def read(name):
        return json.loads(find(name).read_text(encoding="utf-8"))

    def load(name, directory=""):
        path = find(name + ".py", directory)
        spec = importlib.util.spec_from_file_location("fuga_recovery_" + name, path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    bindings = load("canonical_bindings").CanonicalBindings(read("canonical_bindings.json"))
    bindings.criar_escalares()
    adapters = load("canonical_adapters")
    cache_config = read("cache_class_config.json")
    cache_class = load("cache_class_reconstructor").CacheClassReconstructor(
        read("dependencias_seletivas_A54.json"), verify, cache_config["metadados"]
    ).reconstruir()
    operational_type = load("cache_state_restorer", "loader_cache_correction_").CacheStateRestorer
    operational = operational_type(read("estado_cache_A52.json")).reconstruir(cache_class)
    previous_config = read("previous_cache_config.json")
    previous_type = adapters.adaptar_cache_anterior(
        load("previous_cache_restorer").PreviousCacheRestorer
    )
    previous = previous_type(previous_config["objetos"], previous_config["referencia_cache"],
                             cache_class, bindings)
    previous_instance = previous.reconstruir()
    report["caches"] = [len(vars(operational)["_dados"]), len(vars(previous_instance)["_dados"])]
    if report["caches"] != [124, 4] or len(previous.objetos) != 57:
        raise ValueError("Caches com cardinalidade divergente")
    checkpoint("caches")

    context = load("execution_context").ExecutionContext(read("execution_context_extended.json"))
    function_loader = load("function_reconstructor").FunctionReconstructor(
        read("function_registry.json")["funcoes"], context, verify
    )
    report["funcoes"] = function_loader.reconstruir_estruturas()
    if report["funcoes"] != 140:
        raise ValueError("Inventario de funcoes divergente")
    external_config = read("external_bindings.json")
    import addon_utils
    mpfb_name = "bl_ext.blender_org.mpfb"
    mpfb = (sys.modules.get(mpfb_name) if addon_utils.check(mpfb_name)[1]
            else addon_utils.enable(mpfb_name, default_set=True))
    if mpfb is None:
        raise RuntimeError("MPFB indisponivel no perfil isolado")
    for item in external_config["dependencias"].values():
        if item["modo"] in {"MODULO", "IMPORTACAO"}:
            importlib.import_module(item["modulo"])
    external = load("external_resolver").ExternalResolver(external_config, bpy)
    if legacy_key is not None:
        lab = bpy.data.objects["FUGA_Human_Laboratorio_V067"]
        if (legacy_key.name != "FUGA_V067_Visualizacao_Temporaria" or
                lab.data.shape_keys.key_blocks.get(legacy_key.name) != legacy_key):
            raise ValueError("Shape key historica fora do laboratorio")
        external.resolvidos["obj_38"] = legacy_key
    report["obj_38"] = external_config["dependencias"]["obj_38"]
    owner = bpy.data.shape_keys.get(report["obj_38"]["dono"])
    report["obj_38"]["shape_key_historica_presente"] = (
        owner is not None and owner.key_blocks.get(report["obj_38"]["nome_historico"]) is not None
    )
    report["funcoes_bloqueadas"] = [item["nome"] for item in external_config["bloqueios"].values()]
    config_path = ROOT / "config_C4323.json"
    prior = json.loads((ROOT / "validation_C4323_isolada.json").read_text(encoding="utf-8"))
    if not prior["aprovada"] or digest(config_path) != prior["config_sha256"]:
        raise ValueError("Configuracao dos arrays invalida")
    arrays = UnifiedArrayRestorer(json.loads(config_path.read_text(encoding="utf-8")), SNAPSHOT)
    a3_inventory = find("inventario_closures.json")

    def verify_a3(name, expected=None):
        relative = (a3_inventory.parent / name).relative_to(SNAPSHOT)
        return verify(relative, expected)

    a3_type = load("object_deserializer").ObjectDeserializer
    a3_type = load("graph_integration").construir_desserializador_integrado(a3_type)
    a3_type = load("prebound_object_deserializer").construir_desserializador_pre_vinculado(a3_type)
    a3_type = adaptar_arrays_a3(adapters.adaptar_a3(a3_type))
    private_namespace = {}
    records = read("inventario_closures.json")["objetos"]
    namespace_record = records["obj_44"]
    if namespace_record["referencia_externa"] != "bpy.app.driver_namespace":
        raise ValueError("Referencia externa do Namespace inesperada")
    namespace_record["itens"] = []

    class PrivateNamespaceA3(a3_type):
        def criar_pendente(self, ref, tipo):
            if ref == "obj_44" and tipo == "EXTERNO":
                self.objetos[ref] = private_namespace
                return private_namespace
            return super().criar_pendente(ref, tipo)

    a3 = PrivateNamespaceA3(records, external, verify_a3,
                 function_loader.funcoes, {"obj_28491": operational},
                 canonical_bindings=bindings, arrays_unificados=arrays)
    report["objetos_a3"] = len(a3.reconstruir())
    checkpoint("a3")
    binder = load("function_state_binder").FunctionStateBinder(
        read("binding_plan_C3522.json"), context, a3, function_loader.funcoes
    )
    binder.vincular()
    report["celulas_vinculadas"] = len(binder.celulas)
    report["celulas_adiadas"] = list(binder.adiadas)
    report["celulas_protegidas"] = list(binder.protegidas)
    checkpoint("funcoes")
    plan = read("namespace_plan_C4312.json")
    residual_directory = find("namespace_residual_C224221.json").parent.relative_to(SNAPSHOT)

    def load_code(ref, entry):
        code = marshal.loads(verify(residual_directory / entry["arquivo"], entry["sha256"]).read_bytes())
        if type(code) is not CodeType:
            raise ValueError(f"Registro nao contem CodeType: {ref}")
        return code

    roots, objects = restaurar_namespace_privado(
        plan, read("namespace_state_C22421.json")["objetos"], read("unified_anchors_C423.json"),
        arrays, a3.resolver, previous.resolver, function_loader.funcoes.__getitem__, cache_class, load_code,
    )
    if a3.resolver("obj_44") is not private_namespace:
        raise ValueError("Referencia A3 do Namespace privado divergente")
    private_namespace.update(roots)
    for ref, entry in binder.adiadas.items():
        if a3.decodificar(entry["valor"]) is not private_namespace:
            raise ValueError(f"Dependencia adiada imprevista: {ref}")
        context.preencher_celula(ref, private_namespace)
        if context.celulas[ref].cell_contents is not private_namespace:
            raise ValueError(f"Identidade da celula divergente: {ref}")
    report["celulas_vinculadas"] = len(context.celulas_preenchidas)
    report["celulas_namespace_privado"] = len(binder.adiadas)
    report["celulas_adiadas"] = []
    report["globais_vinculadas"] = len(binder.globais)
    report["defaults_vinculados"] = len(binder.defaults)
    report["kwdefaults_vinculados"] = len(binder.kwdefaults)
    if (report["celulas_vinculadas"] != 490 or set(binder.protegidas) != {"cell_4"}
            or a3.pendentes or len(objects) != 57889 or len(roots) != 371):
        raise ValueError("Grafo privado incompleto")
    report.update(objetos_namespace=len(objects), raizes=len(roots), ancoras=2588,
                  identidade_tripla=True)
    checkpoint("namespace")
    if test_engine:
        report["motor_executado"] = True
        checkpoint("teste_funcional")
        saturation_names = (
            "fuga_saturar_progressivamente_v067",
            "fuga_saturar_continuamente_v067",
        )
        entries = read("function_registry.json")["entradas_publicas"]
        results = {}
        for name in saturation_names:
            operation = function_loader.funcoes[entries[name]]
            if operation(0.5, 0) != 0 or operation(-0.5, 1) != -0.5:
                raise ValueError(f"Limites extremos divergentes: {name}")
            outputs = [operation(value, 0.4) for value in (0.0, 0.2, 0.5, 0.8, 1.0)]
            if outputs != sorted(outputs) or outputs[0] != 0 or outputs[-1] > 0.4:
                raise ValueError(f"Saturacao fora dos limites: {name}")
            if not math.isclose(operation(-0.8, 0.4), -outputs[-2], abs_tol=1e-12):
                raise ValueError(f"Simetria divergente: {name}")
            rejected = 0
            for args in ((True, 0.4), (1.1, 0.4), (0.5, -0.1), (float("nan"), 0.4)):
                try:
                    operation(*args)
                except ValueError:
                    rejected += 1
            if rejected != 4:
                raise ValueError(f"Entrada invalida aceita: {name}")
            results[name] = {"amostras": outputs, "entradas_invalidas_rejeitadas": rejected}
        name = "fuga_calcular_assimetria_integrada_v067"
        operation = function_loader.funcoes[entries[name]]
        base = a3.resolver("obj_28417")
        original = base.copy()
        neutral = operation(base)
        if (neutral.get("modo") != "NEUTRO" or not neutral.get("segura")
                or neutral.get("avaliacoes_motor") != 0
                or not np.array_equal(neutral.get("coordenadas"), original)
                or not np.array_equal(base, original)):
            raise ValueError(f"Caminho neutro divergente: {neutral.get('status')} / {neutral.get('modo')}")
        try:
            operation(base[:-1])
        except ValueError as exc:
            if str(exc) != "Topologia invalida":
                raise
        else:
            raise ValueError("Topologia invalida aceita")
        results[name] = {"modo": "NEUTRO", "vertices": len(base), "topologia_invalida_rejeitada": True}
        direct = operation(base, projecao=0.1)
        coordinates = direct.get("coordenadas")
        if (direct.get("modo") != "DIRETO" or not direct.get("segura")
                or direct.get("avaliacoes_motor") != 1
                or not isinstance(coordinates, np.ndarray) or coordinates.shape != base.shape
                or not np.isfinite(coordinates).all() or np.array_equal(coordinates, original)
                or not np.array_equal(base, original)):
            raise ValueError(f"Caminho direto divergente: {direct.get('status')} / {direct.get('modo')}")
        results[name]["direto"] = {
            "projecao": 0.1,
            "avaliacoes_motor": 1,
            "vertices_alterados_em_memoria": int(np.count_nonzero(np.any(coordinates != original, axis=1))),
        }
        samples = {"0.0": original, "0.1": coordinates}
        for value in (-0.2, -0.1, 0.2):
            sample = operation(base, projecao=value)
            result = sample.get("coordenadas")
            if (sample.get("modo") != "DIRETO" or not sample.get("segura")
                    or not isinstance(result, np.ndarray) or result.shape != original.shape
                    or not np.isfinite(result).all() or np.array_equal(result, original)):
                raise ValueError(f"Amostra de projecao invalida: {value}")
            samples[str(value)] = result
        active = np.logical_or.reduce([np.any(sample != original, axis=1) for sample in samples.values()])
        report["previa_visual"] = {
            "base": original[active].tolist(),
            "amostras": {value: sample[active].tolist() for value, sample in sorted(
                samples.items(), key=lambda item: float(item[0]))},
        }
        if [len(vars(cache)["_dados"]) for cache in (operational, previous_instance)] != [124, 4]:
            raise ValueError("Cardinalidade dos caches privados mudou")
        report["testes_funcionais"] = results
    runtime = (function_loader.funcoes["obj_28495"], a3.resolver("obj_28417"),
               a3.resolver("obj_2"), a3.resolver("obj_4"))
    if legacy_key is None:
        return runtime
    context.preencher_celula("cell_4", legacy_key)
    private_namespace["FUGA_V067_VISUALIZACAO"]["ativo"] = True
    report["celulas_vinculadas"] = len(context.celulas_preenchidas)
    report["celulas_protegidas"] = []
    report["funcoes_bloqueadas"] = []
    if panel_functions is not None:
        from contextlib import contextmanager
        reference = bpy.data.objects["Human"]
        lab = bpy.data.objects["FUGA_Human_Laboratorio_V067"]
        cells = {}
        for fn in function_loader.funcoes.values():
            for name, cell in zip(fn.__code__.co_freevars, fn.__closure__ or ()):
                if name not in ("lab", "human"):
                    continue
                try:
                    original = cell.cell_contents
                except ValueError:
                    continue
                if isinstance(original, bpy.types.Object) and original == (lab if name == "lab" else reference):
                    cells[id(cell)] = (name, cell, original)

        @contextmanager
        def selected_target(target):
            comparison = lab if target == reference else reference
            try:
                for name, cell, _ in cells.values():
                    cell.cell_contents = target if name == "lab" else comparison
                yield
            finally:
                for _, cell, original in cells.values():
                    cell.cell_contents = original

        from transferir_anatomia import transfer

        def scoped(ref, asymmetry=False):
            engine = function_loader.funcoes[ref]

            def direct(target, **values):
                with selected_target(target):
                    return engine(**values)

            def apply(target, **values):
                if target == lab:
                    return direct(target, **values)
                return transfer(target, lab, direct, values, asymmetry)

            return apply

        panel_functions.update(anatomia=scoped("obj_27104"), assimetria=scoped("obj_28518", asymmetry=True))
    return (*runtime, function_loader.funcoes["obj_1"], function_loader.funcoes["obj_45"])


if __name__ == "__main__":
    if not bpy.app.background or Path(bpy.data.filepath).resolve() != ROOT / "FUGA_V067_RECUPERACAO_20261129.blend":
        raise RuntimeError("Use apenas o processo separado do Blender com a copia de recuperacao")
    report = {"aprovada": False, "motor_executado": False}
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    report_path = ROOT / ("validation_motor_isolado.json" if "--motor-isolado" in args
                          else "validation_integracao_privada.json")

    def scene_state():
        lab = bpy.data.objects["FUGA_Human_Laboratorio_V067"]
        geometry = hashlib.sha256()

        def feed(points):
            coords = array("f", [0.0]) * (3 * len(points))
            points.foreach_get("co", coords)
            geometry.update(coords)

        feed(lab.data.vertices)
        keys = lab.data.shape_keys.key_blocks
        for key in keys:
            feed(key.data)
        return (
            geometry.hexdigest(),
            tuple((key.name, key.value) for key in keys),
            {name: id(value) for name, value in bpy.app.driver_namespace.items()},
        )

    def checkpoint(stage):
        report["etapa"] = stage
        write_json(report_path, report)
        print(f"FUGA: {stage}", flush=True)

    try:
        checkpoint("inicio")
        before = scene_state()
        run(report, checkpoint, test_engine="--motor-isolado" in args)
        if before != scene_state():
            raise RuntimeError("Estado da cena isolada alterado")
        report["cena_preservada"] = True
        report["aprovada"] = True
        checkpoint("concluida")
    except Exception as exc:
        report["erro"] = repr(exc)
        write_json(report_path, report)
        raise
