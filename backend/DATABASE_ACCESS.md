# How to Access Your Database

Retrieve the current connection details from the database provider's console or your
private password manager. The examples below are placeholders; they do not identify
an active deployment. Never paste real credentials into this file or commit them.

For a DigitalOcean PostgreSQL database:
```
Host: <database-host>
Port: 25060
Database: defaultdb
User: <database-user>
```

## Option 1: DigitalOcean Web Console (Easiest)

1. Go to https://cloud.digitalocean.com/databases
2. Click on your PostgreSQL database
3. Click the **"Console"** tab at the top
4. You'll have a web-based SQL console

**Example queries to run:**
```sql
-- View all eval results
SELECT * FROM eval_results_online ORDER BY created_at DESC LIMIT 10;

-- Count total evals
SELECT COUNT(*) FROM eval_results_online;

-- Average scores
SELECT
    AVG((scores->>'weighted')::float) as avg_score,
    AVG((scores->>'helpfulness')::float) as avg_helpfulness
FROM eval_results_online;
```

## Option 2: TablePlus (Best GUI - Recommended)

**Install:**
```bash
brew install --cask tableplus
```

**Connect:**
1. Open TablePlus
2. Click "Create a new connection"
3. Select "PostgreSQL"
4. Enter:
   - Name: `Parenting Assistant Production`
   - Host: `<database-host>`
   - Port: `25060`
   - User: `<database-user>`
   - Password: `<database-password>`
   - Database: `defaultdb`
   - SSL: Require
5. Click "Test" then "Connect"

**Features:**
- Visual table browser
- SQL editor with autocomplete
- Export to CSV/Excel
- Query history
- Beautiful interface

## Option 3: psql (Command Line)

**Install:**
```bash
brew install postgresql
```

**Connect:**
```bash
PGSSLMODE=require psql -h '<database-host>' \
     -p 25060 \
     -U '<database-user>' \
     -d defaultdb \
     --password
```

**Useful commands:**
```sql
-- List all tables
\dt

-- Describe eval_results_online table
\d eval_results_online

-- Run a query
SELECT * FROM eval_results_online LIMIT 5;

-- Export to CSV
\copy (SELECT * FROM eval_results_online) TO '/tmp/evals.csv' CSV HEADER;

-- Exit
\q
```

## Option 4: pgAdmin (Full-featured GUI)

**Install:**
```bash
brew install --cask pgadmin4
```

**Connect:**
1. Open pgAdmin
2. Right-click "Servers" → "Register" → "Server"
3. General tab:
   - Name: `Parenting Assistant Production`
4. Connection tab:
   - Host: `<database-host>`
   - Port: `25060`
   - Maintenance database: `defaultdb`
   - Username: `<database-user>`
   - Password: `<database-password>`
5. SSL tab:
   - SSL mode: Require
6. Save

## Option 5: Python Script (from your app)

Use the virtual environment from your project:

```bash
cd gateway
source .venv/bin/activate  # or wherever your venv is

# Then create a quick script
python3 << 'EOF'
from gateway.db.session import SessionLocal
from gateway.eval.models import EvalResult

with SessionLocal() as db:
    evals = db.query(EvalResult).order_by(EvalResult.created_at.desc()).limit(10).all()

    print(f"\nTotal evals: {db.query(EvalResult).count()}")
    print("\nRecent 10:")
    for eval in evals:
        print(f"\nID: {eval.id}")
        print(f"User: {eval.user_id} | Type: {eval.case_type}")
        print(f"Scores: {eval.scores}")
        print(f"Time: {eval.created_at}")
EOF
```

## Option 6: DBeaver (Free, Multi-database)

**Install:**
```bash
brew install --cask dbeaver-community
```

Similar setup to pgAdmin/TablePlus with the same connection details.

## Quick Reference: Connection String

For any tool that accepts a connection string:
```
postgresql://<database-user>:<database-password>@<database-host>:25060/defaultdb?sslmode=require
```

## Common Queries

**View recent evals with scores:**
```sql
SELECT
    id,
    user_id,
    case_type,
    model_plan,
    scores,
    latency_ms,
    cost_usd,
    created_at
FROM eval_results_online
ORDER BY created_at DESC
LIMIT 20;
```

**Average scores by model:**
```sql
SELECT
    model_plan,
    COUNT(*) as eval_count,
    AVG((scores->>'weighted')::float) as avg_weighted_score,
    AVG((scores->>'helpfulness')::float) as avg_helpfulness,
    AVG(cost_usd) as avg_cost
FROM eval_results_online
GROUP BY model_plan
ORDER BY avg_weighted_score DESC;
```

**Find low-quality responses:**
```sql
SELECT
    id,
    prompt,
    answer,
    scores,
    created_at
FROM eval_results_online
WHERE (scores->>'weighted')::float < 0.6
ORDER BY (scores->>'weighted')::float ASC
LIMIT 10;
```

**Daily eval count:**
```sql
SELECT
    DATE(created_at) as date,
    COUNT(*) as eval_count,
    AVG((scores->>'weighted')::float) as avg_score
FROM eval_results_online
WHERE created_at >= NOW() - INTERVAL '7 days'
GROUP BY DATE(created_at)
ORDER BY date DESC;
```

## Recommended Setup

**For quick viewing:** DigitalOcean Web Console
**For serious work:** TablePlus (paid) or DBeaver (free)
**For scripting:** Python with your app's models
**For CI/CD:** psql command line

## Security Note

⚠️ **Never commit database credentials to git!**

Keep the real `DATABASE_URL` in deployment secret settings or an ignored local
environment file. The migration scripts require it to be set and have no embedded
credential fallback. Do not put a real connection string in shell history, logs,
issues or pull requests. The command-line example prompts for the password.
