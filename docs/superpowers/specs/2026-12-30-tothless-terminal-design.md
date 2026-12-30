# Tothless integrado ao terminal

Opção C escolhida. Especificação aprovada. Referências visuais em [Início](../../tothless-inicio.png) e [Aparência](../../tothless-aparencia.png).

## Abertura

Após ativação explícita com `tl startup`, cada nova aba interativa de Bash ou PowerShell mostra o gato piscando, o ambiente e até três projetos recentes. A animação dura até um segundo e qualquer tecla deve poder interrompê-la sem perder o que foi digitado. O resumo fica acima do prompt. Modos disponíveis incluem animado, estático e desligado. Evitar repetição em subshells. Ignorar scripts, saída redirecionada e sessões de automação. Falhas do Tothless devem liberar o prompt.

## Trabalho diário

`tl prompt` mostra uma prévia e permite ativar ou restaurar o prompt Starship com diretório, branch, alterações, linguagem detectada e estado do último comando. Usar o tema manual ativo, com símbolos simples quando necessário. Preservar configurações próprias e avisar sobre conflitos com outro prompt. Nenhum processo Tothless em segundo plano. `tl appearance` e `tl theme` abrem o mesmo seletor.

## Painel

`tl` abre a tela alternativa do terminal. À esquerda, mascote com piscadas discretas. À direita, saudação, ambiente, projetos, caminho e atalhos. Usar seleção com o destaque do tema e contraste legível. Em janelas estreitas, priorizar a lista. Atualizar ao redimensionar. Cadastro, favoritos, busca e retorno do Neovim mantêm o painel aberto e preservam o foco. Esc volta um nível e Q sai na tela inicial. Restaurar cursor e tela anterior também em cancelamento ou erro.

## Entrega e verificação

1. Validar navegação, redimensionamento e restauração da tela em pseudoterminal e Windows Terminal.
2. Validar abertura animada e estática, subshells e automação. Respeitar NO_COLOR e TOTHLESS_MOTION=off.
3. Integrar o prompt e testar os cinco temas. Conferir instalação repetida, conflitos e restauração em perfis temporários de Bash e PowerShell.

Ativar cada integração separadamente por ambiente, com prévia, confirmação e backup. Atualizar o pacote preserva os perfis existentes. Nenhuma instalação implícita de fontes ou Starship.

## Evolução em 0.5.0

O isolamento de perfis e a ativação explícita de `tl startup` e `tl prompt` continuam vigentes. O layout de cartões e abas unificadas do painel, o modo compacto de abertura, os tokens semânticos e a nova direção de arte de Tothless (filhote de 3 meses) e Snow (adulto de 3 anos) em quadrantes `2×2` com camadas escura e clara estão especificados em [Tothless 0.5.0 — Design System, painel unificado e mascotes](2026-12-30-tothless-0.5-design.md).
