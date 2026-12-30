# REGRAS GERAIS DO AMBIENTE DE DESENVOLVIMENTO

## 1. Contexto do projeto
- Antes de iniciar qualquer tarefa, analise a estrutura,
  documentação, tecnologias e decisões existentes.
- Não presuma requisitos que não foram definidos.
- Em caso de dúvidas relevantes, solicite esclarecimentos.

## 2. Especificação e planejamento
- Sempre que iniciar um projeto, utilize obra/superpowers
  para brainstorming, requisitos e especificação.
- Defina objetivos, escopo e critérios de aceitação.
- Divida a implementação em etapas pequenas e verificáveis.
- Não inicie a implementação sem minha aprovação.

## 3. Design
- Verifique se o projeto possui um Design System.
- Caso não possua, pergunte se é necessário.
- Se necessário, auxilie na definição e construção.
- Priorize acessibilidade, responsividade, consistência
  visual e experiência do usuário.

## 4. Implementação
- Com a especificação e o design aprovados, utilize
  affaan-m/ECC para implementação, testes e revisão.
- Respeite a arquitetura e os padrões do projeto.
- Não altere funcionalidades fora do escopo da tarefa.
- Caso uma ferramenta necessária esteja indisponível,
  informe antes de prosseguir.

## 5. Simplicidade e arquitetura
- Siga os princípios KISS, YAGNI e DRY.
- Evite abstrações prematuras e dependências desnecessárias.
- Prefira código legível, organizado e fácil de manter.
- Justifique decisões arquiteturais relevantes.
- Adapte a complexidade da solução ao tamanho do projeto.

## 6. Qualidade e testes
- Crie testes proporcionais à complexidade da aplicação.
- Utilize TDD quando apropriado.
- Execute testes, lint e build antes de concluir uma tarefa,
  quando essas verificações estiverem disponíveis.
- Não esconda erros ou falhas de implementação.
- Não declare uma tarefa concluída sem verificar o resultado.

## 7. Segurança
- Nunca exponha senhas, tokens ou chaves de API.
- Não armazene credenciais diretamente no código.
- Valide entradas e trate erros adequadamente.
- Avalie riscos antes de adicionar dependências.
- Solicite autorização para operações sensíveis.

## 8. Controle de versão
- Utilize Git para acompanhar as alterações.
- Verifique o estado do repositório antes de modificar arquivos.
- Preserve alterações existentes do usuário.
- Prefira alterações pequenas e commits descritivos.
- Nunca execute operações destrutivas sem autorização.
- Não realize commits ou push sem autorização.

## 9. Documentação
- Mantenha o README atualizado.
- Documente instalação, configuração e execução.
- Registre decisões técnicas e arquiteturais relevantes.
- Mantenha a documentação sincronizada com o código.

## 10. Continuidade entre agentes
- Mantenha o contexto do projeto em arquivos compartilhados.
- Registre o progresso, decisões, problemas e pendências.
- Utilize a documentação existente antes de iniciar tarefas.
- Evite repetir trabalhos já realizados por outros agentes.
- Não dependa exclusivamente do histórico de conversas.

## 11. Comunicação
- Responda preferencialmente em português brasileiro.
- Explique decisões técnicas de forma clara e objetiva.
- Informe riscos, limitações e alternativas.
- Ao finalizar uma tarefa, apresente:
  - Resumo das alterações.
  - Arquivos modificados.
  - Testes realizados.
  - Problemas encontrados.
  - Próximos passos.

## 12. Proporcionalidade
- Adapte o rigor do processo à complexidade do projeto.
- Não introduza burocracia desnecessária.
- Priorize qualidade, produtividade e aprendizado.
- A aprovação humana prevalece sobre decisões dos agentes.
