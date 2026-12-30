# Tothless 0.4.0 — atualização híbrida

Estratégia C escolhida. Especificação aprovada.

## Experiência

- `tl update` mostra origem, versão instalada e candidata, novidades e destinos antes da confirmação. No Windows oferece o próprio Windows, uma distribuição WSL selecionada ou ambos. No Ubuntu e dentro do WSL atua localmente.
- `tl update --check` consulta sem instalar. `tl update --all` no Windows seleciona Windows e WSL com confirmação. Pedir a distribuição quando houver mais de uma. Nunca incluir distribuições desconhecidas automaticamente.
- `tl update --rollback` oferece a versão anterior verificada por destino. `tl changelog` mostra notas disponíveis, inclusive as empacotadas localmente.
- Painel usa o último resultado de consulta em cache com data. Nenhum acesso à rede ao abrir o shell ou o painel. Durante a atualização, exibir progresso e a dupla Tothless e Snow, respeitando saída sem cores e movimento reduzido.

## Origens

Usar uma pasta dist configurada explicitamente ou registrada pelo instalador e um repositório GitHub Releases identificado por proprietário e nome. Não confiar automaticamente no diretório de trabalho. Sem repositório configurado, operar localmente. Com origens disponíveis, oferecer a maior versão estável compatível, indicando a origem. Se as origens divergirem nos bytes da mesma versão, bloquear e explicar. Sem rede, sinalizar a consulta incompleta e oferecer o pacote local verificado.

Validar nome, versão, compatibilidade, conteúdo do wheel e SHA-256 contra manifesto local gerado no build ou digest publicado pela origem remota configurada. O hash verifica integridade e não substitui a confiança na origem. Não executar código do projeto baixado durante a descoberta.

## Aplicação e recuperação

A versão 0.3.1 ainda não reconhece update. Distribuir uma transição inicial pelos instaladores e pelo wheel local com instruções para PowerShell e Bash. Registrar a origem e preservar uma cópia recuperável antes da troca. Se não for possível recuperar a instalação anterior com segurança, parar antes de alterar o destino.

Usar um processo auxiliar fora dos arquivos substituídos, liberar o executável no Windows, preparar e testar a versão em ambiente privado e validar versão e ajuda após a troca. Manter lançadores, atalhos, projetos, temas e perfis. Não executar a configuração do ambiente. Em operação dupla preparar ambos antes de trocar, exigir a mesma versão e pacote e tentar reverter o primeiro se o segundo falhar. Informar resultado por destino e recuperação pendente em caso de interrupção.

## Aceitação

Testar origem local, remota simulada, indisponibilidade de rede, pacote corrompido, mesma versão, cancelamento, múltiplas distribuições, falha parcial, rollback e preservação de dados em instalações temporárias. Verificar a transição inicial e documentar limitações dos testes nativos. Sem publicação ou alteração dos ambientes reais nesta etapa.

## Evolução visual em 0.5.0

O protocolo transacional, a validação de manifesto/SHA-256 e a restrição de dependências inalteradas (`Requires-Dist`) permanecem idênticos. A apresentação por etapas, o seletor unificado de destinos, a aba *Atualização* no painel e a animação da dupla em quadrantes `2×2` seguem [Tothless 0.5.0 — Design System, painel unificado e mascotes](2026-12-30-tothless-0.5-design.md).
