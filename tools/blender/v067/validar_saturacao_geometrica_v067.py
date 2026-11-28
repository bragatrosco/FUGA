exec("""
def validar_saturacao_geometrica_v067():

    import bpy
    import numpy as np
    import time
    from collections import Counter

    inicio = time.perf_counter()
    ns = bpy.app.driver_namespace

    assert ns["FUGA_V067_SATURACAO_CONTINUA"]["aprovado"]

    antiga = ns["fuga_saturar_progressivamente_v067"]
    nova = ns["fuga_saturar_continuamente_v067"]

    calcular = ns["fuga_calcular_isovolumetrico_v067"]
    converter = ns["fuga_converter_assimetria_v067"]
    medir = ns["fuga_medir_volume_unilateral_v067"]

    cache = ns["fuga_cache_gerenciado_v067"]

    refs = ns[
        "FUGA_V067_VALIDACAO_MULTIANATOMICA_COMPENSACAO"
    ]["referencias"]

    combinacoes = ns[
        "FUGA_V067_COMBINACOES_ADAPTADAS"
    ]["resultados"]

    migracao = ns["FUGA_V067_MIGRACAO_CACHE"]
    demanda = ns["FUGA_V067_CALIBRACAO_DEMANDA"]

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

    antes_lab = assinatura(lab)
    antes_human = assinatura(human)
    antes_cache = cache.estatisticas()

    casos = []

    for identificador in migracao["resultados"]:

        nome,sinal,config = identificador

        p = combinacoes[identificador]["solicitados"]

        controles = {
            "volume":p.get("assimetria_volume",0.0),
            "projecao":p.get("projecao_p",0.0),
            "largura":p.get("largura_p",0.0),
            "caimento":p.get("caimento_p",0.0),
            "posicao":p.get("posicao_p",0.0)
        }

        casos.append((
            nome,
            "MIGRADA_"+str(sinal),
            controles
        ))

    for nome,dados in demanda["resultados"].items():

        casos.append((
            nome,
            "SOB_DEMANDA",
            dados["controles"]
        ))

    def distancia(a,b):

        return float(
            np.linalg.norm(
                a-b,axis=1
            ).max()*1000
        )

    def avaliar(base,p,v,t,limite,funcao):

        aplicado = funcao(t,limite)

        parametros = dict(p)

        parametros.update({
            k:x*aplicado
            for k,x in v.items()
        })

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

        residual = float("inf")
        residual_global = float("inf")

        if segura:

            volume = medir(base,final)

            alvo = 50.0*p.get(
                "assimetria_volume",0.0
            )

            residual = max(
                abs(volume["negativo_cm3"]+alvo),
                abs(volume["positivo_cm3"]-alvo)
            )

            residual_global = abs(
                volume["global_cm3"]
            )

            segura = (
                residual<=0.001
                and residual_global<=0.002
            )

        return {
            "coordenadas":final,
            "segura":segura,
            "aplicado":aplicado,
            "residual":residual,
            "residual_global":residual_global,
            "angulo":float(
                r["diagnostico"]["angulo_maximo"]
            ),
            "status":r["status"]
        }

    print("="*60)
    print("FUGA V0.6.7 - SATURACAO GEOMETRICA")
    print("="*60)

    totais = Counter()
    resultados = {}

    max_residual = 0.0
    max_global = 0.0
    max_angulo = 0.0
    max_retorno = 0.0
    max_diferenca = 0.0

    for nome,identificador,controles in casos:

        base = refs[nome]

        c = converter(**controles)

        p = c["prioritarios"]
        v = c["direcao_vertical"]

        chave = cache.chave(base,p,v)
        registro = cache.obter(chave)

        if registro is None:

            print("CALIBRACAO AUSENTE:",nome,identificador)
            totais["AUSENTES"] += 1
            continue

        limite = float(registro["limite"])

        print("-"*60)
        print("Referencia:",nome)
        print("Trajetoria:",identificador)
        print("Limite:",limite)

        amostras = []
        anterior_a = None
        anterior_b = None
        ancora = None

        passos_a = []
        passos_b = []

        seguros = 0
        monotona = True
        ultimo = 0.0

        for i in range(11):

            t = i/10.0

            a = avaliar(
                base,p,v,t,limite,antiga
            )

            b = avaliar(
                base,p,v,t,limite,nova
            )

            totais["TESTES"] += 2
            totais["ANTIGA_OK"] += int(a["segura"])
            totais["NOVA_OK"] += int(b["segura"])

            seguros += int(
                a["segura"] and b["segura"]
            )

            monotona = (
                monotona
                and b["aplicado"]>=ultimo-1e-12
            )

            ultimo = b["aplicado"]

            diferenca = distancia(
                a["coordenadas"],
                b["coordenadas"]
            )

            max_diferenca = max(
                max_diferenca,diferenca
            )

            if i==0:

                ancora = b["coordenadas"].copy()

                ancora_exata = np.array_equal(
                    a["coordenadas"],
                    b["coordenadas"]
                )

            else:

                passos_a.append(
                    distancia(
                        a["coordenadas"],anterior_a
                    )
                )

                passos_b.append(
                    distancia(
                        b["coordenadas"],anterior_b
                    )
                )

            anterior_a = a["coordenadas"].copy()
            anterior_b = b["coordenadas"].copy()

            max_residual = max(
                max_residual,b["residual"]
            )

            max_global = max(
                max_global,b["residual_global"]
            )

            max_angulo = max(
                max_angulo,b["angulo"]
            )

            amostras.append({
                "t":t,
                "antiga":a["aplicado"],
                "nova":b["aplicado"],
                "antiga_segura":a["segura"],
                "nova_segura":b["segura"],
                "diferenca_mm":diferenca,
                "angulo_novo":b["angulo"]
            })

            print(
                "T:",round(t,2),
                "| Antiga:",round(a["aplicado"],6),
                "| Nova:",round(b["aplicado"],6),
                "| OK:",a["segura"] and b["segura"]
            )

        retorno = avaliar(
            base,p,v,0.0,limite,nova
        )

        totais["RETORNOS"] += 1

        erro_retorno = distancia(
            retorno["coordenadas"],ancora
        )

        retorno_ok = (
            retorno["segura"]
            and erro_retorno==0
        )

        max_retorno = max(
            max_retorno,erro_retorno
        )

        extremo_ok = abs(
            ultimo-limite
        )<=1e-12

        passo_antigo = max(passos_a)
        passo_novo = max(passos_b)

        aprovada = (
            seguros==11
            and monotona
            and ancora_exata
            and retorno_ok
            and extremo_ok
        )

        totais["TRAJETORIAS"] += int(aprovada)
        totais["MONOTONAS"] += int(monotona)
        totais["ANCORAS"] += int(ancora_exata)
        totais["EXTREMOS"] += int(extremo_ok)
        totais["RETORNOS_OK"] += int(retorno_ok)

        resultados[(nome,identificador)] = {
            "aprovada":aprovada,
            "limite":limite,
            "amostras":amostras,
            "passo_antigo_mm":passo_antigo,
            "passo_novo_mm":passo_novo,
            "ultimo_passo_antigo_mm":passos_a[-1],
            "ultimo_passo_novo_mm":passos_b[-1],
            "erro_retorno_mm":erro_retorno
        }

        print("Amostras seguras:",seguros,"/ 11")
        print("Ancora exata:",ancora_exata)
        print("Monotona:",monotona)
        print("Extremo exato:",extremo_ok)
        print("Retorno exato:",retorno_ok)
        print("Passo maximo antigo (mm):",passo_antigo)
        print("Passo maximo novo (mm):",passo_novo)
        print("Ultimo passo antigo (mm):",passos_a[-1])
        print("Ultimo passo novo (mm):",passos_b[-1])
        print("Trajetoria aprovada:",aprovada)

    depois_cache = cache.estatisticas()

    assert assinatura(lab)==antes_lab
    assert assinatura(human)==antes_human

    cache_preservado = (
        depois_cache["entradas"]==antes_cache["entradas"]
        and depois_cache["versao"]==antes_cache["versao"]
        and depois_cache["descartes"]==antes_cache["descartes"]
    )

    aprovado = (
        totais["TRAJETORIAS"]==6
        and totais["ANTIGA_OK"]==66
        and totais["NOVA_OK"]==66
        and totais["RETORNOS_OK"]==6
        and totais["MONOTONAS"]==6
        and totais["EXTREMOS"]==6
        and totais["AUSENTES"]==0
        and cache_preservado
    )

    ns["FUGA_V067_SATURACAO_GEOMETRICA"] = {
        "concluido":True,
        "aprovado":aprovado,
        "resultados":resultados,
        "totais":dict(totais),
        "max_residual_cm3":max_residual,
        "max_residual_global_cm3":max_global,
        "max_angulo":max_angulo,
        "max_retorno_mm":max_retorno,
        "max_diferenca_mm":max_diferenca,
        "cache_preservado":cache_preservado,
        "continuidade_global_validada":False,
        "integrado":False
    }

    if aprovado:

        ns["FUGA_V067_SATURACAO_CONTINUA"][
            "validacao_geometrica"
        ] = True

    print("="*60)
    print("RESULTADO GLOBAL")
    print("="*60)

    print("Trajetorias aprovadas:",
        totais["TRAJETORIAS"],"/ 6")

    print("Saturacao antiga:",
        totais["ANTIGA_OK"],"/ 66")

    print("Saturacao nova:",
        totais["NOVA_OK"],"/ 66")

    print("Monotonas:",
        totais["MONOTONAS"],"/ 6")

    print("Ancoras exatas:",
        totais["ANCORAS"],"/ 6")

    print("Extremos exatos:",
        totais["EXTREMOS"],"/ 6")

    print("Retornos exatos:",
        totais["RETORNOS_OK"],"/ 6")

    print("Avaliacoes geometricas:",
        totais["TESTES"]+totais["RETORNOS"])

    print("Residual lateral (cm3):",max_residual)
    print("Residual global (cm3):",max_global)
    print("Angulo maximo:",max_angulo)
    print("Erro retorno (mm):",max_retorno)
    print("Diferenca entre funcoes (mm):",max_diferenca)
    print("Cache preservado:",cache_preservado)
    print("Entradas no cache:",depois_cache["entradas"])
    print("Novas calibracoes: 0")
    print("Motor anterior: PRESERVADO")

    print("Shape keys preservadas:",
        len(lab.data.shape_keys.key_blocks))

    print("Geometria modificada: NAO")
    print("Arquivos modificados: NAO")

    print("Tempo total (s):",round(
        time.perf_counter()-inicio,3
    ))

    print("SATURACAO GEOMETRICA:",
        "OK" if aprovado else "REVISAR")

    print("="*60)

validar_saturacao_geometrica_v067()
""")
