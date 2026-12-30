# Tothless e Snow em pixel art 32-bit

Direção visual e movimento aprovados • 30/12/2026

Referências aprovadas para a integração — pixel art 32-bit, animação híbrida e piloto do toque na juba. Sixel com alternativa Unicode foi o caminho escolhido. A validação no terminal e a integração continuam pendentes.

## Escopo e decisões

O objetivo é reconhecer a dupla pelo gesto, mesmo sem texto, sem distrair quem trabalha no terminal. A direção escolhida é a terceira coluna do [estudo](../../tothless-estudos.png), com anatomia naturalista e poses legíveis de jogo retrô. “32-bit” descreve o estilo. O desenho usa uma paleta limitada, pixels quadrados, sombras em blocos e ampliação inteira sem suavização.

Esta revisão prevalece sobre o objetivo 4 e as regras de arte e renderização da [especificação 0.5](2026-12-30-tothless-0.5-design.md). Mantém o painel, a navegação, os cinco temas, os contextos das oito cenas e as regras de acessibilidade. O piloto é um estudo descartável. A implementação terá ativos próprios baseados na direção aprovada. A integração do startup também depende da validação da reprodução no terminal.

## Alternativas consideradas

| Caminho | Benefício | Limite |
| --- | --- | --- |
| Só quadrantes Unicode | Funciona em muitos terminais | Dois tons por célula e proporção variável prejudicam olhos e patas |
| Só Sixel | Controle dos pixels e da paleta | Exclui terminais sem suporte |
| **Sixel com alternativa Unicode, escolhido** | Preserva detalhes onde possível e o acesso nos demais ambientes | Exige conferir as duas versões |

## Direção de arte

Snow, angorá turco branco de três anos, tem peito volumoso, cauda plumada e olhos safira. Tothless, filhote preto de três meses, tem pernas finas, cauda ágil e olhos jade. Sentados no mesmo chão, a altura do filhote até a ponta das orelhas deve ser cerca de 55% da de Snow. Conferir na pose neutra, excluindo caudas. Usar recorte ardósia no preto e sombras frias no branco, com variantes para fundos claros e escuros. Evitar brilho plástico, olhos exagerados, halos e caretas.

## Piloto proposto — Um toque na juba

[Ver estudo de movimento](../../tothless-toque.gif). Proponho uma grade de 128 × 96 pixels e um ciclo de cinco segundos para avaliar o contato. A ampliação do GIF facilita a inspeção. O tempo de repouso em produção pode ser maior.

| Tempo | Ação |
| --- | --- |
| 0–1 s | Sentados, Tothless observa Snow e mexe a ponta da cauda |
| 1–2 s | O filhote transfere o peso, ergue uma pata e toca a borda da juba |
| 2–3 s | Snow baixa a cabeça e fecha os olhos lentamente enquanto o filhote recolhe a pata |
| 3–5 s | Snow abre os olhos, volta ao repouso e a dupla permanece quieta |

Desenhar poses intermediárias com apoio firme no chão. A ponta da cauda acompanha a base com atraso. A pata desacelera no contato, sem atravessar o peito. Evitar girar o corpo como um bloco, deslizar os pés, piscar em sincronia ou repetir gestos sem pausa. Preservar a pose na passagem do último para o primeiro quadro.

### Versão de abertura proposta

[Ver estudo de dois segundos](../../tothless-toque-curto.gif). Preservar o orçamento atual de 50 intervalos de 40 ms. Reduzir as pausas, mantendo aproximação, contato, resposta e repouso. O GIF repete para análise. O startup toca uma única vez.

## Aplicação proposta após aprovação

1. Validar a cena isolada em tamanho real. Compartilhar a sequência de poses e durações entre os dois renderizadores. Preparar quadros e paletas localmente, sem novas dependências de execução. A organização dos arquivos e a codificação ficam a cargo da implementação.
2. Escolher o modo uma vez por sessão. Só emitir Sixel com suporte confirmado, geometria conhecida e espaço para a grade inteira. Usar o maior fator inteiro que caiba. Com suporte incerto, multiplexador sem passagem confirmada ou janela pequena, usar quadrantes Unicode com poses simplificadas na área disponível, depois meios-blocos se necessário. Sem espaço seguro para os dois, preservar o texto. Nunca sondar o terminal de modo que consuma teclas do shell.
3. Compor o quadro completo sobre o fundo efetivo do palco antes de emitir. Substituir somente o palco em uma escrita, mantendo o cursor e a área de texto estáveis. Nunca apagar a tela ou deixar um quadro vazio entre poses. Em repouso não emitir imagens repetidas. Se a troca causar cintilação no terminal de referência, manter Unicode nesse ambiente até corrigir. Ao redimensionar, recalcular a área antes de retomar.
4. Depois da validação, levar as mesmas poses ao painel e ao startup. No painel, manter a pose sentada fixa durante a navegação e a inatividade, sem piscadas. Seguir a referência da 0.3.1 para reservar o movimento a eventos. No painel amplo, reagir por até dois segundos ao resultado de instalação, restauração ou atualização. Qualquer tecla encerra o gesto e mantém sua função. Na abertura animada, começar com um gesto completo aprovado, sem repetir o ciclo nem alongar o tempo configurado. Preservar a assinatura final e os modos compact, static e off. Usar a pose neutra se faltar tempo para concluir o gesto. Migrar corrida, cambalhota, embolada e bote somente com poses próprias de preparo, impulso, contato e recuperação. A primeira integração cobre o estado de companhia do painel e a abertura curta. Preservar as oito cenas distintas nas demonstrações durante a migração. A revisão de arte só estará completa quando as oito cenas seguirem o novo padrão, com o sorteio de ações restaurado na abertura. Sincronizar o manual da marca e as prévias ao integrar.

## Critérios de aceite

- Aprovação visual do desenho, contato, ritmo e retorno ao repouso. Conferir olhos e patas em tamanho real, inclusive no modo Unicode simplificado.
- No Windows Terminal com WSL, observar dez ciclos seguidos sem clarão, apagamento, rastro, rolagem ou deslocamento do texto. Repetir nos cinco temas e comparar com a alternativa Unicode. O GIF e os testes de saída não validam a estabilidade do emulador.
- Em PTY, testar 120×30, 80×24, 60×20 e redimensionamento. Verificar limites do palco, ausência de limpeza global entre quadros e restauração de cursor inclusive em erro. Simular ausência de suporte e conferir que nenhum Sixel é emitido.
- Preservar interrupção imediata do startup sem consumir a tecla. Com TOTHLESS_MOTION=off usar apenas pose fixa onde couber. Com NO_COLOR, --no-color, --yes ou saída não interativa, manter o fluxo textual sem animação. Executar testes, lint e build antes de integrar.
