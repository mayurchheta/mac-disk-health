#!/bin/bash
# Mac Disk Health - One-line installer
# Usage: curl -sL https://raw.githubusercontent.com/mayurchheta/mac-disk-health/main/install.sh | bash

set -e

INSTALL_DIR="$HOME/.mac-disk-health"

echo "Installing Mac Disk Health..."

# Clone or update
if [ -d "$INSTALL_DIR" ]; then
  cd "$INSTALL_DIR" && git pull --quiet
else
  git clone --quiet https://github.com/mayurchheta/mac-disk-health.git "$INSTALL_DIR"
fi

# Create launcher script with flag passthrough
cat > "$INSTALL_DIR/disk-health" << 'EOF'
#!/bin/bash
SCRIPT_DIR="$HOME/.mac-disk-health"
python3 "$SCRIPT_DIR/scanner.py" "$@"
EOF
chmod +x "$INSTALL_DIR/disk-health"

# Symlink to PATH
if [ -w /usr/local/bin ]; then
  ln -sf "$INSTALL_DIR/disk-health" /usr/local/bin/disk-health
  echo "Installed! Commands:"
else
  echo "Installed! Add to PATH: export PATH=\"\$HOME/.mac-disk-health:\$PATH\""
  echo ""
  echo "Commands:"
fi

echo "  disk-health           Scan + open HTML report"
echo "  disk-health --cleanup Scan + report with live cleanup"
echo "  disk-health --clean   Interactive terminal cleanup"
echo "  disk-health --json    Output JSON data"

# Run initial scan
echo ""
python3 "$INSTALL_DIR/scanner.py"
