#!/bin/bash
# Baixa os brutos do Drive listados em FONTES.md (pula o que já existe).
cd "$(dirname "$0")"
G=gdown; command -v gdown >/dev/null || { [ -x /opt/gdown-venv/bin/gdown ] || { python3 -m venv /opt/gdown-venv && /opt/gdown-venv/bin/pip -q install gdown; }; G=/opt/gdown-venv/bin/gdown; }
baixa() { mkdir -p "$1"; (cd "$1" && $G --folder "$2" -O . --remaining-ok -q) || echo "falhou: $1"; }
baixa trabalho/celio-chamada4/bruto 1CrO4BLAslP4g4aZPFe3FVCmxqSiSJBqs
baixa trabalho/celio-chamada4/bruto2 1fUvU1kFuDx_6r5cyS44yVjAsWHPGkppc
