# FUGA Character Studio V0.6.7

O carregador reconstrói o A3, o Namespace, os caches e as 140 funções em um grafo privado. O painel permite visualizar as configurações históricas e aplicar uma configuração à shape key temporária do laboratório. A opção **Restaurar referência neutra** retorna o laboratório ao estado neutro e conserva a shape key.

## Validação de 30/11/2026

- Blender 5.2.3 LTS com MPFB em perfil dedicado.
- 33 configurações históricas aplicadas pelo visualizador legado. O encerramento removeu a shape key de teste e restaurou a referência.
- A shape key foi recriada com 19.158 vértices e valor zero. A cena foi salva em uma nova cópia e reaberta para conferir o estado.
- 2.588 âncoras e 491 células de closure vinculadas. Os caches privados foram reconstruídos com 124 e 4 registros.
- Os operadores do painel aplicaram uma configuração e restauraram a referência neutra. A ativação do add-on persistiu ao iniciar outro processo.

## Uso local

O projeto usa o snapshot verificado, o `.blend` final, o ZIP do add-on e o perfil Blender com MPFB. Esses arquivos de produção são mantidos na pasta local do projeto. Na entrega local, abra `Abrir_FUGA_V067.ps1` e acesse **Vista 3D → barra lateral → FUGA**.

`restaurar_shape_key.py` cria a cena final a partir do backup e executa o catálogo legado. `iniciar_fuga_final.py` instala e vincula o add-on ao arquivo final. O código pressupõe os módulos e inventários do snapshot e os relatórios locais de validação.

Na cópia final, a shape key preexistente `FUGA_V067_Assimetria_Anatomica` ficou com valor zero para reproduzir a referência histórica. A geometria e as coordenadas das shape keys preexistentes foram preservadas durante a aplicação e o encerramento. A cena de origem foi preservada por SHA-256.

## Painel de anatomia mamária

O perfil do projeto carrega os painéis originais V0.6.6 em conjunto com a extensão V0.6.7. O painel **Anatomia mamária** oferece 12 controles de forma e tórax e seis de assimetria. Os operadores usam as transações recuperadas, com validação geométrica e restauração de referência. A configuração testada alterou somente o laboratório e preservou o objeto `Human`.

Para remontar o ZIP final, reúna os três módulos da instalação original local em `studio_original` (`__init__.py`, `cilios.py` e `sobrancelhas.py`). O inicializador instala os dois módulos no perfil dedicado e abre a barra lateral, onde fica a aba **FUGA**.

Os controles trabalham sobre a malha selecionada. O teste confirmou alteração em 467 vértices visíveis de `Human` e preservação do laboratório. A transferência requer a mesma topologia indexada MPFB e grava o efeito em uma shape key dedicada. O valor de volume 0,931 foi bloqueado pelo motor e deixou a malha visível intacta.
