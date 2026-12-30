# Config Setup Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [x]`) syntax for tracking.

**Goal:** Reproduzir o ambiente de desenvolvimento com uma prévia verificável de cada alteração.

**Architecture:** Um núcleo Python gera um plano compartilhado pela interface interativa e pela automação. Adaptadores isolam os comandos locais e a distribuição WSL escolhida.

**Tech Stack:** Python 3.12+, Typer, Rich, Questionary, Pydantic, PyYAML, uv, pytest e Ruff.

**Spec:** [Especificação](../specs/2026-12-29-config-setup-design.md)

## Global Constraints

- Ubuntu 24.04, Windows 11 e Ubuntu no WSL2, inicialmente x86-64.
- Não copiar credenciais, sessões, históricos ou confiança local. Nunca registrar conteúdo de arquivos em relatórios.
- Leituras sem gravação. Autorizar elevação separadamente. Sem commits ou push.
- Em cada etapa, executar primeiro o teste que demonstra a falha, implementar e repetir o teste. Registrar bloqueios e distinguir simulação de execução real.

## Review Focus

- Windows com WSL disponível deve permitir destino nativo independente.
- Uma distribuição ausente deve impedir alterações no host.
- Um perfil inválido deve falhar antes de criar backups ou executar instaladores.
- Uma mudança local posterior à prévia deve impedir sobrescrita automática.
- Um link simbólico em diretório intermediário deve impedir escrita fora do destino.

### 1. Inventário sem alterações

- [x] Criar tests/test_detect.py com dados simulados dos três ambientes, Windows com WSL instalado, distribuição ausente e arquitetura incompatível. Executar com python3 -m unittest discover -s tests.
- [x] Implementar detect() em src/config_setup/system.py e scan(target) em inventory.py. Restringir a coleta a caminhos e versões dos seis módulos. Usar argumentos separados ao chamar wsl.exe e validar a distribuição pela lista local.
- [x] Comparar o inventário real no Ubuntu com o levantamento inicial e verificar que arquivos de configuração temporários permanecem intactos.

### 2. Perfil e prévia

- [x] Em tests/test_plan.py cobrir perfil inválido, dependências circulares, ajustes locais e ausência de ações numa máquina já configurada.
- [x] Criar profiles/default.yaml e src/config_setup/profile.py. Validar com Pydantic e mesclar base, cenário, perfil e ajustes locais. Excluir ajustes e ambientes virtuais em .gitignore.
- [x] Implementar plan(target, profile, inventory) em planner.py. Listar dependências em ordem, conflitos, versões e módulos indisponíveis. Conferir que nenhuma ação é executada durante a prévia.

### 3. Arquivos e recuperação

- [x] Em tests/test_files.py simular links intermediários, edição após a prévia, interrupção parcial, arquivo inicialmente ausente e restauração repetida.
- [x] Em src/config_setup/files.py implementar apply e restore com verificação de destino e conteúdo antes da escrita, backup privado, manifesto e substituição atômica. Preservar blocos externos.
- [x] Verificar em diretório temporário que a segunda aplicação não altera arquivos e que a restauração recupera os bytes originais. Bloquear conflitos em automação mesmo com confirmação geral.

### 4. Ferramentas

- [x] Registrar em docs/inventory.md as preferências permitidas e as fontes oficiais verificadas por plataforma antes de incluir arquivos. Excluir herdr-br e separar ABNT2 opcional para WSLg.
- [x] Em tests/test_modules.py simular falta de suporte, pacote já instalado, versão divergente, falha de instalador e isolamento entre host e distribuição.
- [x] Implementar adaptadores APT e WinGet em providers.py e módulos em src/config_setup/modules/. Integrar Git e shell, depois Node e Neovim com Pyright, por fim Herdr e Codex com Superpowers e ECC. Validar cada grupo separadamente.
- [x] Testar falha de integridade e exigir interrupção antes de executar downloads. Verificar versões após instalação e preservar credenciais existentes.

### 5. CLI e distribuição

- [x] Em tests/test_cli.py testar seleção por teclado, saída sem cores, cancelamento, destino explícito no Windows e execução sem terminal.
- [ ] Em src/config_setup/cli.py expor setup, detect, scan, doctor, plan, install e restore. Reutilizar o mesmo plano nos dois modos.
- [ ] Criar pyproject.toml, uv.lock, install.sh e install.ps1. Preparar ambiente isolado por usuário, verificar pré-requisitos e versões do CLI no modo híbrido. Documentar instalação, perfis, conflitos e limites no README.md.
- [ ] Executar uv sync --locked, uv run pytest, uv run ruff check ., uv run ruff format --check . e uv build. Instalar o wheel em ambientes limpos e testar os três cenários, incluindo Neovim sem interface e ABNT2 no WSLg. Registrar plataformas não verificadas.

## Estado inicial

Git não reconheceu a pasta como repositório. O Ubuntu dispõe de Python 3.12.3 e PyYAML. O acesso ao PyPI falhou por DNS. Enquanto faltarem dependências, os testes do núcleo poderão usar unittest, compatível com a descoberta do pytest.
