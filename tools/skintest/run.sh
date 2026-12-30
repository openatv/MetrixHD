#!/bin/bash
# Creates and loads the skin in the enigma2-testenv container and opens the important screens.
# Only for the container, it replaces files in /usr.
# Usage: run.sh HD|FHD|WQHD [log file]
cd "$(dirname "$0")/../.." || exit 1
case "$1" in
	HD) ehd=0; size=1280x720 ;;
	FHD) ehd=1; size=1920x1080 ;;
	WQHD) ehd=2; size=2560x1440 ;;
	*) echo "Usage: $0 HD|FHD|WQHD [log file]"; exit 1 ;;
esac
log="${2:-/tmp/skintest-$1.log}"
python=/usr/lib/enigma2/python
settings=/etc/enigma2/settings

if [ ! -d "$python" ] || [ ! -f /.dockerenv ]; then
	echo "This script runs only in the enigma2-testenv container."
	exit 1
fi

# Remove the skin of the image first, then missing files are found.
rm -rf /usr/share/enigma2/MetrixHD "$python/Plugins/Extensions/MyMetrixLite"
rm -f "$python"/Components/{Converter,Renderer}/MetrixHD*
cp -a usr/. /usr/
mkdir -p /dev/input "$python/Plugins/Extensions/SkinTest"
cp tools/skintest/plugin.py "$python/Plugins/Extensions/SkinTest/"
touch "$python/Plugins/Extensions/SkinTest/__init__.py"

touch "$settings"
sed -i -e '$a\' "$settings"
sed -i '/^config.skin.primary_skin=\|MyMetrixLiteOther.EHDenabled=/d' "$settings"
printf 'config.skin.primary_skin=MetrixHD/skin.xml\nconfig.plugins.MyMetrixLiteOther.EHDenabled=%s\n' "$ehd" >> "$settings"
# The test box has no WQHD support, MyMetrixLite would create the HD skin.
sed -i -e '/^wqhdskin=/d' -e '1i wqhdskin=True' /usr/lib/enigma.info
touch /etc/.restore_skins  # Enigma2 creates the skin at the start.

Xvfb :99 -screen 0 "${size}x24" > /dev/null 2>&1 &
xvfb=$!
sleep 1
DISPLAY=:99 timeout -s KILL 120 enigma2 > "$log" 2>&1
kill "$xvfb"

python3 tools/skintest/check_log.py "$log" "$1"
