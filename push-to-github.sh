#!/usr/bin/env bash
# Ölçüt — GitHub'a ilk push
# Kullanım: ./push-to-github.sh [repo-adi]
# Ön koşul: gh auth login (bir kez)

set -euo pipefail

REPO_NAME="${1:-olcut}"
GH="/tmp/gh_2.62.0_linux_amd64/bin/gh"

cd "$(dirname "$0")"

if ! "$GH" auth status >/dev/null 2>&1; then
  echo "GitHub kimlik doğrulaması gerekli. Şu komutu çalıştırın:"
  echo "  $GH auth login --hostname github.com --git-protocol https --web"
  echo "Ardından bu scripti tekrar çalıştırın."
  exit 1
fi

USER=$("$GH" api user --jq '.login')
echo "GitHub kullanıcısı: $USER"

if ! git remote get-url origin >/dev/null 2>&1; then
  git remote add origin "https://github.com/$USER/$REPO_NAME.git"
fi

"$GH" repo create "$REPO_NAME" \
  --public \
  --description "Ölçüt — kalite mühendisleri için web tabanlı SPC ve istatistiksel analiz platformu. Minitab alternatifi." \
  --source=. \
  --push

echo "Repo hazır: https://github.com/$USER/$REPO_NAME"
