# Deploy Grafana Agent to DigitalOcean

## Overview

This guide shows how to add Grafana Agent as a worker component to your DigitalOcean App Platform deployment.

## What Was Added

✅ **Dockerfile.grafana-agent** - Grafana Agent container definition
✅ **grafana-agent-production.yaml** - Production config with environment variables
✅ **.do/app.yaml** - Updated with worker component

## Deployment Steps

### Step 1: Add Secret to DigitalOcean

The Grafana Cloud API token should be stored as a **secret** in DigitalOcean:

1. Go to DigitalOcean App Platform → Your App
2. Click **Settings** → **App-Level Environment Variables**
3. Click **Add Variable**
   - **Key**: `GRAFANA_PROMETHEUS_PASSWORD`
   - **Value**: `glc_eyJvIjoiMTU4MTAyOCIsIm4iOiJzdGFjay0xNDI4NDA1LWhtLXJlYWQtMDUxMTIwMjUiLCJrIjoid1BkNDYyaTl6UG5KMjUxUHVINnRQMjRWIiwibSI6eyJyIjoicHJvZC1jYS1lYXN0LTAifX0=`
   - **Type**: ✅ **Encrypt** (important!)
   - Click **Add Variable**

### Step 2: Deploy Updated Configuration

#### Option A: Push to GitHub (Recommended)

```bash
git add .do/app.yaml Dockerfile.grafana-agent grafana-agent-production.yaml
git commit -m "feat: add Grafana Agent worker for production metrics"
git push origin main
```

DigitalOcean will automatically detect the changes and redeploy.

#### Option B: Manual Deploy via CLI

If you have `doctl` installed:

```bash
doctl apps update YOUR_APP_ID --spec .do/app.yaml
```

#### Option C: Update via DigitalOcean UI

1. Go to DigitalOcean App Platform → Your App
2. Click **Settings** → **App Spec**
3. Click **Edit Spec**
4. Copy the contents of `.do/app.yaml`
5. Paste and click **Save**
6. Click **Deploy**

### Step 3: Verify Deployment

#### Check Worker Status

1. Go to DigitalOcean → Your App → **Components**
2. You should see:
   - ✅ **api** (running)
   - ✅ **grafana-agent** (running)

#### Check Logs

1. Click on **grafana-agent** component
2. Click **Runtime Logs**
3. Look for:
   ```
   level=info msg="server listening on addresses"
   level=info component=remote url=https://prometheus-prod-32-prod-ca-east-0.grafana.net/api/prom/push
   level=info msg="Starting WAL watcher"
   ```

#### Verify in Grafana Cloud

Within 2-3 minutes:

1. Go to Grafana Cloud → **Explore**
2. Select your Prometheus data source
3. Run query:
   ```promql
   http_requests_total{env="production"}
   ```
4. You should see metrics!

## What the Agent Does

The Grafana Agent worker:

- ✅ Runs as a separate container in DigitalOcean
- ✅ Scrapes metrics from your API every 30 seconds
- ✅ Sends metrics to Grafana Cloud via remote write
- ✅ Uses DigitalOcean internal networking (fast, no bandwidth charges)
- ✅ Costs ~$5/month (basic-xxs instance)

## Troubleshooting

### Worker Not Starting

Check logs for errors:
- Invalid credentials → Re-check the secret
- Config error → Validate `grafana-agent-production.yaml`

### No Metrics in Grafana

1. **Check worker logs** - Is it running?
2. **Check API metrics endpoint**:
   ```bash
   curl https://parenting-assistant-platform-39b47.ondigitalocean.app/v1/metrics
   ```
3. **Verify credentials** - Username: `2781045`, Password set correctly?

### High Costs

The agent scrapes every 30 seconds. To reduce costs:

1. Edit `grafana-agent-production.yaml`
2. Change `scrape_interval: 30s` to `60s` or `120s`
3. Redeploy

## Cost Breakdown

| Component | Size | Cost/Month |
|-----------|------|------------|
| API | basic-xxs | ~$5 |
| Grafana Agent | basic-xxs | ~$5 |
| **Total** | | **~$10/month** |

Grafana Cloud (free tier):
- 10,000 metrics series
- 50GB logs/month
- 14-day retention

## Production Checklist

After deployment:

- [ ] Verify worker is running in DigitalOcean
- [ ] Check logs for successful scraping
- [ ] See metrics in Grafana Cloud
- [ ] Create dashboards (see `docs/OBSERVABILITY.md`)
- [ ] Set up alerts for:
  - [ ] High latency
  - [ ] High LLM costs
  - [ ] Error rate
  - [ ] Rate limit hits

## Rollback

If you need to disable the Grafana Agent:

1. Edit `.do/app.yaml`
2. Remove or comment out the entire `workers:` section
3. Push changes to GitHub

Or in DigitalOcean UI:
1. Go to Components
2. Delete the `grafana-agent` worker
3. Click **Update**

## Next Steps

✅ **Create Dashboards** - See sample queries in `GRAFANA_CLOUD_SETUP.md`
✅ **Set Up Alerts** - See alert rules in `docs/OBSERVABILITY.md`
✅ **Monitor Costs** - Track LLM spend with `llm_cost_usd_total`
✅ **Optimize Performance** - Use latency histograms to identify slow endpoints

---

**Questions?** Check `docs/OBSERVABILITY.md` for complete documentation.
