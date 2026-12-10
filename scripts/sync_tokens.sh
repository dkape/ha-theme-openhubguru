#!/usr/bin/env bash
# Holt dist/ha-theme.yaml aus @guru/tokens (Gitea-npm-Registry, ADR-0005) nach tokens/.
#   scripts/sync_tokens.sh            # Version aus tokens/lock.json erneut holen und prüfen
#   scripts/sync_tokens.sh 0.2.0      # auf neue Version heben (lock.json wird aktualisiert)
#   scripts/sync_tokens.sh --check    # nur prüfen: vendorte Datei == Registry-Paket
# Benötigt GITEA_NPM_TOKEN (read:package). Token NIE committen.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
LOCK="$ROOT/tokens/lock.json"
VENDORED="$ROOT/tokens/ha-theme.tokens.yaml"
CHECK=0; VERSION=""
case "${1:-}" in --check) CHECK=1 ;; "") ;; *) VERSION="$1" ;; esac
[ -n "$VERSION" ] || VERSION="$(python3 -c 'import json,sys;print(json.load(open(sys.argv[1]))["version"])' "$LOCK")"
: "${GITEA_NPM_TOKEN:?GITEA_NPM_TOKEN fehlt (read:package-Token der Gitea-Registry)}"

TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
cat > "$TMP/.npmrc" <<NPMRC
@guru:registry=https://code.kapeplus.de/api/packages/kapeplus.de/npm/
//code.kapeplus.de/api/packages/kapeplus.de/npm/:_authToken=\${GITEA_NPM_TOKEN}
NPMRC
cd "$TMP"
INTEGRITY="$(npm view "@guru/tokens@$VERSION" dist.integrity)"
npm pack "@guru/tokens@$VERSION" --silent >/dev/null
tar xzf "guru-tokens-$VERSION.tgz"
SHA="$(sha256sum package/dist/ha-theme.yaml | cut -d' ' -f1)"

if [ "$CHECK" = 1 ]; then
  if cmp -s package/dist/ha-theme.yaml "$VENDORED"; then
    echo "OK: tokens/ha-theme.tokens.yaml == @guru/tokens@$VERSION ($SHA)"; exit 0
  fi
  echo "FEHLER: tokens/ha-theme.tokens.yaml weicht von @guru/tokens@$VERSION ab"; diff -u "$VENDORED" package/dist/ha-theme.yaml || true; exit 1
fi
cp package/dist/ha-theme.yaml "$VENDORED"
python3 - "$LOCK" "$VERSION" "$INTEGRITY" "$SHA" <<'PY'
import json, sys
path, version, integrity, sha = sys.argv[1:]
lock = json.load(open(path))
lock.update(version=version, integrity=integrity, sha256=sha)
open(path, "w").write(json.dumps(lock, indent=2) + "\n")
PY
echo "tokens/ha-theme.tokens.yaml <- @guru/tokens@$VERSION ($SHA). Jetzt: python3 scripts/build_theme.py"
