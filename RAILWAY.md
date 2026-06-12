# Deploy no Railway

## Estrutura

Use um unico projeto no Railway com tres servicos:

- PostgreSQL
- `ponto-api`, criado a partir deste repositorio
- `ponto-bot`, criado a partir deste repositorio

O Railway deve usar o `Dockerfile` da raiz para os dois servicos da aplicacao.

## Comandos de start

Configure cada servico com seu proprio comando:

```bash
python scripts/start_api.py
```

```bash
python scripts/start_bot.py
```

O start da API executa as migracoes antes de iniciar o servidor HTTP.

## Rede

Ative o dominio publico apenas no servico `ponto-api`.

O servico `ponto-bot` deve ficar sem dominio publico. Ele precisa apenas acessar a API e o Discord.

## Variaveis

Configure estas variaveis no Railway:

```env
APP_ENV=production
SECRET_KEY=<valor-seguro>
DATABASE_URL=<url-do-postgresql>
DISCORD_TOKEN=<token-do-bot>
DISCORD_GUILD_ID=<id-do-servidor>
API_BASE_URL=https://<dominio-publico-da-api>
INTERNAL_API_TOKEN=<valor-seguro-compartilhado>
WORKDAY_EXPECTED_HOURS=6
BREAK_MINUTES=20
END_OF_DAY_REMINDER_TIME=14:00
END_OF_DAY_REMINDER_GRACE_MINUTES=0
ADMIN_DISCORD_IDS=289968648552972289
ALLOWED_ORIGINS=["https://<dominio-publico-da-api>"]
```

Use o mesmo `INTERNAL_API_TOKEN` na API e no bot.

## Verificacao

Apos o deploy:

1. Abra `https://<dominio-publico-da-api>/health`.
2. Confirme que o servico `ponto-api` aplicou as migracoes sem erro.
3. Confirme que o servico `ponto-bot` sincronizou os comandos do Discord.
4. Teste `/meu_id`, `/ponto` e `/admin hoje` no Discord.
