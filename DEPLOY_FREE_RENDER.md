# Publicar a API Web de Rotas de forma gratuita

## Opção recomendada: Render Free Web Service

Esta aplicação já está pronta para subir no Render usando o ficheiro `render.yaml` incluído.

### O que vais precisar

- Conta gratuita no GitHub
- Conta gratuita no Render
- Este projecto descompactado no computador

---

## Passo 1 — Criar o repositório no GitHub

1. Entra em https://github.com
2. Clica em **New repository**
3. Nome recomendado: `rota-optimizer-web`
4. Deixa como **Private** ou **Public**
5. Clica em **Create repository**
6. Faz upload de todos os ficheiros desta pasta, não o ZIP inteiro.

A estrutura no GitHub deve ficar assim:

```text
app/
data/
Dockerfile
README.md
render.yaml
requirements.txt
run.py
```

---

## Passo 2 — Publicar no Render

1. Entra em https://render.com
2. Faz login com GitHub
3. Clica em **New**
4. Escolhe **Blueprint**
5. Selecciona o repositório `rota-optimizer-web`
6. Confirma que o Render encontrou o ficheiro `render.yaml`
7. Clica em **Apply / Deploy Blueprint**

O Render vai criar um serviço web gratuito com:

```yaml
plan: free
runtime: docker
region: frankfurt
healthCheckPath: /health
```

---

## Passo 3 — Aceder ao link público

Depois do deploy terminar, o Render vai gerar um link parecido com:

```text
https://rota-optimizer-web.onrender.com
```

Abre esse link no navegador. Vais ver o painel web para enviar o Excel.

A documentação da API fica em:

```text
https://rota-optimizer-web.onrender.com/docs
```

---

## Variáveis de ambiente

Para usar a versão gratuita, não precisas configurar Google Maps.

Deixa assim:

```env
ENABLE_GOOGLE_VALIDATION=false
GOOGLE_MAPS_API_KEY=
```

Quando quiseres activar validação avançada de moradas, coloca:

```env
ENABLE_GOOGLE_VALIDATION=true
GOOGLE_MAPS_API_KEY=sua_chave_google_aqui
```

Atenção: Google Maps/Address Validation pode ter cobrança dependendo do uso.

---

## Limitações do plano gratuito

- O serviço pode “dormir” depois de ficar parado.
- Quando acorda, o primeiro acesso pode demorar cerca de 1 minuto.
- Os ficheiros processados ficam guardados localmente e podem ser apagados quando o serviço reiniciar.
- Para uso diário, o fluxo recomendado é: enviar Excel, processar e descarregar logo o resultado.
- Para uso profissional com histórico permanente, será necessário storage externo ou plano pago.

---

## Teste rápido depois de publicado

1. Abre o link público.
2. Envia um ficheiro `.xlsx`.
3. Aguarda o processamento.
4. Faz download do Excel corrigido.
5. Abre `/docs` para testar a API directamente.

