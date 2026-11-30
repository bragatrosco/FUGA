# Blender — animação e Character Studio

[Índice](../README.md) · [Ferramentas](../tools/README.md) · [Fontes](fontes.md)

## Animação facial

A conversa de atualização do **Facial Studio V1.1.2** registra um addon entregue e testado com rig de teste no Blender 5.2.3 LTS. Incorporou Tristeza V2, Raiva V2, Surpresa V1 e Determinação V1, calibração ocular V2, correções por Shape Keys e restauração dos seis controles labiais na pose Neutra. A gravação facial inclui os seis controles nos quadros-chave. O teste verificou três ciclos Raiva–Neutra, transição de **15 quadros**, piscada de **5 quadros** e preservação de Actions anteriores, ciclos corporais e calibração persistente. Pele e cílios usam o maior fechamento entre as duas pálpebras. A validação visual na cena de produção e a associação da entrega à árvore do FUGA permanecem por verificar.

A conversa intitulada “Criar script caminhada Blender” apresenta resultados do Character Studio. O material recuperado ali documenta deformação e calibração. Fonte, rig, ciclo e exportação da caminhada ainda precisam ser localizados.

## FUGA Character Studio V0.6.7

O laboratório usa Blender, `bpy`, NumPy, `bpy.app.driver_namespace`, `Human` e `FUGA_Human_Laboratorio_V067`. O motor espera coordenadas de **19.158 × 3** e usa as referências `MPFB_FIRMEZA_REDUZIDA_DISTRIBUICAO_INFERIOR` e `MPFB_COMBINACAO_03` nos testes recuperados. Volume, projeção, largura, caimento e posição, mais intensidade global, passam por conversão para nove parâmetros. O motor retorna geometria validada ou bloqueio e preserva a malha de referência nas operações de laboratório registradas.

| Etapa | Resultado do console |
| --- | --- |
| 6.7.5.6.2 — Cache operacional LRU | 20/20 aprovados, seguros e geometricamente equivalentes, erro máximo 0 mm, 5/5 inválidos rejeitados. Quatro entradas preservadas, um miss seguro `CALIBRACAO_AUSENTE` sem avaliação do motor, nenhum descarte ou recalibração. Média 0,416194055 s, pico 0,457880300 s. |
| 6.7.5.6.3.1 — Motor integrado | Modos `NEUTRO`, `DIRETO`, `CALIBRADO`, `BLOQUEADO`. Respectivamente 4/4 neutros, 12/12 diretos, 12/12 calibrados e 2/2 bloqueios seguros. 12/12 equivalências exatas, 5/5 inválidos rejeitados, erro 0 mm, 12,861 s. |
| 6.7.5.6.3.2 — Calibração sob demanda | 2/2 bloqueios preventivos, 2/2 novas calibrações, 2/2 reutilizações e 2/2 repetições exatas. Limites 0,7734375 e 0,4046875. Sondagem em 20 intervalos, cinco bisseções e margem 0,025. 39 avaliações, 6/64 entradas, nenhum descarte adicional, 17,926 s. |
| 6.7.5.6.3.3.1 — Auditoria matemática | 6/6 critérios, 14/14 limites, 14.014 + 101.101 amostras, 8/8 inválidos rejeitados, 0,102 s. Perto de L=1, para epsilon 0,000001, a diferença observada foi 0,073576447 na função anterior e 0,000001 na experimental. |
| 6.7.5.6.3.3.2 — Validação geométrica comparativa | 6/6 trajetórias, 66/66 amostras seguras para cada função, 138 avaliações e 6/6 retornos exatos com erro de 0 mm. Diferença geométrica máxima entre funções de 2,235873119 mm. Tempo total 59,78 s. |

As cinco verificações registraram **246 shape keys preservadas**, com geometria e arquivos intactos. A alternativa racional é `S(t,L)=L*t/(L+(1-L)*t)` para intensidade absoluta e limite positivos, com tratamento dos extremos. Ela foi validada nas trajetórias amostradas. A continuidade entre trajetórias, a promoção da saturação experimental ao motor operacional e a vinculação à interface do addon ainda exigem evidência.

Os [scripts recuperados e resultados globais](../tools/README.md#laboratório-blender-v067) preservam a ordem, as dependências de sessão e a evidência de cada execução.

## Restauração final do Character Studio V0.6.7

A recuperação de 30/11/2026 reconstruiu a shape key temporária do laboratório em uma cópia de produção. O visualizador legado aplicou as 33 configurações e passou pelo teste de encerramento. A ativação do add-on no perfil dedicado permaneceu válida ao iniciar outro processo do Blender 5.2.3 LTS. Consulte o [código e o procedimento de retomada](../tools/character_studio_v067/README.md).
