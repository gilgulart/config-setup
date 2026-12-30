# Inventário de referência

Ubuntu 24.04 x86-64 no WSL2. Aprovação de substituições ocorre por arquivo no destino.

| Componente | Dados portáveis | Exclusões |
|---|---|---|
| Neovim 0.13 | init.lua, lazy-lock.json, 10 plugins, Pyright e ripgrep | caches, histórico e binários |
| [Herdr](https://github.com/herdrdev/herdr-app) | settings.json, keys.json, layouts main, terminals e win98 | dados, sockets, sessões, telemetria e alias herdr-br |
| WSLg | fontes locais da correção ABNT2 para compilação opcional | biblioteca binária e caminhos da máquina |
| Bash e Git | inicialização de ferramentas | identidade, histórico e credenciais |
| Node | NVM, referência Node 26.15.1 | cache e módulos globais sem revisão |
| Codex | CLI 0.180.0, referência Superpowers 522986dabe61efd8bee711a6ffe30df679cf6195 e ECC 2.2.3 | autenticação, sessões, confiança e configuração global bruta |

Fontes de distribuição para revisão incluem [Neovim](https://github.com/neovim/neovim/releases), [NVM](https://github.com/nvm-sh/nvm), [Codex](https://github.com/openai/codex), [Superpowers](https://github.com/obra/superpowers) e [ECC](https://github.com/affaan-m/everything-claude-code). A existência de um instalador não autoriza executar scripts remotos sem verificação.
