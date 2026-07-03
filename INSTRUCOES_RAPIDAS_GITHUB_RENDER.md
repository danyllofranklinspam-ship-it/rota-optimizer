# Instruções rápidas para corrigir o erro do Render

O erro "Blueprint file render.yaml not found on main branch" aparece quando o ficheiro `render.yaml` não está na raiz do repositório GitHub, ou quando ainda não foi enviado/commitado para a branch `main`.

## Estrutura correta na raiz do GitHub

Na página principal do repositório, deve aparecer assim:

- app/
- data/
- tests/
- Dockerfile
- render.yaml
- requirements.txt
- run.py
- README.md

Não deve estar tudo dentro de uma pasta extra chamada `rota_web_app/`, a menos que no Render você coloque o caminho `rota_web_app/render.yaml`.

## Como corrigir

1. Descompacte este ZIP.
2. Entre na pasta descompactada.
3. No GitHub, abra o repositório `rota-optimizer`.
4. Clique em `Add file > Upload files`.
5. Arraste os ficheiros e pastas de dentro da pasta, não a pasta inteira.
6. Confirme que o `render.yaml` aparece na raiz do repositório.
7. Clique em `Commit changes` na branch `main`.
8. Volte ao Render e clique em `Retry`.

No Render:
- Branch: `main`
- Blueprint Path: `render.yaml`

