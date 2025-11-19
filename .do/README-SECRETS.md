# DigitalOcean Secrets Management

## Overview

This directory contains tools and documentation for safely managing production secrets for the DigitalOcean App Platform deployment.

## Files

- `app.yaml` - DigitalOcean app specification (without secret values)
- `backup-secrets.sh` - Script to backup and encrypt production secrets
- `production-secrets.txt` - Local plaintext backup (gitignored)
- `production-secrets.txt.gpg` - Encrypted backup (version controlled)
- `.gitignore` - Prevents plaintext secrets from being committed

## Critical Rules

### ⚠️ NEVER run `doctl apps update --spec .do/app.yaml`

This command will **WIPE ALL SECRET VALUES** from your production deployment because the local `app.yaml` file does not contain secret values (they show as `scope: RUN_TIME` without values).

Instead, use the DigitalOcean web UI to update secrets:
1. Go to https://cloud.digitalocean.com/apps
2. Click on your app
3. Go to Settings → App-Level Environment Variables
4. Update secrets individually

### Safe Commands

These commands are safe and will NOT wipe secrets:
```bash
# View current app spec (including secrets)
doctl apps spec get 76170caa-e6fc-4140-879d-92380fd4d725

# View deployments
doctl apps list-deployments 76170caa-e6fc-4140-879d-92380fd4d725

# Trigger a new deployment without changing config
doctl apps create-deployment 76170caa-e6fc-4140-879d-92380fd4d725
```

## Backup System

### Creating Backups

Run the backup script with a passphrase to create an encrypted backup:

```bash
cd /Users/ahmedm/Developer/ParentingAssistant/parenting-assistant-platform
.do/backup-secrets.sh "your-passphrase-here"
```

This will:
1. Export the current app spec (including secrets) from DigitalOcean
2. Encrypt it with AES-256-CBC
3. Save to `~/parenting-assistant-backups/do-app-spec-TIMESTAMP.yaml.enc`
4. Keep only the last 10 backups

### Restoring from Backup

To restore secrets from an encrypted backup:

```bash
# Decrypt the backup
openssl enc -aes-256-cbc -d -pbkdf2 \
    -in ~/parenting-assistant-backups/do-app-spec-TIMESTAMP.yaml.enc \
    -out /tmp/restored-spec.yaml

# Review the decrypted file before applying
cat /tmp/restored-spec.yaml

# Apply ONLY if you're certain (this will overwrite current config)
doctl apps update --spec /tmp/restored-spec.yaml 76170caa-e6fc-4140-879d-92380fd4d725

# Clean up plaintext file
rm /tmp/restored-spec.yaml
```

## Local Backup

A plaintext backup is maintained in `.do/production-secrets.txt` for quick reference. This file is gitignored and should NEVER be committed.

An encrypted version is committed to the repository as `production-secrets.txt.gpg`.

## Best Practices

1. **Always use the backup script before making any configuration changes**
2. **Never commit plaintext secrets to git**
3. **Keep passphrases secure** - use a password manager
4. **Test restores periodically** to ensure backups are valid
5. **Update backups after any secret changes**

## Recovery Procedure

If secrets are accidentally wiped:

1. Find the latest backup in `~/parenting-assistant-backups/`
2. Decrypt it (see "Restoring from Backup" above)
3. Review the secrets carefully
4. Apply the backup spec
5. Verify the deployment is healthy

## Encrypted Backup Passphrase

The production-secrets.txt.gpg file in this repo is encrypted with GPG using the same passphrase you use for the backup script. Store this passphrase securely.
