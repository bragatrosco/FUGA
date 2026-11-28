exec("""
def construir_motor_assimetria_integrado_v067():

    import bpy
    import numpy as np
    import time
    from collections import Counter

    inicio = time.perf_counter()
    ns = bpy.app.driver_namespace

    assert ns["FUGA_V067_CACHE_OPERACIONAL"]["aprovado"]
    assert ns["FUGA_V067_CONVERSOR_ASSIMETRIA"]["aprovado"]

    converter = ns[
        "fuga_converter_assimetria_v067"
    ]

    calcular = ns[
        "fuga_calcular_isovolumetrico_v067"
    ]

    avaliar_cache = ns[
        "fuga_avaliar_cache_operacional_v067"
    ]

    medir = ns[
        "fuga_medir_volume_unilateral_v067"
    ]

    validar = ns[
        "fuga_validar_anatomia_mamaria_v067"
    ]

    cache = ns["fuga_cache_gerenciado_v067"]

    referencias = ns[
        "FUGA_V067_VALIDACAO_MULTIANATOMICA_COMPENSACAO"
    ]["referencias"]

    combinacoes = ns[
        "FUGA_V067_COMBINACOES_ADAPTADAS"
    ]["resultados"]

    migracao = ns["FUGA_V067_MIGRACAO_CACHE"]

    uni = ns["FUGA_V067_MASCARAS_UNILATERAIS"]
    permitido = uni["permitido"].copy()
    protegido = uni["protegido"].copy()

    lab = bpy.data.objects["FUGA_Human_Laboratorio_V067"]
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

    def bloquear(base,status,c,n=0):

        return {
            "coordenadas":base.copy(),
            "aprovada":False,
            "segura":False,
            "bloqueada":True,
            "aplicacao_autorizada":False,
            "modo":"BLOQUEADO",
            "status":status,
            "controles":c,
            "parametros_aplicados":{},
            "avaliacoes_motor":n
        }

    def motor(base,**controles):

        base = np.array(
            base,dtype=np.float64,
            order="C",copy=True
        )

        if base.shape!=(19158,3):
            raise ValueError("Topologia invalida")

        if not np.isfinite(base).all():
            raise ValueError("Geometria invalida")

        c = converter(**controles)

        p = c["prioritarios"]
        v = c["direcao_vertical"]
        t = c["amplitude_vertical"]

        if c["neutra"]:

            diagnostico = validar(base)

            if diagnostico["status"]!="VALIDADA":

                return bloquear(
                    base,"BASE_INVALIDA",c
                )

            r = {
                "coordenadas":base.copy(),
                "aprovada":True,
                "status":"VALIDADA",
                "parametros_aplicados":
                    dict(c["parametros"]),
                "diagnostico":diagnostico,
                "avaliacoes_motor":0
            }

            modo = "NEUTRO"

        elif not v:

            r = calcular(base,**p)

            r = dict(r)

            r["parametros_aplicados"] = dict(p)
            r["avaliacoes_motor"] = 1

            modo = "DIRETO"

        else:

            r = avaliar_cache(base,p,v,t)

            if not r.get(
                "aplicacao_autorizada",False
            ):

                return bloquear(
                    base,r["status"],c,
                    r.get("avaliacoes_motor",0)
                )

            modo = "CALIBRADO"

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
        )

        n = r["avaliacoes_motor"]

        if not segura:

            return bloquear(
                base,"GEOMETRIA_INVALIDA",c,n
            )

        if modo!="NEUTRO":

            if np.abs(r["aplicado_mm"]).max()>10:

                return bloquear(
                    base,"COMPENSACAO_EXCESSIVA",c,n
                )

        aplicados = r["parametros_aplicados"]

        erro_prioritario = max(
            (
                abs(aplicados.get(k,0.0)-x)
                for k,x in p.items()
            ),
            default=0.0
        )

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

        residual_global = abs(
            volume["global_cm3"]
        )

        if (
            residual>0.001
            or residual_global>0.002
            or erro_prioritario>1e-12
        ):

            return bloquear(
                base,"VALIDACAO_INDEPENDENTE_FALHOU",
                c,n
            )

        efetivos = {
            "volume":aplicados.get(
                "assimetria_volume",0.0
            )
        }

        for nome in (
            "projecao","largura",
            "caimento","posicao"
        ):

            efetivos[nome] = (
                aplicados.get(nome+"_p",0.0)
                -aplicados.get(nome+"_n",0.0)
            )/2.0

        r = dict(r)

        r.update({
            "modo":modo,
            "segura":True,
            "bloqueada":False,
            "aplicacao_autorizada":True,
            "controles":c,
            "controles_aplicados":efetivos,
            "residual_independente_cm3":residual,
            "residual_global_cm3":residual_global,
            "erro_prioritario":erro_prioritario
        })

        return r

    print("="*60)
    print("FUGA V0.6.7 - MOTOR INTEGRADO DE ASSIMETRIA")
    print("="*60)

    totais = Counter()
    resultados = {}

    max_residual = 0.0
    max_global = 0.0
    max_erro = 0.0

    def distancia(a,b):

        return float(
            np.linalg.norm(a-b,axis=1).max()*1000
        )

    def verificar(nome,base,controles,modo):

        nonlocal max_residual,max_global,max_erro

        inicio_local = time.perf_counter()

        r = motor(base,**controles)

        tempo = time.perf_counter()-inicio_local

        ok = (
            r["segura"]
            and r["aplicacao_autorizada"]
            and r["modo"]==modo
        )

        if modo=="NEUTRO":

            ok = ok and np.array_equal(
                r["coordenadas"],base
            )

        totais[modo] += 1
        totais[modo+"_OK"] += int(ok)

        if r["segura"]:

            max_residual = max(
                max_residual,
                r["residual_independente_cm3"]
            )

            max_global = max(
                max_global,
                r["residual_global_cm3"]
            )

            max_erro = max(
                max_erro,
                r["erro_prioritario"]
            )

        resultados[nome] = {
            "aprovada":ok,
            "modo":r["modo"],
            "status":r["status"],
            "tempo_s":tempo,
            "controles":controles
        }

        print(
            nome,
            "| Modo:",r["modo"],
            "| Status:",r["status"],
            "| Tempo:",round(tempo,3),
            "| OK:",ok
        )

        return r,ok

    print("TESTES NEUTROS")
    print("-"*60)

    nomes = [
        "MPFB_FIRMEZA_REDUZIDA_DISTRIBUICAO_INFERIOR",
        "MPFB_COMBINACAO_03"
    ]

    for nome in nomes:

        base = referencias[nome]

        verificar(
            (nome,"NEUTRO"),
            base,{},"NEUTRO"
        )

        verificar(
            (nome,"INTENSIDADE_ZERO"),
            base,
            {
                "volume":0.5,
                "caimento":1.0,
                "intensidade":0.0
            },
            "NEUTRO"
        )

    print("="*60)
    print("TESTES PRIORITARIOS DIRETOS")
    print("="*60)

    for nome in nomes:

        base = referencias[nome]

        for controle in (
            "volume","projecao","largura"
        ):

            for sinal in (-0.25,0.25):

                verificar(
                    (nome,controle,sinal),
                    base,
                    {controle:sinal},
                    "DIRETO"
                )

    print("="*60)
    print("TESTES COM CACHE MIGRADO")
    print("="*60)

    equivalencias = 0
    max_equivalencia = 0.0

    for identificador in migracao["resultados"]:

        nome,sinal,config = identificador

        base = referencias[nome]

        p = combinacoes[
            identificador
        ]["solicitados"]

        for t in (0.25,0.5,1.0):

            controles = {
                "volume":p.get(
                    "assimetria_volume",0.0
                ),
                "projecao":p.get("projecao_p",0.0),
                "largura":p.get("largura_p",0.0),
                "caimento":p.get("caimento_p",0.0)*t,
                "posicao":p.get("posicao_p",0.0)*t
            }

            r,ok = verificar(
                (identificador,t),
                base,controles,"CALIBRADO"
            )

            c = converter(**controles)

            referencia = avaliar_cache(
                base,
                c["prioritarios"],
                c["direcao_vertical"],
                c["amplitude_vertical"]
            )

            erro = distancia(
                r["coordenadas"],
                referencia["coordenadas"]
            )

            equivalente = (
                ok
                and referencia["segura"]
                and np.array_equal(
                    r["coordenadas"],
                    referencia["coordenadas"]
                )
            )

            equivalencias += int(equivalente)

            max_equivalencia = max(
                max_equivalencia,erro
            )

    print("="*60)
    print("TESTES DE BLOQUEIO")
    print("="*60)

    base = referencias["MPFB_COMBINACAO_03"]

    bloqueios = 0

    for controles in (
        {
            "volume":0.123456789,
            "caimento":0.5
        },
        {
            "projecao":0.123456789,
            "posicao":0.75
        }
    ):

        r = motor(base,**controles)

        ok = (
            r["bloqueada"]
            and not r["aplicacao_autorizada"]
            and r["status"]=="CALIBRACAO_AUSENTE"
            and r["avaliacoes_motor"]==0
            and np.array_equal(
                r["coordenadas"],base
            )
        )

        bloqueios += int(ok)

        print(
            r["status"],
            "| Bloqueio seguro:",ok
        )

    print("="*60)
    print("ENTRADAS INVALIDAS")
    print("="*60)

    invalidos = [
        {"volume":1.1},
        {"caimento":float("nan")},
        {"posicao":True},
        {"intensidade":-0.1},
        {"desconhecido":0.5}
    ]

    rejeitados = 0

    for controles in invalidos:

        try:

            motor(base,**controles)

        except (ValueError,TypeError):

            rejeitados += 1

    assert assinatura(lab)==antes
    assert assinatura(human)==antes_human

    estatisticas = cache.estatisticas()

    aprovado = (
        totais["NEUTRO_OK"]==4
        and totais["DIRETO_OK"]==12
        and totais["CALIBRADO_OK"]==12
        and equivalencias==12
        and max_equivalencia==0
        and bloqueios==2
        and rejeitados==5
        and max_erro<=1e-12
        and estatisticas["entradas"]==4
    )

    ns["FUGA_V067_MOTOR_ASSIMETRIA_INTEGRADO"] = {
        "concluido":True,
        "aprovado":aprovado,
        "totais":dict(totais),
        "resultados":resultados,
        "equivalencias":equivalencias,
        "max_equivalencia_mm":max_equivalencia,
        "bloqueios_seguros":bloqueios,
        "invalidos_rejeitados":rejeitados,
        "max_residual_cm3":max_residual,
        "max_residual_global_cm3":max_global,
        "max_erro_prioritario":max_erro,
        "calibracao_sob_demanda":False,
        "continuidade_global_validada":False,
        "aplicacao_transacional":False,
        "integrado_addon":False
    }

    if aprovado:

        ns[
            "fuga_calcular_assimetria_integrada_v067"
        ] = motor

    print("="*60)
    print("RESULTADO GLOBAL")
    print("="*60)

    print("Neutros:",
        totais["NEUTRO_OK"],"/ 4")

    print("Diretos:",
        totais["DIRETO_OK"],"/ 12")

    print("Calibrados:",
        totais["CALIBRADO_OK"],"/ 12")

    print("Equivalencias exatas:",
        equivalencias,"/ 12")

    print("Bloqueios seguros:",
        bloqueios,"/ 2")

    print("Invalidos rejeitados:",
        rejeitados,"/ 5")

    print("Erro geometrico (mm):",max_equivalencia)
    print("Erro prioritario:",max_erro)
    print("Residual lateral (cm3):",max_residual)
    print("Residual global (cm3):",max_global)

    print("Entradas no cache:",estatisticas["entradas"])
    print("Novas calibracoes: 0")
    print("Motores anteriores: PRESERVADOS")

    print("Shape keys preservadas:",
        len(lab.data.shape_keys.key_blocks))

    print("Geometria modificada: NAO")
    print("Arquivos modificados: NAO")

    print("Tempo total (s):",round(
        time.perf_counter()-inicio,3
    ))

    print("MOTOR INTEGRADO DE ASSIMETRIA:",
        "OK" if aprovado else "REVISAR")

    print("="*60)

construir_motor_assimetria_integrado_v067()
""")
