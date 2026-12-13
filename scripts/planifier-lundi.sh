#!/usr/bin/env bash
# Planifie la mise à jour automatique chaque lundi à 8 h 30 (macOS, launchd).
#   ./scripts/planifier-lundi.sh install     installe ou met à jour la tâche
#   ./scripts/planifier-lundi.sh uninstall   la supprime
#   ./scripts/planifier-lundi.sh status      indique si elle est chargée
#   ./scripts/planifier-lundi.sh now         la lance tout de suite (test)
# Si le Mac dort à 8 h 30, launchd lance la tâche au réveil. La collecte ouvre une fenêtre
# Chrome : la session de l'utilisateur doit être ouverte.
set -euo pipefail

LABEL="fr.temps-de-jeu"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"
PROJET="$(cd "$(dirname "$0")/.." && pwd)"
LOGS="$PROJET/output/logs"
UV="$(command -v uv || true)"

# uv refuse un dossier de projet dont le chemin contient « : » : l'environnement va alors ailleurs.
ENV_UV=""
if [[ "$PROJET" == *:* ]]; then
  ENV_UV="$HOME/.venvs/temps-de-jeu"
fi

xml() { sed -e 's/&/\&amp;/g' -e 's/</\&lt;/g' -e 's/>/\&gt;/g' <<<"$1"; }

installer() {
  [[ "$(uname)" == "Darwin" ]] || { echo "Ce script est prévu pour macOS (launchd)." >&2; exit 1; }
  [[ -n "$UV" ]] || { echo "uv introuvable : installez-le d'abord (voir README)." >&2; exit 1; }
  mkdir -p "$LOGS" "$(dirname "$PLIST")"
  local env_bloc=""
  if [[ -n "$ENV_UV" ]]; then
    env_bloc="<key>UV_PROJECT_ENVIRONMENT</key><string>$(xml "$ENV_UV")</string>"
  fi
  cat >"$PLIST" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>$LABEL</string>
  <key>ProgramArguments</key>
  <array>
    <string>$(xml "$UV")</string>
    <string>run</string>
    <string>tempsdejeu</string>
    <string>update</string>
    <string>--quiet</string>
  </array>
  <key>WorkingDirectory</key><string>$(xml "$PROJET")</string>
  <key>EnvironmentVariables</key>
  <dict>
    <key>PATH</key><string>$(xml "$(dirname "$UV")"):/usr/local/bin:/opt/homebrew/bin:/usr/bin:/bin</string>
    $env_bloc
  </dict>
  <key>StartCalendarInterval</key>
  <dict><key>Weekday</key><integer>1</integer><key>Hour</key><integer>8</integer><key>Minute</key><integer>30</integer></dict>
  <key>StandardOutPath</key><string>$(xml "$LOGS/mise-a-jour.log")</string>
  <key>StandardErrorPath</key><string>$(xml "$LOGS/mise-a-jour.log")</string>
</dict>
</plist>
PLIST
  plutil -lint "$PLIST" >/dev/null
  launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null || true
  launchctl bootstrap "gui/$(id -u)" "$PLIST"
  echo "Tâche installée : chaque lundi à 8 h 30. Journal : $LOGS/mise-a-jour.log"
}

case "${1:-}" in
  install) installer ;;
  uninstall)
    launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null || true
    rm -f "$PLIST"
    echo "Tâche supprimée." ;;
  status)
    if launchctl print "gui/$(id -u)/$LABEL" >/dev/null 2>&1; then
      echo "Tâche chargée ($PLIST)."
    else
      echo "Aucune tâche planifiée."
    fi ;;
  now) launchctl kickstart -p "gui/$(id -u)/$LABEL" ;;
  *) sed -n '2,8p' "$0" | sed 's/^# \{0,1\}//'; exit 1 ;;
esac
