#!/usr/bin/env bash
# Instalador 1-comando para Oracle Cloud Free Tier (Ubuntu 22.04/24.04)
# Uso: sudo bash install_oracle_free.sh
set -euo pipefail

echo "[1/4] Instalando Mosquitto..."
apt-get update -qq
apt-get install -y -qq mosquitto

echo "[2/4] Escribiendo configuracion de baja latencia..."
cat >/etc/mosquitto/conf.d/bag2jp.conf <<'EOF'
listener 1883 0.0.0.0
allow_anonymous true
persistence false
max_connections 256
max_inflight_messages 40
max_queued_messages 200
max_packet_size 16384
log_type error
log_type warning
EOF

echo "[3/4] Abriendo puerto TCP 1883 en iptables/ufw..."
iptables -I INPUT 6 -m state --state NEW -p tcp --dport 1883 -j ACCEPT || true
if command -v netfilter-persistent >/dev/null 2>&1; then
    netfilter-persistent save || true
fi
if command -v ufw >/dev/null 2>&1; then
    ufw allow 1883/tcp || true
fi

echo "[4/4] Reiniciando servicio Mosquitto..."
systemctl enable mosquitto
systemctl restart mosquitto
systemctl --no-pager status mosquitto | head -n 12

PUB_IP="$(curl -s https://api.ipify.org || echo '<TU_IP_PUBLICA>')"
echo ""
echo "======================================================"
echo "LISTO! Tu micro-broker BAG2JP esta activo en:"
echo "  ${PUB_IP}:1883"
echo ""
echo "Recuerda abrir TCP 1883 en Oracle Cloud:"
echo "  Networking -> VCN -> Security Lists -> Add Ingress Rule:"
echo "  Source CIDR: 0.0.0.0/0 | IP Protocol: TCP | Dest Port: 1883"
echo "======================================================"
