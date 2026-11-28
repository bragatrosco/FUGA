# TDD — Unreal Engine 5

[Índice](../README.md) · [Roteiro](roteiro.md) · [Ferramentas](../tools/README.md)

## Projetos e ambientes

O relatório de 30/10 descreve alterações no projeto original. A pasta `reconstrucao_isolada` surgiu como cópia de teste da porta e foi posteriormente identificada como a cópia com os ativos de investigação usados no editor. `FUGA_Rio_Teste` abriga a medição do rio. Antes de editar, conferir o `FUGA.uproject` aberto e usar **Mostrar no Explorador** no asset de interesse para confirmar a cópia. Há referências a `LV_Engenho`, `LV_Fazenda_Acucareira` e `LV_Fazenda_Acucareira_teste`, com papéis diferentes nos testes e scripts.

## BP_PortaCura

Implementada e validada em 30/10/2026. Malha preservada `SM_CasaCura_Porta_001`.

1. Begin Overlap usa `OtherActor` no Cast para `BP_ThirdPersonCharacter` e atribui a instância a `PortaProxima`.
2. End Overlap limpa a referência apenas quando o personagem efetivamente sai e `PortaProxima` ainda é esta porta.
3. `BeginPlay` verifica o personagem após **0,1 s**, cobrindo início dentro da área.
4. `IA_Interact Started`, associada à tecla **E** em `IMC_Default`, valida `PortaProxima` e chama `InteragirPorta`.
5. `bPortaAberta` governa abrir e fechar. A Timeline linear **0→1 em 0,8 s** opera sem autoplay. Extremos observados **0° e 90°**.

A [cópia de teste](../tools/evidencias/interaction_tests.txt) registrou 13/13 verificações e zero falhas. O relatório documenta zero erros e avisos de compilação. Depois de reabrir o original, a tecla E abriu até 90° e fechou até 0°, com o personagem inicialmente dentro da área.

## Investigação, Diário e SaveGame

| Registro ou sistema | Evidência |
| --- | --- |
| 001 | Funcional segundo o resumo do projeto. Conteúdo integral e campos do Blueprint por recuperar. |
| 002 — calha de purga | `WBP_InvestigacaoCalhaPurga` inspecionado. Acerto define `InvestigacaoRegistro002Concluida` e chama `SalvarProgressoFuga`. |
| Diário | `WBP_DiarioInvestigacao` e `SG_FugaProgresso` localizados na cópia em uso na investigação. A persistência anterior foi relatada como testada. |
| 003 — raspador | `RaspadorProximo` referencia `BP_RaspadorCura`. `Is Valid` precede a chamada de `InvestigarRaspador`. O usuário testou E, e a ligação foi observada após reabrir o editor. A saída de execução do evento ficou livre. |

**Contrato planejado do 003.** Criar `WBP_InvestigacaoRaspador` e apresentar o [roteiro](roteiro.md#registro-003--o-raspador), com retorno para A/C e conclusão para B. O acerto deverá marcar `InvestigacaoRegistro003Concluida` em sessão e `Registro003Concluido` no SaveGame, seguindo o padrão do 002. Validar em PIE abertura por E, nova tentativa, desbloqueio apenas com B, ausência de duplicação e recuperação do registro após fechar e reabrir. Incluir um save anterior à introdução do 003 quando a integração for feita.

## Moenda e fornalha

- **Confirmado no histórico:** coleta de cana e preenchimento pelo caldo. A moagem usa `BP_Moenda`, `TL_PassarColmo`, `Fluxo_Caldo` e `Bagaco_Saida`. O ator `BP_Bagaco_Depositado` foi usado no teste de queda com física.
- **Retomada do bagaço:** a caçamba apresentava uma superfície de colisão fechando a abertura. Foi proposta a substituição pela colisão de cinco caixas `BlockAll` (fundo e quatro paredes) e a entrega do bagaço à física no `Update`, com `Do Once` a partir do progresso remapeado **0,75**, escondendo a peça animada nesse ponto. `Finished` continua cuidando do fluxo e do nível acumulado. Quatro moagens consecutivas e a colisão final seguem por validar.
- **Fornalha:** três tachos foram posicionados e o primeiro fogo funcionou. O efeito usa Niagara e luz localizada. Com o fogo ligado a memória de geometria registrada foi **115,766 MB**, contra **115,755 MB** desligado. O gargalo observado era a malha original do fogão, com **65,491 MB / 2.398.568 primitivas**.
- **Otimização:** `Fogão_teste` registrou **0,215 MB / 6.646 primitivas**. Depois de reiniciar, o total da cena caiu de **116,16 MB para 75,30 MB** e o usuário confirmou o desaparecimento do aviso de ray tracing. O cozimento ligado ao fogo ficou como etapa de projeto.
