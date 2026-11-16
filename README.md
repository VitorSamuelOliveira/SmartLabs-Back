# SmartLabs - API de Monitoramento IoT

API Django REST Framework para gerenciar locais, microcontroladores, sensores e leituras. Inclui autenticação JWT, permissões por role, trilha de auditoria e documentação OpenAPI interativa.

## Requisitos

- Python 3.10+
- MySQL 8 (ou SQLite para desenvolvimento rápido)
- Linux: `build-essential pkg-config default-libmysqlclient-dev` para `mysqlclient`

## Início Rápido

```bash
# 1. Ambiente virtual
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# 2. Dependências
pip install -r requirements.txt

# 3. Configuração
cp .env.example .env             # Windows: copy .env.example .env
# Edite .env com credenciais do banco

# 4. Banco de dados (MySQL)
mysql -u root -p -e "CREATE DATABASE smartlab CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"

# 5. Migrações
python manage.py migrate

# 6. Popular banco (escolha UMA opção)
python populate.py
# Opção 1: CSV (via serializers Django)
# Opção 2: SQL (INSERTs diretos MySQL)

# 7. Iniciar servidor
python manage.py runserver
```

API disponível em `http://localhost:8000/api/`.

| URL | Descrição |
|-----|-----------|
| `/api/docs/` | Swagger UI |
| `/api/redoc/` | ReDoc |
| `/api/schema/` | Schema OpenAPI |
| `/admin/` | Django Admin (superusers) |

## Configuração (.env)

| Variável | Padrão | Descrição |
|----------|--------|-----------|
| `DJANGO_SECRET_KEY` | dev key | **Obrigatório em produção** |
| `DJANGO_DEBUG` | `1` | Use `0` em produção |
| `DJANGO_ALLOWED_HOSTS` | vazio | Hosts permitidos (CSV) |
| `DB_ENGINE` | `mysql` | `mysql` ou `sqlite3` |
| `DB_NAME` | `smartlab` | Nome do banco |
| `DB_USER` | `root` | Usuário do banco |
| `DB_PASSWORD` | `root` | Senha do banco |
| `DB_HOST` | `localhost` | Host do banco |
| `DB_PORT` | `3306` | Porta do banco |

### SQLite (sem MySQL)

Defina `DB_ENGINE=sqlite3` no `.env`. O banco `db.sqlite3` é criado na raiz.

## Usuários Demo (sempre criados)

`python manage.py create_demo_users` cria/reseta:

| Usuário | Senha | Role |
|---------|-------|------|
| `lin` | `123` | Admin (superuser) |
| `senai.admin` | `senai123` | Admin (superuser) |
| `senai` | `senai123` | User (read-only) |

**O script `populate.py` SEMPRE executa este comando primeiro.**

## Uso da API

### 1. Obter token

```bash
curl -X POST http://localhost:8000/api/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{"username": "senai.admin", "password": "senai123"}'
```

Retorna `access` (25 min) e `refresh` (12h). Renovar em `/api/auth/refresh/`.

### 2. Chamar endpoints

```bash
TOKEN="<access_token>"

# Leitura (qualquer autenticado)
curl http://localhost:8000/api/locations/ -H "Authorization: Bearer $TOKEN"

# Escrita (apenas ADMIN)
curl -X POST http://localhost:8000/api/locations/ \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"name": "Lab 1", "description": "Bloco A"}'
```

No Swagger UI: clique **Authorize** e cole o `access` token.

### Permissões

- **GET**: qualquer usuário autenticado
- **POST/PATCH/DELETE**: requer role `ADMIN` ou superuser
- **DELETE** em registros com `is_active`: desativa (soft delete)
- Catálogos em uso retornam `409`

## Endpoints

| Recurso | Rota |
|---------|------|
| Auth (login/refresh/verify) | `/api/auth/` |
| Usuários | `/api/users/` |
| Locais | `/api/locations/` |
| Modelos de equipamento | `/api/equipment-models/` |
| Microcontroladores | `/api/microcontrollers/` |
| Modelos de sensor | `/api/sensor-models/` |
| Sensores | `/api/sensors/` |
| Leituras | `/api/readings/` |
| Manutenções | `/api/maintenance-records/` |
| Auditoria | `/api/audit-logs/` |

Filtros: `?ordering=campo,-outro`, `?is_active=true|false`, `?sensor=`, `?location=`, `?date_from=`, `?date_to=` (YYYY-MM-DD), `?technician=`.

## Dados de Exemplo

Duas opções independentes (use **uma** em banco limpo):

### CSV (`data/csv/`) - via `python manage.py import_csv`
- 3 users, 6 locations, 3 equipment_models, 6 sensor_models, 5 microcontrollers, 20 sensors, 100 readings
- Validação via serializers, idempotente, transação atômica
- Senha dos users: `senha12345`

### SQL (`data/sql/`) - via `python populate.py` (opção 2)
- 8 arquivos INSERT ordenados por FK (01_users → 08_audit_logs)
- MySQL: booleanos TRUE/FALSE, datas 'YYYY-MM-DD HH:MM:SS', UTF-8

## Testes

```bash
# SQLite (rápido)
DB_ENGINE=sqlite3 python manage.py test

# MySQL
python manage.py test
```

Usuário do banco precisa permissão para criar `test_smartlab`.

## Estrutura

```
config/                 Django settings e URLs
monitoring/
  models.py             Models
  serializers.py        Validação
  views.py              Viewsets
  permissions.py        Regras de acesso
  audit.py              Auditoria
  query_params.py       Filtros query string
  ordering.py           ?ordering=
  openapi.py            Swagger
  management/commands/  create_demo_users, import_csv
  tests/                Testes
data/csv/               Seeds CSV
data/sql/               Seeds SQL
media/users/            Fotos de perfil
```