#!/bin/bash
# Mac Disk Health - One-line installer
# Usage: curl -sL https://raw.githubusercontent.com/mayurchheta/mac-disk-health/main/install.sh | bash

set -e

INSTALL_DIR="$HOME/.mac-disk-health"
BIN_NAME="disk-health"

echo "Installing Mac Disk Health..."

# Clone or update
if [ -d "$INSTALL_DIR" ]; then
  cd "$INSTALL_DIR" && git pull --quiet
else
  git clone --quiet https://github.com/mayurchheta/mac-disk-health.git "$INSTALL_DIR"
fi

# Create launcher script
mkdir -p /usr/local/bin 2>/dev/null || true
cat > "$INSTALL_DIR/disk-health" << 'EOF'
#!/bin/bash
SCRIPT_DIR="$HOME/.mac-disk-health"
python3 "$SCRIPT_DIR/scanner.py"
EOF
chmod +x "$INSTALL_DIR/disk-health"

# Symlink to PATH
if [ -w /usr/local/bin ]; then
  ln -sf "$INSTALL_DIR/disk-health" /usr/local/bin/disk-health
  echo "Installed! Run: disk-health"
else
  echo "Installed! Run: ~/.mac-disk-health/disk-health"
  echo "Or add to PATH: export PATH=\"\$HOME/.mac-disk-health:\$PATH\""
fi

# Run it
python3 "$INSTALL_DIR/scanner.py"
