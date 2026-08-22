#!/bin/bash
set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

CANDIDATES=(
  "$HOME/Library/Application Support/LibreOffice/4/user/Scripts/python"
  "$HOME/.config/libreoffice/4/user/Scripts/python"
)

TARGET=""
for d in "${CANDIDATES[@]}"; do
  profile_dir="$(dirname "$(dirname "$d")")"
  if [ -d "$profile_dir" ]; then
    TARGET="$d"
    break
  fi
done

if [ -z "$TARGET" ]; then
  TARGET="$HOME/Library/Application Support/LibreOffice/4/user/Scripts/python"
fi

mkdir -p "$TARGET"
cp "$SCRIPT_DIR/label_yasan_macro.py" "$TARGET/"
cp "$SCRIPT_DIR/label_template.alym" "$TARGET/"

echo
echo "インストールしました:"
echo "  $TARGET/label_yasan_macro.py"
echo "  $TARGET/label_template.alym"
echo
echo "LibreOfficeをいったん終了して再起動してください。"
echo
echo "その後:"
echo "  ツール → マクロ → マクロの管理 → Python"
echo "  My Macros → label_yasan_macro.py → create_label_yasan_alym"
echo
read -n 1 -s -r -p "何かキーを押すと閉じます..."
echo
