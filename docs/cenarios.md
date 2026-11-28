# Cenários e fases de produção

[Índice](../README.md) · [Roteiro](roteiro.md) · [Fontes](fontes.md)

| Frente | Estado recuperado |
| --- | --- |
| Casa de Cura | Modelada e importada na UE5 segundo o resumo do projeto. Porta interativa validada em outubro. Investigação do raspador parcialmente integrada. |
| Casa-Grande | Modelagem em andamento no Blender 5.2.3. Fachada, esquadrias e mobiliário trabalhados em etapas. |
| Engenho e produção | Moenda, coleta, caldo, bagaço e fornalha com testes de partes do ciclo. |
| Fazenda Açucareira e rio | Medição recuperada de cópia de teste, com `Landscape` e `WaterBodyRiver`. |

## Casa-Grande

### Etapas 9.4.18–9.4.20 — telhado colonial de quatro águas

A frente de otimização usa material para representar telhas curvas de barro e relevo com menor carga geométrica. A água frontal é `SM_CasaGrande_Telhado_AguaFrontal`. A captura foi descrita com `MAT_CasaGrande_TelhaColonial`, Principled BSDF ligado ao Material Output, tom terracota e rugosidade **0,500**. A etapa de criação sugeriu **#B65F43** como cor provisória. A conversa prosseguiu com o nó Image Texture adicionado.

A etapa 9.4.20 propôs carregar uma textura repetível vista perpendicularmente, ligar Color a Base Color e conferir a orientação na água frontal em Material Preview antes da escala UV. O plano previa mapas de cor, normal e rugosidade e direção de escoamento coerente nas quatro águas, respeitando os espigões. O histórico recomenda preservar os Arrays e evitar booleanas pesadas nessa frente. A seleção da textura, o ajuste UV final, as medidas do telhado e a exportação completa ainda carecem de evidência.

### Etapas 10.1–10.2 — passagem interna

O usuário definiu **cozinha → depósito**, acesso ao **dormitório das pessoas escravizadas no porão** e **depósito → quarto de hóspedes na parte frontal**. Para o primeiro vão, a proposta é **0,90 × 2,10 m**. O ponto de retomada é identificar a parede divisória na vista superior, selecionar a parede e conferir suas transformações. A identificação exata da parede e a execução dos cortes ficaram pendentes.

### Etapas 109.25.21–109.25.25 — mesa de preparo

O prefixo das peças é `SM_CasaGrande_Cozinha_MesaPreparo_`. O histórico contém confirmações sequenciais por “ok” entre as instruções. A etapa final de copiar o chanfro às travessas foi orientada no último turno recuperado.

| Etapa | Peças e parâmetros |
| --- | --- |
| 109.25.21 | `TravessaLong01` e `TravessaLong02`, material `MT_CasaGrande_Madeira_MesaPreparo_TravessasLong`, Mapping X/Y/Z = 1,0 / 18,0 / 18,0. |
| 109.25.22 | `TravessaTrans01` e `TravessaTrans02`, material `MT_CasaGrande_Madeira_MesaPreparo_TravessasTrans`, Mapping 18,0 / 1,0 / 18,0. Tampo com veios em X e pernas em Z. |
| 109.25.23–24 | `Perna01` até `Perna04`, aplicar escala e usar Bevel editável de 0,003 m, 2 segmentos e limite de 30°. |
| 109.25.25 | Copiar o Bevel da primeira perna às quatro travessas após aplicar a escala. A travessa inferior de reforço ficou como proposta seguinte. |

### Esquadrias

O trabalho de janela superior usa caixilho, bandeira fixa arqueada, duas folhas móveis e seis vidros na referência observada. O vão retangular exigiu um preenchimento separado de reboco com base curva e topo reto. A orientação usava uma cópia do guia do arco elevada **6 cm em Z** quando alinhada à borda inferior da moldura, extrusão em Z, nivelamento do topo e profundidade em Y. O fechamento das duas frestas foi observado na captura. Ficou sugerido agrupar o modelo sob o Empty `JanelaSuperior_01` no centro do peitoril para copiar o conjunto preservando os movimentos das folhas.

A conversa da porta dupla também registra as duas folhas importadas. O ator proposto é `BP_PortaSacada_Dupla`, com `Folha_D` e `Folha_E` móveis. O primeiro teste sugerido usa Yaws relativos opostos de **30°**, conferindo pivôs e interferências, antes da Timeline única e da interação por E. A montagem final aguarda confirmação.

## Fazenda Açucareira

A cópia `FUGA_Rio_Teste` contém a medição de `WaterBodyRiver`. O [arquivo de medições](../tools/evidencias/medicao_rio.json) conserva os pontos da spline e cotas transversais em centímetros. A primeira seção mede a água em Z ≈ −991,77 cm e o terreno central em Z ≈ −972,11 cm, o que registra a interseção local. O ajuste definitivo do leito no projeto de produção requer confirmação.
