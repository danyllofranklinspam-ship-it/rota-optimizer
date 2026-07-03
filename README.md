# Rota Optimizer Web — API + Painel Web

Aplicação web em **FastAPI** para tratar listas diárias de entregas em Excel ou CSV.

A ferramenta recebe o ficheiro, corrige e normaliza moradas, extrai/normaliza código postal, classifica destinos como `residência` ou `comercial`, detecta entregas repetidas para o mesmo endereço e devolve:

- Tabela visual no navegador.
- Download em Excel.
- Download em JSON.
- API Swagger em `/docs`.

## Funcionalidades

- Upload de `.xlsx`, `.xls` ou `.csv`.
- Painel web em `/`.
- API em `POST /api/rotas/optimizar`.
- Download do Excel em `GET /api/rotas/{job_id}/download/xlsx`.
- Download do JSON em `GET /api/rotas/{job_id}/download/json`.
- Formato final: `código postal, endereço corrigido, residência/comercial, observação`.
- Detecção de duplicados: `Observação: X entregas para este mesmo endereço.`
- Validação Google Address Validation opcional.

## Como correr localmente

```bash
cd rota_web_app
python -m venv .venv
source .venv/bin/activate  # Mac/Linux
# .venv\Scripts\activate  # Windows
pip install -r requirements.txt
cp .env.example .env
python run.py
```

Abra:

```text
http://localhost:8000
```

Documentação da API:

```text
http://localhost:8000/docs
```


## Publicação gratuita recomendada

Para publicar sem pagar, use o Render Free Web Service. Este projecto já inclui `render.yaml` com `plan: free`, `runtime: docker`, região `frankfurt` e health check em `/health`.

Veja o guia passo a passo em `DEPLOY_FREE_RENDER.md`.

## Como publicar online com Render

1. Crie um repositório no GitHub e envie esta pasta.
2. Entre no Render.
3. Crie um **New Web Service**.
4. Ligue o repositório do GitHub.
5. O Render pode usar o `Dockerfile` ou o `render.yaml` incluído.
6. Depois do deploy, o Render gera um link público para acessar o painel web.

Variáveis opcionais:

```env
GOOGLE_MAPS_API_KEY=sua_chave_aqui
ENABLE_GOOGLE_VALIDATION=true
```

## Como publicar online com Railway

1. Crie um projecto no Railway.
2. Escolha **Deploy from GitHub repo**.
3. Seleccione o repositório com esta pasta.
4. O Railway usa o `Dockerfile` e gera o domínio público do serviço.

## Nota sobre armazenamento

Os ficheiros processados ficam em `data/jobs`. Em hospedagens sem disco persistente, os downloads podem expirar quando o serviço reiniciar. Para uso diário/profissional, configure um volume/disco persistente ou armazenamento externo como S3, Google Cloud Storage ou equivalente.

## Activar validação Google

A API funciona sem Google, usando regras internas. Para validação mais forte de morada/código postal:

1. Crie uma chave Google Maps/Address Validation.
2. Configure no ambiente:

```env
GOOGLE_MAPS_API_KEY=sua_chave_aqui
ENABLE_GOOGLE_VALIDATION=true
```

3. No painel web, marque a opção **Usar Google Address Validation**.

## Estrutura

```text
rota_web_app/
  app/
    main.py
    settings.py
    models/schemas.py
    services/excel_processor.py
    services/google_validator.py
    services/text_utils.py
    static/app.js
    static/styles.css
    templates/index.html
  data/jobs/
  Dockerfile
  docker-compose.yml
  render.yaml
  railway.json
  requirements.txt
  run.py
```
