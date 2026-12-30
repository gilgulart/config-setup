# Validação da versão 0.1.0

## Resultados locais

- Ubuntu 24.04 no WSL2 x86-64, Python 3.12.3. Passaram 59 testes em unittest e pytest, com mais 11 subtestes no pytest. O pytest veio de um cache local.
- A detecção, o inventário, o diagnóstico e a prévia foram executados no ambiente real. A prévia com regras e skills também reconheceu o ECC habilitado e a instalação existente de Superpowers.
- Wheel gerado com setuptools local. O build avisou sobre a versão de packaging para validação de expressões de licença. Instalação por pip sem dependências em ambiente temporário com PyYAML do sistema. Aplicação de Neovim e Herdr em HOME temporário, segunda prévia sem mudanças e restauração confirmada.
- Neovim iniciou sem interface com cópia dos plugins locais, tema Catppuccin Mocha e Pyright habilitado. A biblioteca ABNT2 compilou e a função Bash passou na verificação de sintaxe. A digitação real ainda precisa de teste no WSLg.
- Bash verificado com bash -n. O teste do instalador usou ambiente virtual temporário e uv simulado.

## Decisões após revisão

- A restauração recupera o estado de gerenciamento anterior dos arquivos. Uma configuração pessoal restaurada volta a exigir autorização.
- O CLI filtra caminhos das unidades Windows montadas no WSL. O bootstrap do NVM inclui Git e o adaptador Windows resolve os wrappers npm pelo caminho completo.
- O download do Neovim no Linux exige o SHA-256 publicado na API do GitHub. Para o Herdr, a instalação do aplicativo continua manual até haver um método verificado. A opção de skills instala os diretórios revisados sem ativar plugins ou conceder confiança.
- A versão mínima suportada do Neovim é 0.11.3. A presença das demais ferramentas existentes não garante paridade de versão. O CLI não força downgrade.

## Pendências

- O DNS não resolveu pypi.org. uv, Ruff, Pydantic, Typer e Questionary não estavam disponíveis. Não foi possível gerar uv.lock, executar lint e formatação ou testar o menu com dependências reais. O modo alternativo usa argparse e validação local.
- Ubuntu nativo, Windows e encaminhamento do host ao WSL foram simulados. Faltam testes em máquinas limpas, PowerShell, instalações reais por rede, plugins e permissões Windows. Confirmar o diretório de preferências do Herdr no Windows. O WinGet pode exigir reabrir o terminal.
- A pasta .git está protegida e o Git não reconhece o projeto como repositório. Nenhuma alteração foi versionada.

## Correção 0.1.1 no Windows

O teste no PowerShell encontrou C:\Windows\setup.cmd da Lenovo. O instalador interrompeu a versão 0.1.0 antes de criar o ambiente. A partir da 0.1.1, o lançador público no Windows é config-setup.cmd. O instalador preserva o comando do fabricante e verifica colisões com o novo nome. Ubuntu e WSL mantêm setup. Passaram 61 testes, incluindo a verificação estática do lançador e a mensagem de ajuda. A instalação nativa ainda precisa ser testada.

## Tothless 0.1.2

Os instaladores passam a expor tothless em todos os destinos. O atalho tl é opcional. O Bash e o PATH Windows herdado não apresentaram colisões, e o perfil Windows PowerShell disponível no OneDrive não citou esses nomes. O PowerShell nativo não pôde ser iniciado pelo WSL. A verificação definitiva ocorre na instalação.

Passaram 62 testes e 13 subtestes. O teste do Bash usou venv real e uv simulado, incluindo reinstalação e preservação de um arquivo tl preexistente. A verificação do instalador Windows foi estática.

## Tothless 0.1.3

Passaram 75 testes e 13 subtestes. O wheel foi instalado em ambiente temporário sem baixar dependências. No WSL2, a demonstração em pseudoterminal de 80 × 24 exibiu 19 quadros, com 18 reposicionamentos e restauração do cursor. Verificados também o modo estático e a saída redirecionada sem sequências ANSI. O build avisou sobre a versão local de packaging. O menu foi simulado, sem validação nativa no Windows nem lint com Ruff. A referência visual foi adaptada em pixels, sem depender dos PNGs em tempo de execução.

## Tothless 0.1.4

81 testes e 13 subtestes passaram. A demonstração do wheel em ambiente temporário no WSL2 funcionou em pseudoterminais de 40 e 80 colunas. Foram conferidos também plan, scan, doctor e --help em 80 colunas. A interface Questionary permaneceu simulada. Windows nativo e Ruff não estavam disponíveis. O build avisou sobre a versão de packaging.

## Tothless 0.1.5

83 testes e 13 subtestes passaram. O caso do Windows com os seis módulos e Herdr ausente foi reproduzido com WinGet e npm simulados. A opção de continuar sem Herdr preservou os outros cinco módulos e gerou somente os dois arquivos do Neovim. A autorização de elevação é separada. Cancelamento e automação sem confirmação de exclusão não gravaram arquivos. Falta validar o fluxo no Windows nativo.

## Tothless 0.1.6

O WinGet instalou ripgrep 16.0.0 no Windows, mas o processo 0.1.5 ainda usava o PATH anterior. O CLI agora incorpora novas entradas do registro antes do inventário e depois das instalações no Windows, sem escrever no registro. Os testes simulam leitura, expansão de variáveis, ausência real do executável, retomada e continuação para npm. Passaram 88 testes e 13 subtestes. O wheel foi verificado no WSL. A execução nativa pelo PowerShell segue pendente. Ruff indisponível e aviso de versão de packaging no build.

## Tothless 0.1.7

O módulo Neovim verifica a presença dos compiladores aceitos pela versão instalada do Tree-sitter. Foram validados o planejamento simulado no Windows, Ubuntu e WSL e a ausência de instalação adicional no WSL com GCC existente. Passaram 91 testes e 19 subtestes. O wheel foi instalado em ambiente temporário. A instalação real do WinLibs e a compilação dos oito parsers no Windows ainda precisam ser verificadas. Ruff indisponível e aviso de versão de packaging durante o build.

## Tothless 0.1.8

A versão instalada do nvim-treesitter (cf12346) gerava caminhos mistos para o rmdir do cmd.exe. No Neovim headless do WSL, simulamos win32 com o código real do plugin do Windows. A configuração nova converteu os caminhos de Bash e TypeScript para barras invertidas sem executar a remoção. A prévia no perfil Windows apontou somente init.lua e nenhum conflito. Passaram 92 testes e 19 subtestes. O wheel foi instalado em ambiente temporário. PowerShell nativo inacessível pelo WSL, Ruff indisponível e aviso de versão de packaging no build.

## Tothless 0.2.0

Passaram 121 testes e 23 subtestes. Em diretório temporário no WSL foram verificadas a troca entre os minimalistas, a reaplicação sem novo backup, duas restaurações e o cadastro de projeto. O Neovim headless carregou os cinco fundos. A prévia em memória do Windows Terminal reconheceu dois perfis PowerShell e dois da distribuição Ubuntu-24.04. Falhas de gravação e do segundo destino foram simuladas. O painel usa leitura de teclado da biblioteca padrão e reutiliza a apresentação do CLI, sem nova dependência.

Pendências de validação visual em Windows nativo, Ubuntu nativo e Herdr, integração real entre Windows e WSL e execução do Starship no PowerShell e no Bash. Ruff indisponível. Testes locais com o interpretador alternativo de argumentos.

O wheel 0.2.0 foi instalado em ambiente virtual temporário, com verificação da versão, da lista de temas, da prévia e do cadastro de projeto. O build avisou que a versão local de packaging pode não validar expressões de licença.

## Tothless 0.3.0

130 testes aprovados com unittest no ambiente com Typer e Questionary, e 130 testes mais 23 subtestes com pytest no ambiente alternativo. Wheel instalado em ambiente virtual temporário. Em Bash interativo com pseudoterminal WSL, foram verificados o carregamento do perfil, a primeira entrada durante a saudação, redimensionamento, cadastro, favorito e retorno do painel ao shell. Os perfis PowerShell e as cinco paletas no TOML do Starship foram testados com arquivos temporários. Pendentes Windows nativo, Starship real e lint com Ruff. O build avisou sobre a versão local de packaging para expressões de licença. Git indisponível nesta cópia.

## Tothless 0.3.1

137 testes passaram com unittest e pytest, com 23 subtestes no pytest. O wheel passou pelo teste de abertura em Bash em pseudoterminal, com interrupção por tecla, redimensionamento e cadastro de projeto. A linha do Oh My Posh no perfil real foi reconhecida e restaurada em memória sem escrita. O GIF usa os mesmos quadros do terminal. Sem acesso DNS ao GitHub no shell, as respostas de rede e os arquivos de instalação foram simulados. WinGet, registro de fonte e PowerShell nativo ainda precisam de teste em Windows. Git e Ruff indisponíveis. Build concluído com aviso de versão de packaging.
