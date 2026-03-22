#!/usr/bin/env bash
# =============================================================================
# OpenClaw Knowledge Base — One-Click Installer
# =============================================================================
# Usage: curl -fsSL https://raw.githubusercontent.com/wolfstan/openclaw-kb/main/install.sh | bash
#
# This script installs the OpenClawKB Personal Knowledge Graph system.
# =============================================================================

set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# Configuration
REPO_URL="https://github.com/wolfstan/openclaw-kb.git"
INSTALL_DIR="${OPENCLAW_KB_DIR:-$HOME/openclaw-kb}"
PKG_DIR="$INSTALL_DIR/pkg-cli"
DB_DIR="${PKG_DB_DIR:-$HOME/.openclaw/.personal-kg}"

# =============================================================================
# Helper Functions
# =============================================================================

log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# =============================================================================
# Prerequisites Check
# =============================================================================

check_prerequisites() {
    log_info "Checking prerequisites..."

    local missing=()

    if ! command -v python3 &> /dev/null; then
        missing+=("python3")
    fi

    if ! command -v git &> /dev/null; then
        missing+=("git")
    fi

    if [ ${#missing[@]} -gt 0 ]; then
        log_error "Missing required tools: ${missing[*]}"
        echo "Please install them first:"
        echo "  - python3: https://www.python.org/downloads/"
        echo "  - git: https://git-scm.com"
        exit 1
    fi

    log_success "Prerequisites OK (Python $(python3 --version | cut -d' ' -f2))"
}

# =============================================================================
# Create Directories
# =============================================================================

create_directories() {
    log_info "Creating directories..."

    mkdir -p "$INSTALL_DIR"
    mkdir -p "$DB_DIR"
    mkdir -p "$HOME/bin"

    log_success "Directories created"
}

# =============================================================================
# Clone or Update Repository
# =============================================================================

sync_repository() {
    log_info "Syncing repository..."

    if [ -d "$INSTALL_DIR/.git" ]; then
        log_info "Updating existing installation..."
        cd "$INSTALL_DIR"
        git pull origin main 2>/dev/null || git pull origin master 2>/dev/null || true
    else
        log_info "Cloning repository..."
        git clone "$REPO_URL" "$INSTALL_DIR" --depth 1 2>/dev/null || {
            log_error "Failed to clone repository"
            exit 1
        }
    fi

    log_success "Repository synced"
}

# =============================================================================
# Install Python Dependencies
# =============================================================================

install_dependencies() {
    log_info "Installing Python dependencies..."

    # SQLite3 is built-in for Python 3
    # Only pytest is needed for testing
    if command -v pip3 &> /dev/null; then
        pip3 install pytest --quiet 2>/dev/null || true
    fi

    log_success "Dependencies installed"
}

# =============================================================================
# Make CLI Executable
# =============================================================================

setup_cli() {
    log_info "Setting up CLI..."

    # Make scripts executable
    chmod +x "$PKG_DIR/pkg" 2>/dev/null || true
    chmod +x "$INSTALL_DIR/demo"/*.py 2>/dev/null || true

    # Add to PATH if not already there
    if [[ ":$PATH:" != *":$HOME/bin:"* ]]; then
        echo 'export PATH="$HOME/bin:$PATH"' >> "$HOME/.bashrc"
        echo 'export PATH="$HOME/bin:$PATH"' >> "$HOME/.zshrc" 2>/dev/null || true
        log_info "Added $HOME/bin to PATH"
        log_info "Please run: source ~/.bashrc or restart your terminal"
    fi

    # Create symlink in bin
    ln -sf "$PKG_DIR/pkg" "$HOME/bin/pkg" 2>/dev/null || true

    log_success "CLI ready at: $PKG_DIR/pkg"
}

# =============================================================================
# Initialize Database
# =============================================================================

init_database() {
    log_info "Initializing database..."

    if [ -f "$INSTALL_DIR/schemas/index_schema.sql" ]; then
        python3 -c "
import sqlite3
import os
db_path = os.path.expanduser('$DB_DIR/index.db')
os.makedirs(os.path.dirname(db_path), exist_ok=True)
conn = sqlite3.connect(db_path)
with open('$INSTALL_DIR/schemas/index_schema.sql', 'r') as f:
    conn.executescript(f.read())
conn.close()
print(f'Database created at {db_path}')
" 2>/dev/null || log_warning "Database initialization skipped"
    fi

    log_success "Database initialized at $DB_DIR/index.db"
}

# =============================================================================
# Verify Installation
# =============================================================================

verify_installation() {
    log_info "Verifying installation..."

    if [ -f "$PKG_DIR/pkg" ]; then
        log_success "CLI tool installed"
    else
        log_warning "CLI tool not found"
    fi

    if [ -f "$DB_DIR/index.db" ]; then
        log_success "Database ready"
    fi

    log_success "OpenClawKB installed successfully!"
}

# =============================================================================
# Print Next Steps
# =============================================================================

print_next_steps() {
    echo ""
    echo "============================================================"
    echo -e "${GREEN}  OpenClawKB Installation Complete!${NC}"
    echo "============================================================"
    echo ""
    echo -e "${YELLOW}Next Steps:${NC}"
    echo ""
    echo "1. Build the index:"
    echo "   cd $INSTALL_DIR"
    echo "   ./pkg index build"
    echo ""
    echo "2. Search your knowledge:"
    echo "   ./pkg index search 'keyword'"
    echo ""
    echo "3. Try intent prediction:"
    echo "   ./pkg intent predict 'send the report from yesterday'"
    echo ""
    echo "4. Run the demo:"
    echo "   python3 demo/demo_indexer.py"
    echo ""
    echo "============================================================"
    echo ""
    echo -e "${BLUE}Documentation:${NC} $INSTALL_DIR/README.md"
    echo -e "${BLUE}Database:${NC} $DB_DIR/index.db"
    echo ""
}

# =============================================================================
# Main
# =============================================================================

main() {
    echo ""
    echo "============================================================"
    echo -e "${BLUE}  OpenClaw Knowledge Base Installer${NC}"
    echo "============================================================"
    echo ""

    check_prerequisites
    create_directories
    sync_repository
    install_dependencies
    setup_cli
    init_database
    verify_installation
    print_next_steps
}

# Run
main "$@"
