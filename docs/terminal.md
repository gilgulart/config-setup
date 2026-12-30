# Tothless no terminal

Execute `tl mascot` para assistir às oito cenas da dupla. Use `tl startup demo` para experimentar a abertura sem alterar o perfil. A [prévia de Início](tothless-0.5-previa.png) é a referência de composição. A fonte, o tamanho da janela e a codificação determinam o aspecto final.

[Veja as oito cenas em movimento](tothless-0.5-mascotes.gif) ou compare a pose sentada abaixo. As duas prévias mostram os sprites de 128 × 96 pixels nos temas Mata Noturna e Minimalista Claro.

![Tothless e Snow sentados em fundo escuro e claro](tothless-0.5-mascotes.png)

## Navegação

Use 1 a 5 para trocar de aba. Na raiz, T abre Aparência, E abre Ambiente, D executa o diagnóstico, B e R posicionam o cursor em Boas-vindas e Prompt. Em Atualização, C consulta, U atualiza e R reverte. O painel não consulta a rede na abertura.

A partir de 105 × 24, a barra lateral ocupa 37 colunas. Entre 20 e 23 linhas, mesmo em janelas largas, o painel usa uma coluna. Abaixo de 60 colunas ou 20 linhas, a arte fica oculta. Durante a edição de um campo, Q é texto. Use Esc para voltar e Q na raiz para sair.

## Movimento e cor

O painel atualiza apenas os trechos que mudaram. Durante uma animação, a lista de projetos permanece no lugar. Tothless e Snow ficam sentados, imóveis, durante a navegação e a espera. No painel amplo, instalação, restauração e atualização podem terminar com uma reação de até dois segundos. A primeira tecla interrompe o gesto e continua a navegação. A abertura sorteia bote, corrida, cambalhota ou embolada por dois segundos. A demonstração requer pelo menos 33 × 13. O modo `compact` de abertura usa três linhas e dispensa a arte.

- Apenas imagem estática no Bash com `TOTHLESS_MOTION=off tothless mascot`. No PowerShell, defina `$env:TOTHLESS_MOTION = "off"` antes de executar e use `Remove-Item Env:TOTHLESS_MOTION` para reativar as animações.
- Sem mascote com `--no-color`, variável `NO_COLOR`, terminal incompatível, saída redirecionada ou automação com `--yes`.
- Comandos de diagnóstico e `--version` continuam sem arte. O menu de módulos depende do Questionary. A demonstração também funciona com o interpretador de argumentos alternativo.

## Layout da versão 0.1.4

![Demonstração e plano em um terminal de 80 colunas](terminal-preview.png)

A imagem combina um quadro de `tothless mascot` e a saída de `tothless plan`, renderizados a partir de duas execuções em pseudoterminal. A legenda passa para baixo do desenho se faltar largura. Quando a altura não comporta os quadros, o CLI exibe uma imagem estática.

Em terminais coloridos, `scan` e `doctor` agrupam comandos, versões e caminhos. Um traço indica versão não coletada. No menu, marque módulos com Espaço e use Enter para revisar o plano. Consulte `tothless --help` para ver a lista de opções em português.

## Pixel art 32-bit

O painel e a abertura usam quadrantes Unicode por padrão, com meios-blocos em codificações mais restritas. Em um emulador com Sixel confirmado, use `TOTHLESS_SIXEL=1 tl startup demo` para aproveitar a geometria informada pelo sistema. Sem medidas confiáveis o modo continua em Unicode.

Para informar pixels por célula explicitamente, use por exemplo `TOTHLESS_SIXEL=8x16 tl startup demo` no Bash ou `$env:TOTHLESS_SIXEL = "8x16"` antes de `tl startup demo` no PowerShell. Ajuste às dimensões reais da fonte e do zoom. Remova a variável para voltar ao padrão. Evite forçar Sixel em terminais incompatíveis. Em tmux, screen e Zellij a saída continua em Unicode.

Para conferir os cinco temas a partir do repositório, em ambiente Python com as dependências do projeto, rode `PYTHONPATH=src python3 tools/preview_duo.py --short`. Omita `--short` para o gesto completo. O ensaio não altera o perfil.
