exec("""
def construir_calibrador_demanda_v067():

    import bpy
    import numpy as np
    import time
    from collections import Counter

    inicio = time.perf_counter()
    ns = bpy.app.driver_namespace

    assert ns[
        "FUGA_V067_MOTOR_ASSIMETRIA_INTEGRADO"
    ]["aprovado"]

    cache = ns["fuga_cache_gerenciado_v067"]

    converter = ns[
        "fuga_converter_assimetria_v067"
    ]

    calcular = ns[
        "fuga_calcular_isovolumetrico_v067"
    ]

    motor = ns[
        "fuga_calcular_assimetria_integrada_v067"
    ]

    medir = ns[
        "fuga_medir_volume_unilateral_v067"
    ]

    validar = ns[
        "fuga_validar_anatomia_mamaria_v067"
    ]

    referencias = ns[
        "FUGA_V067_VALIDACAO_MULTIANATOMICA_COMPENSACAO"
    ]["referencias"]

    uni = ns["FUGA_V067_MASCARAS_UNILATERAIS"]

    permitido = uni["permitido"].copy()
    protegido = uni["protegido"].copy()

    lab = bpy.data.objects[
        "FUGA_Human_Laboratorio_V067"
    ]

    human = bpy.data.objects["Human"]

    def assinatura(obj):

        return (
            len(obj.data.vertices),
            len(obj.data.polygons),
            tuple(
                (k.name,k.value,k.mute)
                for k in obj.data.shape_keys.key_blocks
            )
        )

    antes = assinatura(lab)
    antes_human = assinatura(human)

    versao = "V067_ISOVOLUMETRICO_01"

    def calibrar(
        base,
        autorizar=False,
        **controles
    ):

        if not isinstance(autorizar,bool):
            raise ValueError("Autorizacao invalida")

        base = np.array(
            base,dtype=np.float64,
            order="C",copy=True
        )

        c = converter(**controles)

        p = c["prioritarios"]
        v = c["direcao_vertical"]

        chave = cache.chave(base,p,v)

        def resposta(
            status,aprovada=False,
            avaliacoes=0,limite=None
        ):

            return {
                "status":status,
                "aprovada":aprovada,
                "avaliacoes":avaliacoes,
                "limite":limite
            }

        if cache.estatisticas()["versao"]!=versao:

            return resposta(
                "VERSAO_INCOMPATIVEL"
            )

        if not v:

            return resposta(
                "CALIBRACAO_DESNECESSARIA",
                True,0,1.0
            )

        existente = cache.obter(chave)

        if existente is not None:

            return resposta(
                "CACHE_REUTILIZADO",
                True,0,
                existente["limite"]
            )

        if not autorizar:

            return resposta(
                "AUTORIZACAO_NECESSARIA"
            )

        if validar(base)["status"]!="VALIDADA":

            return resposta("BASE_INVALIDA")

        avaliacoes = 0

        def testar(t):

            nonlocal avaliacoes

            parametros = dict(p)

            parametros.update({
                k:x*t for k,x in v.items()
            })

            avaliacoes += 1

            r = calcular(base,**parametros)

            final = r["coordenadas"]

            segura = (
                r["aprovada"]
                and r["status"]=="VALIDADA"
                and final.shape==base.shape
                and np.isfinite(final).all()
                and np.array_equal(
                    final[~permitido],
                    base[~permitido]
                )
                and np.array_equal(
                    final[protegido],
                    base[protegido]
                )
                and np.isfinite(
                    r["aplicado_mm"]
                ).all()
                and np.abs(
                    r["aplicado_mm"]
                ).max()<=10
            )

            if not segura:
                return False

            volume = medir(base,final)

            residual = max(
                abs(
                    volume["negativo_cm3"]
                    -c["volume_alvo_n_cm3"]
                ),
                abs(
                    volume["positivo_cm3"]
                    -c["volume_alvo_p_cm3"]
                )
            )

            return (
                residual<=0.001
                and abs(
                    volume["global_cm3"]
                )<=0.002
            )

        if not testar(0.0):

            return resposta(
                "ANCORA_INVALIDA",
                False,avaliacoes
            )

        inferior = 0.0
        superior = None

        for i in range(1,21):

            t = i/20.0

            if testar(t):

                inferior = t

            else:

                superior = t
                break

        if superior is None:

            limite = 1.0

        else:

            for i in range(5):

                meio = (
                    inferior+superior
                )/2.0

                if testar(meio):

                    inferior = meio

                else:

                    superior = meio

            limite = max(
                0.0,inferior-0.025
            )

        if limite<=0:

            return resposta(
                "SEM_AMPLITUDE_SEGURA",
                False,avaliacoes
            )

        if not testar(limite):

            return resposta(
                "LIMITE_INVALIDO",
                False,avaliacoes
            )

        registro = {
            "aprovada":True,
            "status":"CALIBRADA",
            "limite":limite,
            "ultimo_seguro":inferior,
            "primeiro_inseguro":superior,
            "margem":0.025,
            "avaliacoes":avaliacoes,
            "origem":"SOB_DEMANDA_LRU"
        }

        cache.armazenar(chave,registro)

        return resposta(
            "NOVA_CALIBRACAO",
            True,avaliacoes,limite
        )

    print("="*60)
    print("FUGA V0.6.7 - CALIBRACAO SOB DEMANDA")
    print("="*60)

    totais = Counter()
    resultados = {}

    estatisticas_antes = cache.estatisticas()

    casos = [
        (
            "MPFB_FIRMEZA_REDUZIDA_DISTRIBUICAO_INFERIOR",
            {
                "volume":0.15,
                "projecao":0.2,
                "caimento":0.6,
                "posicao":-0.3
            }
        ),
        (
            "MPFB_COMBINACAO_03",
            {
                "volume":-0.15,
                "largura":0.2,
                "caimento":-0.8,
                "posicao":0.8
            }
        )
    ]

    for nome,controles in casos:

        base = referencias[nome]

        print("-"*60)
        print("Referencia:",nome)
        print("Controles:",controles)

        sem_autorizacao = calibrar(
            base,**controles
        )

        bloqueio_ok = (
            sem_autorizacao["status"]
            =="AUTORIZACAO_NECESSARIA"
            and sem_autorizacao["avaliacoes"]==0
        )

        totais["BLOQUEIOS"] += int(bloqueio_ok)

        print("Autorizacao exigida:",bloqueio_ok)

        inicio_local = time.perf_counter()

        nova = calibrar(
            base,autorizar=True,
            **controles
        )

        tempo = time.perf_counter()-inicio_local

        nova_ok = (
            nova["aprovada"]
            and nova["status"]=="NOVA_CALIBRACAO"
            and nova["avaliacoes"]>0
        )

        totais["CALIBRACOES"] += int(nova_ok)
        totais["AVALIACOES"] += nova["avaliacoes"]

        print("Status:",nova["status"])
        print("Limite:",nova["limite"])
        print("Avaliacoes:",nova["avaliacoes"])
        print("Tempo calibracao (s):",round(tempo,3))

        repetida = calibrar(
            base,**controles
        )

        reuso_ok = (
            repetida["aprovada"]
            and repetida["status"]=="CACHE_REUTILIZADO"
            and repetida["avaliacoes"]==0
            and repetida["limite"]==nova["limite"]
        )

        totais["REUTILIZACOES"] += int(reuso_ok)

        print("Reutilizacao exata:",reuso_ok)

        r = motor(base,**controles)

        motor_ok = (
            r["segura"]
            and r["aplicacao_autorizada"]
            and r["modo"]=="CALIBRADO"
        )

        totais["MOTOR"] += int(motor_ok)

        print("Motor integrado:",r["status"])
        print("Geometria autorizada:",motor_ok)

        repeticao_ok = False

        if motor_ok:

            r2 = motor(base,**controles)

            repeticao_ok = (
                r2["segura"]
                and np.array_equal(
                    r["coordenadas"],
                    r2["coordenadas"]
                )
            )

        totais["REPETICOES"] += int(repeticao_ok)

        print("Repeticao geometrica:",repeticao_ok)

        resultados[nome] = {
            "calibracao":nova,
            "controles":dict(controles),
            "bloqueio_ok":bloqueio_ok,
            "reuso_ok":reuso_ok,
            "motor_ok":motor_ok,
            "repeticao_ok":repeticao_ok,
            "tempo_s":tempo
        }

    print("="*60)
    print("CALIBRACAO DESNECESSARIA")
    print("="*60)

    base = referencias["MPFB_COMBINACAO_03"]

    desnecessaria = calibrar(
        base,volume=0.25
    )

    desnecessaria_ok = (
        desnecessaria["aprovada"]
        and desnecessaria["status"]
        =="CALIBRACAO_DESNECESSARIA"
        and desnecessaria["avaliacoes"]==0
    )

    print("Controle prioritario:",desnecessaria_ok)

    estatisticas = cache.estatisticas()

    assert assinatura(lab)==antes
    assert assinatura(human)==antes_human

    aprovado = (
        totais["BLOQUEIOS"]==2
        and totais["CALIBRACOES"]==2
        and totais["REUTILIZACOES"]==2
        and totais["MOTOR"]==2
        and totais["REPETICOES"]==2
        and desnecessaria_ok
        and estatisticas["entradas"]
            ==estatisticas_antes["entradas"]+2
        and estatisticas["descartes"]
            ==estatisticas_antes["descartes"]
    )

    ns["FUGA_V067_CALIBRACAO_DEMANDA"] = {
        "concluido":True,
        "aprovado":aprovado,
        "resultados":resultados,
        "totais":dict(totais),
        "estatisticas":estatisticas,
        "desnecessaria_ok":desnecessaria_ok,
        "continuidade_global_validada":False,
        "integrado_addon":False
    }

    if aprovado:

        ns[
            "fuga_calibrar_sob_demanda_v067"
        ] = calibrar

        ns[
            "FUGA_V067_MOTOR_ASSIMETRIA_INTEGRADO"
        ]["calibracao_sob_demanda"] = True

    print("="*60)
    print("RESULTADO GLOBAL")
    print("="*60)

    print("Bloqueios preventivos:",
        totais["BLOQUEIOS"],"/ 2")

    print("Novas calibracoes:",
        totais["CALIBRACOES"],"/ 2")

    print("Reutilizacoes:",
        totais["REUTILIZACOES"],"/ 2")

    print("Motor integrado:",
        totais["MOTOR"],"/ 2")

    print("Repeticoes exatas:",
        totais["REPETICOES"],"/ 2")

    print("Calibracao desnecessaria:",
        desnecessaria_ok)

    print("Avaliacoes de calibracao:",
        totais["AVALIACOES"])

    print("Entradas anteriores:",
        estatisticas_antes["entradas"])

    print("Entradas atuais:",
        estatisticas["entradas"])

    print("Capacidade:",
        estatisticas["capacidade"])

    print("Descartes adicionais:",
        estatisticas["descartes"]
        -estatisticas_antes["descartes"])

    print("Cache experimental: PRESERVADO")
    print("Shape keys preservadas:",
        len(lab.data.shape_keys.key_blocks))

    print("Geometria modificada: NAO")
    print("Arquivos modificados: NAO")

    print("Tempo total (s):",round(
        time.perf_counter()-inicio,3
    ))

    print("CALIBRACAO SOB DEMANDA:",
        "OK" if aprovado else "REVISAR")

    print("="*60)

construir_calibrador_demanda_v067()
""")
