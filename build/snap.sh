#!/bin/zsh
# Print the pages to workbench-build-guide.pdf with headless Chrome.
cd "${0:A:h}/../pages"
CHROME="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
"$CHROME" --headless=new --disable-gpu --no-pdf-header-footer --allow-file-access-from-files \
  --print-to-pdf="$PWD/../workbench-build-guide.pdf" "file://$PWD/guide.html" 2>/dev/null
"$CHROME" --headless=new --disable-gpu --hide-scrollbars --allow-file-access-from-files \
  --window-size=1123,794 --force-device-scale-factor=2 --screenshot="$PWD/../cover.png" "file://$PWD/page-01.html" 2>/dev/null
echo "wrote workbench-build-guide.pdf and cover.png"
