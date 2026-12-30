# Tothless no terminal

Use `tl startup demo` para ver Tothless e Snow, o angorá branco de olhos azuis, nas três cenas de abertura.

![Demonstração das cinco expressões](tothless.gif)

O gatinho preto de olhos verdes usa os quadros originais de [sprites.py](../src/config_setup/sprites.py). A prévia GIF amplia a mesma grade sobre um fundo escuro. No terminal, o fundo é transparente e as proporções dependem da fonte. Consulte a [prancha de referência](tothless-expressoes.png).

| Cena | Quando aparece |
| --- | --- |
| Gatinho sentado, piscando | Abertura do menu interativo |
| Patinhas sobre o prompt | Antes de aplicar mudanças confirmadas |
| Surpresa | Erro no fluxo interativo |
| Sorriso banguela | Após instalar ou restaurar com mudanças |
| Soninho | Ao cancelar ou no fim da demonstração |

Execute `tothless mascot` ou `tl mascot` para ver as cenas sem instalar módulos. Em Ubuntu com PyYAML, execute `PYTHONPATH=src python3 -m config_setup mascot` a partir da raiz do projeto.

O desenho usa 32 × 24 pixels, com dois pixels por célula Unicode e cores RGB. Reserve no mínimo 33 colunas e 13 linhas. O reprodutor interrompe a animação se as dimensões mudarem. No Windows, o modo de terminal virtual é habilitado temporariamente quando suportado.

- Apenas imagem estática no Bash com `TOTHLESS_MOTION=off tothless mascot`. No PowerShell, defina `$env:TOTHLESS_MOTION = "off"` antes de executar e use `Remove-Item Env:TOTHLESS_MOTION` para reativar as animações.
- Sem mascote com `--no-color`, variável `NO_COLOR`, terminal incompatível, saída redirecionada ou automação com `--yes`.
- Comandos de diagnóstico e `--version` continuam sem arte. O menu de módulos depende do Questionary. A demonstração também funciona com o interpretador de argumentos alternativo.

## Layout da versão 0.1.4

![Demonstração e plano em um terminal de 80 colunas](terminal-preview.png)

A imagem combina um quadro de `tothless mascot` e a saída de `tothless plan`, renderizados a partir de duas execuções em pseudoterminal. A legenda passa para baixo do desenho se faltar largura. Quando a altura não comporta os quadros, o CLI exibe uma imagem estática.

Em terminais coloridos, `scan` e `doctor` agrupam comandos, versões e caminhos. Um traço indica versão não coletada. No menu, marque módulos com Espaço e use Enter para revisar o plano. Consulte `tothless --help` para ver a lista de opções em português.
