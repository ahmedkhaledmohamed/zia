# Deploy to DigitalOcean App Platform (TOR1)

## 0) Prerequisites
- Repo connected to GitHub
- Dockerfile present (we use `docker/start.sh`)
- Step 8 merged (auth, rate limiting, headers)

## 1) Provision managed services

### PostgreSQL
- **DigitalOcean Managed PostgreSQL** (smallest tier)
- Enable pooled connection string
- Copy the connection string for `DATABASE_URL`

### Redis
- **Upstash Redis** (serverless) or **DO Managed Redis**
- Copy the `REDIS_URL`

## 2) Create App (App Platform)

1. Go to **DigitalOcean → Apps → Create App**
2. Connect your GitHub repository
3. Select branch: `main`
4. Build from **Dockerfile** at `docker/Dockerfile`
5. Region: **TOR1** (Toronto)
6. Instance size: **basic-xxs** (can scale later)
7. Health check: `/v1/health`

## 3) Generate and test JWT keys

Before setting environment variables, generate and test your JWT key pair:

```bash
# Generate keys
mkdir -p secrets
openssl genrsa -out secrets/jwt_private.pem 2048
openssl rsa -in secrets/jwt_private.pem -pubout -out secrets/jwt_public.pem

# Test keys locally
python3 scripts/test_jwt_keys.py
```

The test script will:
- ✅ Mint a test JWT with your keys
- ✅ Verify the JWT can be decoded
- ✅ Output the keys in escaped format ready for DO

**Copy the escaped keys from the script output** - they'll be formatted like:
```
-----BEGIN PRIVATE KEY-----\nMIIEvQIBADANBg...\n-----END PRIVATE KEY-----
```

## 4) Set environment variables (RUN_TIME / Secret)

### Required Secrets
Set these as **Secret** type in the DO UI:

- `OPENAI_API_KEY` - Your OpenAI API key
- `ANTHROPIC_API_KEY` - Your Anthropic API key
- `DATABASE_URL` - SQLAlchemy URL (e.g. `postgresql+psycopg://user:pass@host:port/db`)
- `REDIS_URL` - Redis connection URL (e.g. `redis://default:pwd@host:port/0`)
- `JWT_PRIVATE_PEM` - Full RSA private key PEM (use output from test script)
- `JWT_PUBLIC_PEM` - Full RSA public key PEM (use output from test script)

### Optional Configuration
- `ALLOWED_ORIGINS` - Comma-separated list of allowed CORS origins
- `ENVIRONMENT` - `production` or `staging`
- `RATE_LIMIT_PER_MIN` - Rate limit per minute (default: 30)
- `APPLE_JWT_AUDIENCE` - Your Apple app bundle ID
- `OTEL_ENABLE` - Enable OpenTelemetry (true/false)
- `OTEL_EXPORTER_OTLP_ENDPOINT` - OTLP endpoint for observability

## 4) First deploy

1. Click **Deploy**
2. Startup runs: Alembic migration then Gunicorn
3. Monitor logs for migration success

## 5) Post-deploy checks

```bash
curl -s https://<your-app-do-domain>/v1/health
# Expected: {"status":"healthy","database":"healthy"}

# Test rate limiting
for i in {1..35}; do
  curl -s -o /dev/null -w "Request $i: %{http_code}\n" https://<your-app-do-domain>/v1/health
done
# Should see HTTP 200 for first 30, then 429
```

## 6) Point your domain

1. Add DNS record: `api.parentingassistant.app` → CNAME to DO app default domain
2. In DO App settings → Domains → Add your custom domain
3. Ensure `ALLOWED_ORIGINS` includes the iOS/web origins that will call the API

## 7) Rollbacks & scaling

### Rollbacks
- App Platform keeps prior revisions
- One-click rollback via **Deployments** tab

### Scaling
- Increase instance size: Settings → Components → api → Edit
- Increase instance count: Settings → Components → api → Edit → Instance Count
- Recommended for production: **basic-xs** or **basic-s**

## 8) Observability

If using an OTLP vendor (e.g., Honeycomb, Datadog):

1. Set `OTEL_EXPORTER_OTLP_ENDPOINT` in environment variables
2. Set `OTEL_ENABLE=true`
3. Optionally configure headers if needed (via custom environment variables)

## Troubleshooting

### Migration failures
```bash
# Check logs
doctl apps logs <app-id> --type run

# Manual migration (if needed)
doctl apps create-deployment <app-id> --force-rebuild
```

### JWT key issues
- Ensure `\n` is properly escaped in the PEM strings
- Alternatively, use file-based keys by mounting a volume (not recommended for App Platform)

### Database connection
- Verify `DATABASE_URL` format: `postgresql+psycopg://user:pass@host:port/db`
- Check that database is in the same region (TOR1) for lower latency
- Use pooled connection if available

### Rate limiting not working
- Check Redis connection with `REDIS_URL`
- Verify Redis is accessible from the app

## Cost Optimization

- **Basic-XXS**: ~$5/month (good for MVP)
- **Managed PostgreSQL**: ~$15/month (smallest tier)
- **Redis**: Upstash free tier or DO Managed ~$15/month

Total: ~$20-35/month for a production-ready setup
