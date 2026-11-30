"""Integration entry points for a separately reconstructed A3 graph."""

if __package__:
    from .namespace_complementar import NamespaceRestorer
else:
    from namespace_complementar import NamespaceRestorer


def adaptar_arrays_a3(base):
    class A3ComArraysUnificados(base):
        def __init__(self, *args, arrays_unificados, **kwargs):
            self.arrays_unificados = arrays_unificados
            super().__init__(*args, **kwargs)

        def resolver(self, ref):
            if ref not in self.arrays_unificados.configuracao["referencias"]["A3"]:
                return super().resolver(ref)
            if self.registros[ref]["tipo"] != "ndarray":
                raise ValueError(f"Referencia A3 nao corresponde a um ndarray: {ref}")
            value = self.arrays_unificados.resolver("A3", ref)
            if ref in self.objetos and self.objetos[ref] is not value:
                raise ValueError(f"Identidade A3 divergente: {ref}")
            self.objetos[ref] = value
            return value

    return A3ComArraysUnificados


def restaurar_namespace_privado(plan, records, anchors, arrays, a3,
                                previous_cache, additional_functions,
                                cache_class, load_code):
    ns_to_a3 = anchors["mapa_namespace_a3"]
    a3_to_ns = anchors["mapa_a3_namespace"]
    if (not anchors["mapa_definitivo_autorizado"] or len(ns_to_a3) != 2588
            or {target: ref for ref, target in ns_to_a3.items()} != a3_to_ns):
        raise ValueError("Mapa canonico A3/Namespace invalido")
    restorer = NamespaceRestorer(
        plan, records, arrays, a3, previous_cache, additional_functions,
        cache_class, load_code,
    )
    roots = restorer.restore()
    for ref, target in ns_to_a3.items():
        if restorer.objects[ref] is not a3(target):
            raise ValueError(f"Identidade A3/Namespace divergente: {ref}")
    for ref, rule in plan["pre_vinculos"]["cache_anterior"].items():
        canonical = restorer.objects[ref]
        if canonical is not a3(rule["ref"]) or canonical is not previous_cache(ref):
            raise ValueError(f"Identidade tripla divergente: {ref}")
    return roots, restorer.objects
