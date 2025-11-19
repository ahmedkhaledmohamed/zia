#!/bin/bash
# Backup DigitalOcean App Secrets
set -e

APP_ID="76170caa-e6fc-4140-879d-92380fd4d725"
BACKUP_DIR="$HOME/parenting-assistant-backups"
DATE=$(date +%Y%m%d-%H%M%S)

mkdir -p "$BACKUP_DIR"

echo "Backing up DO App Secrets..."

# Export full app spec
doctl apps spec get "$APP_ID" --format yaml > "$BACKUP_DIR/do-app-spec-$DATE.yaml"
echo "Exported app spec to $BACKUP_DIR/do-app-spec-$DATE.yaml"

# Optional: Encrypt with passphrase
if [ -n "$1" ]; then
    echo "Encrypting backup with provided passphrase..."
    openssl enc -aes-256-cbc -salt -pbkdf2 \
        -in "$BACKUP_DIR/do-app-spec-$DATE.yaml" \
        -out "$BACKUP_DIR/do-app-spec-$DATE.yaml.enc" \
        -k "$1"
    rm "$BACKUP_DIR/do-app-spec-$DATE.yaml"
    echo "Encrypted backup saved to $BACKUP_DIR/do-app-spec-$DATE.yaml.enc"
else
    echo "No passphrase provided - backup is UNENCRYPTED"
    echo "Usage: $0 <passphrase> to encrypt backup"
fi

# Keep only last 10 backups
ls -t "$BACKUP_DIR"/do-app-spec-*.yaml* | tail -n +11 | xargs -r rm
echo "Cleanup complete - kept last 10 backups"

echo "✓ Backup complete!"
