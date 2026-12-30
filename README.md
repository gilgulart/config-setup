# Tothless

[Manual de marca 0.5.0 em PDF](docs/marca.pdf) · [Versão editável](docs/marca.md)

CLI em Python 3.12+ para reproduzir o ambiente de desenvolvimento em Ubuntu 24.04, Windows 11 e Ubuntu 24.04 no WSL2, em x86-64. A versão 0.5.0 cobre as ferramentas de desenvolvimento e as preferências descritas no [inventário](docs/inventory.md).

O comando principal é `tothless` nos três ambientes. Os instaladores também oferecem `tl` quando disponível. Se houver conflito, use o nome completo. Para verificar a resolução sem executar o atalho, use `Get-Command tl -All` no PowerShell ou `type -a tl` no Bash. Aliases definidos na sessão interativa podem ter precedência sobre o arquivo instalado.

No painel, Tothless e Snow ficam imóveis durante a navegação. As reações aparecem ao final de operações. Veja [Tothless e Snow em movimento](docs/tothless-0.5-mascotes.gif) ou [experimente no terminal](docs/terminal.md) com `tothless mascot` ou `tl mascot`. A demonstração não aplica alterações. Os caminhos internos de backup e o módulo Python config_setup foram mantidos para preservar a compatibilidade.

## Instalação

Baixe o projeto e execute a partir da raiz. Os instaladores criam um ambiente virtual privado e usam uv quando disponível ou pip. A instalação completa requer internet. Revise os pedidos de instalação do Python e alteração do PATH. Abra outro terminal se necessário.

No Ubuntu ou dentro da distribuição WSL2, execute

```bash
./install.sh
tothless detect
tothless plan
```

No Windows, evite o comando antigo, que pode iniciar o script de garantia da Lenovo. Execute no PowerShell sem elevação

```powershell
.\install.ps1
tothless detect --target windows
tothless plan --target windows
```

No modo híbrido, instale a mesma versão do CLI nos dois lados. Consulte `wsl.exe --list --verbose`. Se não houver Ubuntu 24.04, use `wsl.exe --list --online`, escolha a distribuição e faça a instalação com `wsl.exe --install -d Ubuntu-24.04`. Conclua a criação do usuário e instale o CLI dentro do Ubuntu. Substitua o nome abaixo pelo nome instalado.

```powershell
tothless plan --target wsl --distro Ubuntu-24.04
```

O destino WSL usa o CLI em `~/.local/bin/tothless` dentro da distribuição. Passe caminhos de arquivos Linux a `--local`. Para gerenciar apenas o Ubuntu, execute o CLI diretamente nele.

## Painel e projetos

Abra `tl` em um terminal interativo. As teclas **1** a **5** abrem Início, Aparência, Ambiente, Terminal e Atualização. **Esc** volta um nível e **Q** sai na raiz. Em Aparência, use ↑↓ para escolher o campo, ←→ para ajustar e Enter para revisar. Em Ambiente, use Espaço para marcar módulos. Sem marcações, Enter revisa o módulo sob o cursor.

Na aba Início, use **N** para cadastrar uma pasta, **P** ou **/** para buscar, **F** para alternar favorito e **Enter** para abrir no Neovim. **E** abre a configuração, **D** faz o diagnóstico local, **T** abre a aparência e **Q** sai. Os favoritos aparecem primeiro no painel. O cadastro local fica em `~/.config-setup/projects.json`. Remover o cadastro preserva a pasta.

```bash
tl projects add . meu-projeto
tl projects search meu
tl projects favorite meu-projeto
tl open meu-projeto
tl projects remove meu-projeto
```

## Integração com o terminal

Atualizar o pacote mantém os perfis como estão. Ative as integrações separadamente no PowerShell do Windows e no Bash do Ubuntu ou WSL. Use `tl startup` ou **B** para escolher as boas-vindas, `tl prompt` ou **R** para o prompt e `tl appearance` ou **T** para o tema. A configuração de boas-vindas usa o ambiente virtual criado pelos instaladores do projeto.

```bash
tl startup demo
tl startup animated --preview
tl startup animated
tl startup compact
tl startup static
tl startup off
tl prompt on --preview
tl prompt on
tl prompt restore
```

O modo animado sorteia uma das quatro ações de dois segundos em pixel art 32-bit. Veja como [usar Sixel ou Unicode](docs/terminal.md). Digitar interrompe o movimento. O modo compacto exibe três linhas com o ambiente, o aviso de atualização em cache quando disponível e até três projetos recentes. Use `tl startup demo` para ver as oito cenas sem modificar o perfil. A animação requer pelo menos 40 colunas e 15 linhas.

O estático evita movimento. O desligado remove o bloco da saudação. Abra uma nova aba após confirmar. Para evitar sessões duplicadas, o shell exporta `TOTHLESS_STARTED`. A integração ignora entrada ou saída redirecionada e CI. No Windows a política local precisa permitir carregar o perfil do PowerShell.

Em `tl prompt on`, o CLI oferece instalar o Starship e, separadamente, JetBrainsMono Nerd Font Mono quando ausentes. Se detectar uma linha simples do Oh My Posh no PowerShell, escolha 1 para manter ou 2 para migrar. A migração comenta a linha e cria backup. Use `tl prompt restore` para reativá-la. Inicializações complexas ficam intactas.

O Windows usa WinGet para Starship. Ubuntu e WSL usam o binário da release oficial em `~/.local/bin`. O download da fonte é da release de Nerd Fonts. Os arquivos baixados diretamente são verificados pelo SHA-256 publicado na API do GitHub. As instalações têm confirmação separada e permanecem após restaurar o prompt. No Windows pode ser necessário entrar novamente na conta para reconhecer a fonte. Para o Windows Terminal com WSL, instale a fonte no Windows e selecione em `tl appearance`. O modo `--preview` não instala dependências e pode indicar pré-requisitos ausentes.

O Tothless conserva seções personalizadas do arquivo `~/.config/starship.toml` e usa a paleta ativa nas seções gerenciadas. Um formato próprio do Starship pode ocultar módulos. A opção `restore` remove os blocos do prompt e mantém inicializações anteriores do usuário. Para recuperar um arquivo inteiro, revise o backup indicado na aplicação com `tl restore ID`. Cada operação aceita `--preview` ou `--yes`. Conflitos exigem confirmação interativa.

No painel colorido, **Esc** volta da busca ou do seletor e **Q** encerra o painel, restaurando a tela do shell. Cadastro, favoritos e saída do Neovim retornam ao painel. Use `TOTHLESS_MOTION=off` para desativar piscadas. Sem cor, a interface usa texto corrido.

## Atualizações

### Primeira transição da 0.3.1

Use a pasta de uma distribuição confiável da 0.4.0 com `upgrade.py`, `src/` e `dist/`. O ZIP inclui o wheel e seu manifesto. Para um clone do Git sem artefatos, gere o pacote conforme a seção de desenvolvimento. Execute na raiz do projeto em cada ambiente existente. Também é possível executar novamente o instalador do destino.

No PowerShell, inclusive quando a política bloqueia o instalador em uma pasta do WSL, execute

```powershell
& "$env:LOCALAPPDATA\tothless\venv\Scripts\python.exe" -I .\upgrade.py
```

No Ubuntu ou WSL, execute

```bash
~/.local/share/tothless/venv/bin/python -I ./upgrade.py
```

Confira a origem local, confirme a atualização e valide com `tl --version`. A transição usa a pasta `dist/` ao lado do script, sem rede. O script registra as origens após sua confirmação. Uma instalação nova usa os instaladores normais.

### Uso diário

| Comando | Efeito |
| --- | --- |
| `tl update --check` | Consulta a versão e valida o pacote sem instalar. Guarda a data e a versão para o painel. |
| `tl update` | Mostra origem, notas e versões e pede confirmação. No Windows oferece Windows, WSL ou ambos. |
| `tl update --offline` | Usa apenas a pasta local registrada. |
| `tl update --all --distro Ubuntu-24.04` | Iniciado no Windows, prepara a mesma versão para Windows e a distribuição indicada. |
| `tl update --distro Ubuntu-24.04` | Iniciado no Windows, seleciona apenas a distribuição indicada. |
| `tl update --rollback` | Oferece recuperar a instalação anterior verificada. Também aceita seleção de destino. |
| `tl changelog` | Exibe as notas instaladas, sem rede. |

O painel usa o resultado da última consulta local. Para mudar de origem, use por exemplo `tl update --dist /home/usuario/config-setup/dist --repo gilgulart/config-setup --save-source`. Use caminhos absolutos. Sem `--save-source`, as opções valem para uma consulta. As preferências ficam em `~/.config/tothless/update.json`. Uma operação iniciada pelo Windows usa as origens do Windows para os dois destinos.

O atualizador compara versões estáveis X.Y.Z entre os pacotes locais com manifesto e as últimas 100 releases públicas do [repositório do projeto](https://github.com/gilgulart/config-setup/releases). Em falha de rede ele avisa e tenta usar a pasta local. A API pública não acessa releases privadas. Pacotes da mesma versão com hashes divergentes bloqueiam a atualização. Use apenas pastas e repositórios confiáveis. SHA-256 detecta divergências e não autentica o autor.

### Recuperação

O auxiliar exige o ambiente virtual marcado pelo instalador. Testa versão e ajuda antes e depois da troca. Somente `config_setup` e seus metadados são trocados. Mudanças de dependências e lançadores exigem revisão do instalador. A versão anterior fica na pasta `updates/` ao lado de `venv/`. Mantenha espaço para os backups locais. A operação dupla tenta desfazer as trocas se um destino falhar. Confira ambos os lados após uma interrupção.

Se houver uma operação pendente, encerre os processos de atualização antes de repetir o comando da primeira transição com `--recover` no ambiente afetado. Confira o identificador antes de confirmar. Voltar à 0.3.1 também remove o comando `tl update`. Nesse caso, use `upgrade.py` para retornar à 0.4.0.

### Gerar uma versão local

Com Python 3.12+ e setuptools 77+, atualize a versão em `pyproject.toml` e `src/config_setup/cli.py`, revise `src/config_setup/CHANGELOG.md` e execute `python3 build_release.py`. No Windows, use `py -3.12 build_release.py`. O build gera o wheel, o arquivo de mesmo nome com extensão `.sha256` e o ZIP em `dist/`, ignorado pelo Git. O script não publica. Para disponibilizar uma versão via GitHub, o responsável pela publicação deve usar uma release estável com tag `vX.Y.Z` e o mesmo wheel local como ativo com digest SHA-256.

## Aparência

Em `tl theme`, use ↑↓ para navegar, ←→ para ajustar e Enter para revisar. Esc cancela a seleção. A troca é manual e persiste até nova aplicação ou restauração. A atualização do CLI preserva o visual atual.

| Tema | Identificador | Fundo | Destaque | Opacidade sugerida |
| --- | --- | --- | --- | --- |
| Mata Noturna | `mata-noturna` | #0D1117 | #4ADE96 | 78% |
| Nebulosa | `nebulosa` | #151327 | #C4A1FF | 78% |
| Café | `cafe` | #211916 | #FFBD89 | 78% |
| Minimalista Escuro | `minimalista-escuro` | #101112 | #B7D8CB | 100% |
| Minimalista Claro | `minimalista-claro` | #FAFAF8 | #20594B | 100% |

```bash
tl theme list
tl theme preview minimalista-claro
tl theme apply minimalista-escuro
tl theme restore
```

A prévia lista os arquivos e conflitos sem gravar. Confira cada conflito antes de confirmar. A restauração recupera os arquivos inteiros do backup anterior, inclusive configurações compartilhadas com outros perfis. Reabra os aplicativos afetados. A automação com `--yes` para diante de conflitos.

O Tothless aplica as cores ao próprio CLI, ao Neovim, ao Herdr e ao prompt via [Starship](https://starship.rs/) após ativação com `tl prompt on`. Para personalizar o prompt e a fonte, instale separadamente o Starship e uma [Nerd Font](https://www.nerdfonts.com/) compatível (JetBrainsMono Nerd Font Mono ou FiraCode Nerd Font). Sem essas fontes, mantém a família atual. O emulador Linux conserva o fundo e a opacidade. O acrílico é configurado no Windows Terminal e vem desativado nos dois minimalistas.

No PowerShell, use o destino Windows para os perfis PowerShell. Para sincronizar o Windows Terminal com a distribuição, use a mesma versão do Tothless nos dois lados e repita o destino ao restaurar. Uma execução local no WSL preserva o Windows.

```powershell
tl theme preview minimalista-claro --target windows
tl theme apply minimalista-claro --target wsl --distro Ubuntu-24.04
tl theme restore --target wsl --distro Ubuntu-24.04
```

## Uso

Use `tothless` para abrir o painel e `tothless setup` para selecionar módulos pelo teclado. A automação exige um comando e, no Windows, destino explícito. Exemplos para o Ubuntu

```bash
tothless scan
tothless doctor
tothless plan --module neovim
tothless install --module neovim --elevate
tothless plan --module codex --rules --skills
tothless plan --module herdr --abnt2
tothless restore ID_DO_BACKUP
```

- `detect` identifica o ambiente. `scan` lista caminhos e versões quando disponíveis. `doctor` verifica o gerenciador, os comandos esperados e a compatibilidade do Neovim.
- `plan` mostra comandos, arquivos e bloqueios. `install` repete a prévia e pede confirmação. Repita `--module` para combinar módulos. A opção `--elevate` permite usar sudo para APT ou executar WinGet. A autorização do sistema pode ser necessária.
- `--yes` confirma a operação em automação. Conflitos exigem autorização interativa por arquivo. Em falha, confira `scan` e refaça a prévia. No Windows, o Tothless relê o PATH do sistema e do usuário antes do inventário e após cada instalação. O terminal que iniciou o CLI pode precisar ser reaberto para reconhecer novos comandos.
- `restore` recebe o ID exibido pela aplicação. Os manifestos ficam em `~/.config-setup/<id>/manifest.json`. A restauração cobre o conteúdo dos arquivos, inclusive a remoção dos criados. Pacotes, diretórios, skills instaladas e alterações feitas pelos instaladores do CLI ficam fora da restauração. Proteja os backups locais, pois podem conter dados anteriores.
- `--no-color` fornece saída simples. A opção `--version` mostra a versão do CLI.

## Adaptação por máquina

O [perfil padrão](src/config_setup/profiles/default.yaml) combina base, cenário e perfil. Crie um arquivo local ignorado pelo Git, por exemplo `local.yaml`, e use `tothless plan --local local.yaml`. Os campos permitidos por módulo são `enabled` e `requires`. Dependências adicionais são cumulativas.

```yaml
modules:
  herdr:
    enabled: false
  codex:
    requires: [git]
```

| Módulo | Comportamento |
| --- | --- |
| git e shell | Git, Bash no Linux ou PowerShell no Windows. Identidade Git permanece local. |
| node | NVM e Node 26.15.1 quando ausentes no Linux. Node LTS via WinGet no Windows. |
| neovim | Requer Git e Node. Inclui ripgrep, Pyright, init.lua e lazy-lock.json. Em Linux instala [Neovim 0.11.5](https://github.com/neovim/neovim/releases/tag/v0.11.5) com verificação SHA-256. Se houver versão anterior a 0.11.3, interrompe para revisão. |
| herdr | Instale o [Herdr Desktop](https://github.com/herdrdev/herdr-app) antes de aplicar o módulo. Se herdr-app estiver ausente, o menu permite continuar com os outros módulos após confirmação. A automação, o plano explícito e os módulos que dependem do Herdr continuam bloqueados até ajustar a seleção. Inclui preferências, teclas e layouts. |
| codex | Instala o CLI por npm. Com --rules oferece o AGENTS.md revisado. Com --skills instala as pastas de skills do Superpowers e ECC em revisões fixadas. Preserva diretórios existentes. O plugin completo do ECC e o login são configurados separadamente. |

O primeiro carregamento do Neovim pode baixar plugins e compilar parsers do Treesitter. O módulo neovim verifica CC, cc, gcc, clang, cl e zig pelo PATH. Na ausência de compilador, oferece GCC pelo WinLibs POSIX UCRT no Windows e build-essential no Ubuntu e WSL. Após instalar, abra um terminal novo e reinicie o Neovim para compilar os parsers. Use :TSInstallInfo para conferir as linguagens. No WSLg, use `--abnt2` apenas se necessário. Essa opção compila a biblioteca local e adiciona uma função Bash para iniciar o Herdr. Abra um novo Bash para usá-la. O alias herdr-br não é necessário.

## Desenvolvimento e validação

```bash
uv sync
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv build
```

O lock ainda precisa ser gerado e revisado com acesso ao índice. Para diagnóstico offline no Ubuntu com PyYAML disponível, use `PYTHONPATH=src python3 -m config_setup plan` e `PYTHONPATH=src python3 -m unittest discover -s tests`. A interface alternativa por argumentos dispensa Typer e Questionary. O menu de módulos exige as dependências completas.

Consulte o [plano](docs/superpowers/plans/2026-12-29-config-setup.md), a [especificação](docs/superpowers/specs/2026-12-29-config-setup-design.md) e o [registro de validação](docs/validation.md).

### Tree-sitter no Windows

A partir da versão 0.1.8, o init.lua gerado para Windows ativa `shellslash` antes de carregar os plugins. Essa opção global do Neovim usa barras normais na expansão de nomes e ativa a conversão de caminhos para cmd.exe no Tree-sitter. Para aplicar, feche o editor, execute `tl install --target windows --module neovim` e reabra o Neovim. Confira os parsers com `:TSInstallInfo`. Ubuntu e WSL mantêm o arquivo anterior.
