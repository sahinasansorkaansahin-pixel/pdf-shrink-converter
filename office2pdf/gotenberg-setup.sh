#!/usr/bin/env bash
# Oracle Cloud Always Free — Gotenberg (Office->PDF) tek-komut kurulum
# Kullanim: VM'e SSH ile gir, calistir:  bash gotenberg-setup.sh
set -euo pipefail

echo "==> Docker kuruluyor"
if ! command -v docker >/dev/null 2>&1; then
  sudo apt-get update -y
  sudo apt-get install -y docker.io
  sudo systemctl enable --now docker
  sudo usermod -aG docker "$USER" || true
fi

echo "==> Guvenlik duvari aciliyor (port 8080)"
sudo iptables -C INPUT -p tcp --dport 8080 -j ACCEPT 2>/dev/null || \
  sudo iptables -I INPUT -p tcp --dport 8080 -j ACCEPT
sudo netfilter-persistent save 2>/dev/null || true
# iptables-persistent yoksa kur
if ! command -v netfilter-persistent >/dev/null 2>&1; then
  sudo apt-get install -y iptables-persistent || true
  sudo netfilter-persistent save || true
fi

echo "==> Gotenberg baslatiliyor"
sudo docker rm -f gotenberg 2>/dev/null || true
sudo docker run -d --name gotenberg --restart always \
  -p 8080:3000 \
  gotenberg/gotenberg:8

echo "==> Durum"
sleep 3
sudo docker ps --filter name=gotenberg
curl -s http://localhost:8080/health && echo " <- health OK"
echo ""
echo "BITTI. Dis erisim icin Oracle Console > Networking > VCN > Security List"
echo "icinde ingress rule ekle: Stateless=No, Source CIDR=0.0.0.0/0, Protocol=TCP, Dest Port=8080"
echo "Public IP'ni ogrenmek icin: curl -4 ifconfig.me"
