"""Build a private namespace from the consolidated V0.6.7 plan."""

import struct

import numpy as np


class NamespaceRestorer:
    def __init__(self, plan, records, arrays, a3, previous_cache,
                 additional_functions, cache_class, load_code):
        if not plan["aprovada"] or plan["plano"].keys() != records.keys():
            raise ValueError("Plano de Namespace invalido")
        self.plan = plan
        self.records = records
        self.arrays = arrays
        self.external = {
            "REUTILIZAR_A3": a3,
            "REUTILIZAR_CACHE_ANTERIOR": previous_cache,
            "REUTILIZAR_FUNCAO_ADICIONAL": additional_functions,
        }
        self.cache_class = cache_class
        self.load_code = load_code
        self.objects = {}
        self.resolving = set()

    def decode(self, value):
        if "ref" in value:
            return self.resolve(value["ref"])
        if value["tipo"] == "float":
            return struct.unpack(">d", bytes.fromhex(value["bits"]))[0]
        result = value["valor"]
        if type(result).__name__ != value["tipo"]:
            raise ValueError("Tipo primitivo divergente")
        return result

    def resolve(self, ref):
        if ref in self.objects:
            return self.objects[ref]
        if ref in self.resolving:
            raise ValueError(f"Ciclo sem container mutavel: {ref}")
        self.resolving.add(ref)
        try:
            value = self.build(ref)
            self.objects[ref] = value
            return value
        finally:
            self.resolving.remove(ref)

    def build(self, ref):
        entry = self.plan["plano"][ref]
        record = self.records[ref]
        mode = entry["modo"]
        if mode in self.external:
            value = self.external[mode](entry["destino"])
            if mode == "REUTILIZAR_A3" and entry.get("memoria"):
                if value is not self.arrays.resolver("NS", ref):
                    raise ValueError(f"Array A3/Namespace com identidades distintas: {ref}")
            return value
        if mode in {"NDARRAY_ORIGINAL", "NDARRAY_RESIDUAL"}:
            return self.arrays.resolver("NS", ref)
        if mode == "RECONSTRUIR_CONTAINER" and entry["tipo"] == "tuple":
            return tuple(self.decode(value) for value in record["itens"])
        if mode == "NUMPY_SCALAR":
            dtype = np.dtype(record["dtype"])
            raw = bytes.fromhex(record["bits"])
            if dtype.hasobject or len(raw) != dtype.itemsize:
                raise ValueError(f"Escalar invalido: {ref}")
            return np.frombuffer(raw, dtype=dtype, count=1)[0]
        if mode == "CODETYPE":
            return self.load_code(ref, entry)
        if mode == "REUTILIZAR_CLASSE_CACHE":
            return self.cache_class
        raise ValueError(f"Modo nao suportado: {ref} {mode}")

    def restore(self):
        if self.objects:
            raise RuntimeError("Use uma nova instancia para cada reconstrucao")
        plan = self.plan["plano"]
        mutable = {}
        for ref, entry in plan.items():
            if entry["modo"] == "RECONSTRUIR_MAPPING":
                mutable[ref] = {}
            elif entry["modo"] == "RECONSTRUIR_CONTAINER":
                if entry["tipo"] == "list":
                    mutable[ref] = []
                elif entry["tipo"] == "set":
                    mutable[ref] = set()
        self.objects.update(mutable)
        try:
            for ref in plan:
                self.resolve(ref)
            for ref, container in mutable.items():
                record = self.records[ref]
                items = record["itens"]
                if isinstance(container, dict):
                    container.update((self.decode(item["chave"]), self.decode(item["valor"]))
                                     for item in items)
                elif isinstance(container, list):
                    container.extend(map(self.decode, items))
                else:
                    container.update(map(self.decode, items))
                if len(container) != record["quantidade"]:
                    raise ValueError(f"Cardinalidade divergente: {ref}")
            return {name: self.resolve(entry["ref"])
                    for name, entry in self.plan["raizes"].items()}
        except BaseException:
            self.objects.clear()
            raise
