# Plano de implementação dos mascotes 32-bit

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Objetivo** — Reproduzir o toque na juba no terminal e, após validação, usá-lo no painel e na abertura de dois segundos.

**Arquitetura** — Um relógio de cena escolhe poses comuns aos dois renderizadores. Cada tela reserva seu palco e escreve apenas o que mudou. A saída gráfica fica separada das linhas usadas para calcular o layout.

**Tecnologias** — Python 3.12+, biblioteca padrão, Sixel, Unicode, pytest, Ruff e setuptools.

**Especificação** — [Mascotes 32-bit](../specs/2026-12-30-mascotes-32bit-design.md)

## Restrições globais

- Preservar as dependências, os atalhos, os cinco temas e os modos de abertura. Manter os limites atuais de 40×15 na animação de abertura.
- Sem leitura de teclas para descobrir recursos. Sem arte em saída não interativa, NO_COLOR, --no-color ou --yes. Respeitar TOTHLESS_MOTION=off.
- Usar os GIFs como referências de pose e tempo. Manter as oito cenas distintas nas demonstrações. Não instalar, alterar perfis ou criar commits sem autorização.

## Foco da revisão

1. A distribuição instalada contém os quadros e as duas paletas.
2. Uma geometria ausente ou um multiplexador desconhecido leva ao modo Unicode.
3. A troca de tamanho invalida a posição anterior sem apagar o painel.
4. Uma tecla durante o contato chega intacta ao shell.
5. Uma falha de escrita restaura cursor e tela alternativa quando a saída volta a aceitar escrita.

## 1. Reproduzir o gesto isolado

Arquivos novos em `src/config_setup/poses.py`, `src/config_setup/assets/duo/` e `tests/test_poses.py`. O padrão de empacotamento atual já cobre essa pasta.

- [ ] Criar testes de `poses.frame(scene: str, elapsed_ms: int, *, short: bool) -> bytes`. Para companions exigir 128×96 índices, apoio fixo, contato com a juba, retorno ao repouso e duração de 5000 ou 2000 ms. Rodar `python -m pytest tests/test_poses.py -q` e conferir a falha por módulo ausente.
- [ ] Desenhar poses com a altura relativa de 55%, sombras dedicadas e olhos jade e safira. Guardar quadros indexados compactados com zlib. Carregar via importlib.resources. Mapear tempos absolutos para poses, sem acumular atrasos.
- [ ] Repetir os testes, comparar a sequência com os dois estudos e inspecionar o wheel produzido por `python -m pip wheel . --no-deps -w /tmp/tothless-wheel` para confirmar os ativos.

## 2. Validar a reprodução antes da abertura

Criar `src/config_setup/stage.py` e `tests/test_stage.py`. Reusar `duo.cell` e `duo.repaint` de `src/config_setup/duo.py`. Usar um ensaio isolado em `tools/preview_duo.py` sem alterar a configuração do shell.

- [ ] Escrever casos para `stage.mode(sixel: bool, pixels: tuple[int, int] | None, passthrough: bool) -> str`. Exigir unicode com suporte incerto, área menor que 128×96 ou passagem bloqueada. Exigir sixel em área suficiente com suporte confirmado. Rodar `python -m pytest tests/test_stage.py -q` e verificar a falha.
- [ ] Implementar escolha conservadora por sessão. Usar geometria fornecida pelo sistema quando disponível. No ensaio permitir informar suporte e tamanho de célula explicitamente. Não presumir capacidade pelo nome do terminal.
- [ ] Implementar `Stage.paint(frame: bytes, theme: dict) -> str` com origem e dimensões reservadas na construção. Compor sobre o fundo e ampliar em escala inteira, ou simplificar as poses para quadrantes e meios-blocos. Retornar string vazia em repouso. Invalidar o palco ao redimensionar.
- [ ] Verificar em PTY 120×30, 80×24 e 60×20, incluindo mudança de tamanho. Exigir uma escrita por atualização, ausência de limpeza global e texto adjacente intacto.
- [ ] Executar o ensaio nos cinco temas, dez ciclos por modo no Windows Terminal com WSL. Registrar suporte, geometria, legibilidade, rastros e piscadas. Só liberar o caminho validado. Se houver cintilação, corrigir e repetir antes de ativá-lo.

## 3. Integrar companhia e abertura

Alterar `src/config_setup/dashboard.py` e `src/config_setup/playtime.py`. Preservar os contratos de `welcome.show` e `playtime.play(wait, *, demo=False)`.

- [ ] Em `tests/test_panel.py` e `tests/test_playtime.py`, exigir ciclo ambiente de cinco segundos seguido de repouso, abertura única de dois segundos, interrupção sem consumir entrada e restauração sob exceção. Executar os dois arquivos e confirmar as falhas novas.
- [ ] Reservar a lateral atual do painel para o palco. Preservar cartões e navegação. Selecionar a pose pelos milissegundos desde a última interação, mantendo o ciclo de seis segundos com um segundo final de pausa.
- [ ] Na abertura comum usar a versão curta em 50 intervalos de 40 ms. Preservar a assinatura final, a sequência de demonstração e os modos compact, static e off. Repetir os testes e validar uma tecla durante o toque.
- [ ] Atualizar README.md, docs/terminal.md e docs/marca.md com o comportamento efetivamente validado. Rodar a suíte, lint e build conforme a etapa 4 antes da primeira entrega.

## 4. Concluir o repertório

Arquivos da etapa 1, `src/config_setup/{duo,player,playtime,dashboard}.py`, `tests/{test_duo,test_player,test_playtime}.py` e prévias em docs.

- [ ] Parametrizar as oito entradas de duo.SCENES e exigir poses próprias, início e encerramento identificáveis. Confirmar falhas para cenas ausentes com `python -m pytest tests/test_duo.py tests/test_player.py tests/test_playtime.py -q`.
- [ ] Desenhar limite, afago e descanso, depois bote, corrida, cambalhota e embolada. Conferir apoio e recuperação em cada ação. Repetir a validação visual da etapa 2 e restabelecer o sorteio das quatro ações na abertura.
- [ ] Verificar ambas as demonstrações e as transições. Sincronizar prévias e manual da marca, inclusive PDF. Rodar `python -m pytest -q`, `ruff check src tests` e o build da etapa 1. Registrar resultados e distinguir falhas preexistentes de regressões.
