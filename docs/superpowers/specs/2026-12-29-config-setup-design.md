# Config Setup em Python

A arquitetura e os três ambientes foram aprovados. O escopo detalhado abaixo é uma proposta para revisão.

## Objetivo

Reproduzir o ambiente de desenvolvimento de Gilbe em uma máquina nova e manter máquinas existentes sincronizadas. O sistema operacional já deve estar instalado. A proposta é distribuir o CLI como pacote Python com configurações versionadas e um comando de instalação por plataforma.

## Alternativas consideradas

Python foi escolhido pelo usuário para o CLI. Permite compartilhar as regras de configuração entre os três ambientes. A alternativa em Go facilitaria distribuir executáveis independentes. Scripts completos em Bash e PowerShell duplicariam regras de detecção e validação.

## Instalação proposta

Usar Python 3.12 ou superior e declarar o comando `setup` em `pyproject.toml`. Um instalador curto em Bash ou PowerShell verifica o interpretador e o suporte a `venv`, oferece instalar pré-requisitos ausentes via APT ou WinGet com autorização e cria um ambiente virtual exclusivo do CLI por usuário. Instalar nele o pacote e as dependências com versões verificadas. Expor o comando no PATH do usuário sem exigir ativação manual. O CLI deve continuar funcionando quando o usuário alternar ambientes virtuais de projetos.

No modo híbrido iniciado pelo Windows, preparar a mesma versão do CLI separadamente no Windows e na distribuição escolhida. Verificar as versões antes de aplicar alterações. Para uso direto dentro do Ubuntu, basta a instalação Linux.

## Ambientes

A primeira versão será validada em x86-64, com Ubuntu 24.04 e Windows 11. Arquiteturas sem artefatos validados devem receber diagnóstico antes de qualquer instalação.

| Cenário | Execução e responsabilidade |
| --- | --- |
| Ubuntu nativo | CLI Python local, APT, Bash e arquivos do usuário Linux |
| Windows nativo | CLI Python local, WinGet, PowerShell e diretórios do perfil Windows, independente de WSL |
| Windows com Ubuntu no WSL2 | O usuário escolhe a distribuição no Windows. O CLI usa wsl.exe para invocar o CLI Python instalado nela. Também pode ser executado diretamente no Ubuntu para gerenciar apenas a distribuição |

No Windows, detectar WSL não deve mudar o destino automaticamente. No modo híbrido, separar os planos do Windows e da distribuição. Manter editor, terminal de desenvolvimento, Node e Codex no Linux por padrão. Informar como habilitar WSL2 e instalar Ubuntu quando ausentes. A primeira versão não habilita virtualização nem reinicia o sistema.

O perfil padrão propõe os seis módulos no destino de desenvolvimento. No híbrido, isso inclui Git e Bash na distribuição. O Windows apenas verifica os pré-requisitos e inicia a execução. Instalações no host exigem uma seleção separada.

## Operação

O nome provisório do comando é `setup`. Sem argumentos em terminal interativo, mostrar destino, perfil, seleção por teclado, prévia e confirmação. Oferecer saída textual sem depender de cores. Em automação exigir destino explícito no Windows e confirmação por opção para escrita. Usar o mesmo planejamento nos dois modos.

1. `detect` identifica sistema, arquitetura, WSL e recursos disponíveis. `scan` lista versões, caminhos e configurações reconhecidas sem copiar conteúdo. `doctor` verifica pré-requisitos.
2. `plan` compara o perfil com a máquina e explica cada alteração, conflito ou incompatibilidade. Esses comandos são somente leitura.
3. `install` aplica o plano completo ou de um módulo e suas dependências. Verificar o resultado de cada ação. Em falha, interromper, informar o que mudou e permitir nova execução.
4. `restore` recupera arquivos gerenciados de um backup selecionado após prévia. O backup registra também arquivos antes ausentes. Não desfaz instalações de pacotes.

Reservar atualização em massa, exportação automática de configurações, sincronização contínua, Docker e personalização ampla do desktop para entregas seguintes.

## Configuração e módulos

Usar YAML versionado, com precedência de base comum, cenário, perfil e ajustes locais ignorados pelo Git, nessa ordem. Validar chaves, versões, dependências e destinos antes da execução. Identificar módulos por nome. Ajustes de máquina devem substituir apenas campos declarados. Evitar caminhos absolutos de origem, nomes de usuário fixos e comandos arbitrários no YAML.

O primeiro conjunto cobre Git, shell, Node, Neovim, Herdr e Codex. Verificar a disponibilidade oficial por plataforma antes de implementar cada instalador. Quando faltar suporte, apresentar a limitação e bloquear o módulo solicitado sem instalar substitutos. Permitir revisar a seleção.

- **Shell e Git.** Gerenciar blocos identificados e preservar personalizações externas. Manter identidade Git local. No Ubuntu utilizar NVM para Node. No Windows usar uma instalação nativa de Node.
- **Neovim.** Importar após revisão o init.lua e lazy-lock.json da máquina de referência. Resolver o diretório de configuração da plataforma. Incluir Pyright, ripgrep e dependências dos plugins. Validar o carregamento sem interface gráfica.
- **Herdr.** Migrar preferências, atalhos e layouts revisados. Excluir sessões e telemetria. O alias herdr-br é dispensável. Oferecer a correção ABNT2 somente no WSLg por opção explícita. Revisar o inicializador e os fontes xkb_abnt2_shim.c e .map antes de recompilar localmente. Restringir o carregamento da biblioteca ao processo do Herdr.
- **Codex.** Instalar o CLI e oferecer regras globais, Superpowers e ECC com versões registradas. Mesclar apenas opções revisadas. A autenticação é individual em cada máquina. Excluir credenciais, histórico, sessões e decisões de confiança.

A referência inicial é o Ubuntu atual. Revisar localmente ~/.config/nvim/{init.lua,lazy-lock.json}, ~/.config/herdr-app/{settings.json,keys.json,layouts/}, ~/.local/bin/herdr-app, ~/.codex/AGENTS.md e opções permitidas de ~/.codex/config.toml. Extrair do Bash apenas a inicialização das ferramentas. Começar com Git e PowerShell sem personalizações adicionais. Apresentar o inventário de preferências antes de incluí-las no pacote versionado.

## Segurança e reprodutibilidade

Fixar versões dos artefatos gerenciados quando disponíveis e verificar integridade dos downloads. Registrar versões efetivas dos pacotes de sistema. Mostrar divergências e evitar downgrades silenciosos. Usar privilégios elevados apenas nas operações que precisarem deles, com autorização. Não executar instaladores remotos sem verificação.

Antes de substituir arquivos, identificar conflitos, pedir autorização e salvar cópias locais com acesso restrito fora do repositório. Recusar destinos inesperados por links simbólicos. Nunca registrar conteúdo sensível em logs ou relatórios. A execução seguinte deve preservar mudanças externas e não duplicar entradas.

Registrar no backup o estado anterior e o resumo criptográfico do conteúdo aplicado. Comparar o estado atual com a última aplicação antes de instalar ou restaurar. Tratar arquivos existentes sem registro e com conteúdo divergente como conflitos. A confirmação geral não autoriza sobrescrever ou remover alterações locais. Exigir decisão por arquivo em modo interativo e interromper antes da escrita em automação se houver conflito. Preservar cópia das alterações autorizadas antes de restaurar.

## Entregas e aceitação

1. Validar detecção e planos em testes Python com casos dos três cenários, inclusive Windows com WSL instalado e destino nativo selecionado. Confirmar que nenhuma operação de leitura escreve no ambiente.
2. Validar instalação e restauração de um arquivo em diretório temporário, incluindo conflito, falha e segunda execução sem mudanças.
3. Integrar os módulos e testar em máquinas descartáveis de cada cenário. Verificar que o destino vizinho permanece intacto. Validar no WSLg a digitação de ç, acentos e combinações com AltGr quando a correção estiver ativa.
4. Executar testes, lint e build do pacote wheel. Instalar o wheel em ambientes virtuais limpos e validar o comando em Ubuntu, Windows e WSL2. Documentar instalação, perfis, limitações, recuperação e resultados reais no README. Distinguir testes simulados dos executados em cada sistema.

A escolha de bibliotecas Python, estrutura interna e formato dos testes fica a cargo da implementação, priorizando poucas dependências.
