# Ferramentas e evidências

[Índice](../README.md) · [TDD](../docs/TDD.md) · [Blender](../docs/blender.md)

Os arquivos Python publicados vieram do workspace ou de blocos integrais da conversa. São utilitários de editor dependentes dos ativos do projeto. Os relatórios registram execuções históricas.

## Unreal Engine

| Ferramenta | Finalidade e ambiente |
| --- | --- |
| [criar_dentes_transmissao.py](unreal/criar_dentes_transmissao.py) | Gera 45 dentes na transmissão central e 24 na lateral em `BP_Moenda`, com backup do asset. Requer `LV_Fazenda_Acucareira_teste`, cilindro padrão e material de madeira indicado no código. |
| [distribuir_dentes.py](unreal/distribuir_dentes.py), [alinhar_pinos_laterais.py](unreal/alinhar_pinos_laterais.py), [conferir_transmissao_dentes.py](unreal/conferir_transmissao_dentes.py) | Ajustes de espaçamento e alinhamento, seguidos de inspeção da transmissão. Usados no editor com os componentes da moenda disponíveis. |
| [medir_rio.py](unreal/medir_rio.py) | No editor em `LV_Fazenda_Acucareira`, mede a spline e o terreno em 21 seções, com deslocamentos de −2.000 a 2.000 cm em passos de 200 cm. Escreve `medicao_rio.json` ao lado do script. |
| [otimizar_mata_distante.py](unreal/otimizar_mata_distante.py), [repetir_mata.py](unreal/repetir_mata.py) | Desativa atualização de esqueleto da vegetação distante selecionada e replica vegetação. Usar com os atores e o nível de teste correspondentes. |
| Scripts de troca de vegetação em [unreal/](unreal/) | Famílias Alepo A–D, Beech, Black Alder, Bracken Fern, Goat Willow, Hazel, Hornbeam, Huckleberry Oak, Rowan e Yoshino Cherry. Resolvem as malhas de destino e podem substituir atores. Conferir os alvos e parâmetros no script antes de aplicar na cópia de teste. |

Os seguintes utilitários permanecem localizados no workspace e foram inventariados com seus nomes originais. Têm caminhos absolutos da máquina para os relatórios ou exportações:

| Arquivos locais | Papel |
| --- | --- |
| `probe_editor.py`, `preparar_recarga.py`, `recarregar_blueprints.py`, `verificar_recarga.py` | Inspeção do editor, carregamento de pacotes, recarga e compilação. |
| `pie_probe.py`, `acompanhar_pie.py`, `acompanhar_final.py` | Sondas de Play In Editor e coleta dos estados da tecla E. |
| `restaurar_visual.py`, `aplicar_visual.py` | Restauração da malha de referência e salvamento dos recursos da Casa de Cura. |
| `ler_terreno_atual.py` | Leitura de spline e exportação do heightmap de terreno. |

A ferramenta temporária de reconstrução mencionada no relatório da porta pertence à cópia isolada. A porta do projeto original usa nós Blueprint padrão. Evidências publicadas: [13 testes de interação](evidencias/interaction_tests.txt) e [medições do rio](evidencias/medicao_rio.json).

## Laboratório Blender V0.6.7

O cache operacional e o conversor precisam estar preparados na sessão antes do primeiro script. Os arquivos preservam o invólucro `exec` do console e dependem das chaves `FUGA_V067_*`, funções de laboratório e objetos descritos em cada bloco. O bootstrap integral das etapas anteriores não consta nas fontes recuperadas.

| Ordem | Script recuperado | Resultado global |
| --- | --- | --- |
| 6.7.5.6.2 | Cache operacional preexistente na sessão | [Cache](evidencias/v067/cache_operacional.txt) |
| 6.7.5.6.3.1 | [Motor integrado](blender/v067/construir_motor_assimetria_integrado_v067.py) | [Motor](evidencias/v067/motor_integrado.txt) |
| 6.7.5.6.3.2 | [Calibração sob demanda](blender/v067/construir_calibrador_demanda_v067.py) | [Demanda](evidencias/v067/calibracao_demanda.txt) |
| 6.7.5.6.3.3.1 | [Auditoria matemática](blender/v067/auditar_saturacao_continua_v067.py) | [Saturação matemática](evidencias/v067/auditoria_saturacao.txt) |
| 6.7.5.6.3.3.2 | [Comparação geométrica](blender/v067/validar_saturacao_geometrica_v067.py) | [Saturação geométrica](evidencias/v067/saturacao_geometrica.txt) |

## Character Studio V0.6.7

O [carregador, o add-on e o procedimento de restauração](character_studio_v067/README.md) registram a recuperação do laboratório no Blender 5.2.3 LTS. A execução usa a cópia local da cena e o snapshot correspondente.
