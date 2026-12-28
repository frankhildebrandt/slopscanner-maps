#!/usr/bin/env bash
# Lets macOS run release.sh every day at noon, or as soon as the Mac wakes up after that.
# Usage: ./schedule.sh
# Run it again if this folder has moved. To stop it: launchctl bootout gui/$UID/io.hildebrandt.slopscanner-maps, then delete the file.
set -euo pipefail

name=io.hildebrandt.slopscanner-maps
agent="$HOME/Library/LaunchAgents/$name.plist"
folder=$(cd "$(dirname "$0")" && pwd)

cat > "$agent" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key>
  <string>$name</string>
  <key>ProgramArguments</key>
  <array>
    <string>/usr/bin/caffeinate</string>
    <string>-i</string>
    <string>$folder/release.sh</string>
  </array>
  <key>EnvironmentVariables</key>
  <dict>
    <key>PATH</key>
    <string>/opt/homebrew/bin:/usr/bin:/bin</string>
  </dict>
  <key>StartCalendarInterval</key>
  <dict>
    <key>Hour</key>
    <integer>12</integer>
    <key>Minute</key>
    <integer>0</integer>
  </dict>
  <key>StandardOutPath</key>
  <string>$HOME/Library/Logs/slopscanner-maps.log</string>
  <key>StandardErrorPath</key>
  <string>$HOME/Library/Logs/slopscanner-maps.log</string>
</dict>
</plist>
PLIST
plutil -lint -s "$agent"

launchctl bootout "gui/$UID/$name" 2> /dev/null || true
launchctl bootstrap "gui/$UID" "$agent"
