import math
from statistics import median

import unreal


def distribuir_dentes(nome_disco="Cylinder", aplicar=False):
    editor = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    selecao = editor.get_selected_level_actors()
    discos = [ator for ator in selecao if ator.get_actor_label() == nome_disco]
    if len(discos) != 1 or len(selecao) < 4:
        raise RuntimeError("Selecione um disco com o nome indicado e pelo menos tres dentes.")
    if not all(isinstance(ator, unreal.StaticMeshActor) for ator in selecao):
        raise RuntimeError("A selecao deve conter apenas o disco e os dentes, como malhas estaticas.")

    disco = discos[0]
    centro = disco.get_actor_location()
    # O Cylinder padrao tem o eixo de simetria no Z local.
    x = disco.get_actor_forward_vector()
    y = disco.get_actor_right_vector()
    z = disco.get_actor_up_vector()
    dentes = []
    for ator in selecao:
        if ator == disco:
            continue
        posicao = ator.get_actor_location()
        delta = posicao - centro
        u = sum((delta.x * x.x, delta.y * x.y, delta.z * x.z))
        v = sum((delta.x * y.x, delta.y * y.y, delta.z * y.z))
        altura = sum((delta.x * z.x, delta.y * z.y, delta.z * z.z))
        dentes.append((math.atan2(v, u), math.hypot(u, v), altura, ator, posicao))

    dentes.sort(key=lambda dente: dente[0])
    raio = median(dente[1] for dente in dentes)
    altura = median(dente[2] for dente in dentes)
    if raio <= 0 or any(abs(dente[1] - raio) > 0.25 * raio for dente in dentes):
        raise RuntimeError("Ha atores muito fora do anel. Confira a selecao e o centro do disco.")

    passo = math.tau / len(dentes)
    fase = dentes[0][0]
    unreal.log(f"FUGA: {len(dentes)} dentes em {nome_disco}, passo {math.degrees(passo):.3f} graus, raio {raio:.2f} cm.")
    if not aplicar:
        return

    movidos = []
    with unreal.ScopedEditorTransaction("Distribuir dentes da engrenagem"):
        try:
            for indice, (_, _, _, ator, anterior) in enumerate(dentes):
                angulo = fase + indice * passo
                destino = centro + x * (raio * math.cos(angulo)) + y * (raio * math.sin(angulo)) + z * altura
                movidos.append((ator, anterior))
                if not ator.set_actor_location(destino, False, True):
                    if (ator.get_actor_location() - destino).length() > 0.01:
                        raise RuntimeError(f"Falha ao mover {ator.get_actor_label()}.")
        except Exception:
            for ator, anterior in reversed(movidos):
                ator.set_actor_location(anterior, False, True)
            raise
    unreal.log("FUGA: distribuicao aplicada.")


if __name__ == "__main__":
    distribuir_dentes()
