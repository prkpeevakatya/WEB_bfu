#!/bin/sh
set -eu
cd /etc/nginx/tls
if [ ! -s key.pem ] || ! openssl x509 -in cert.pem -checkend 86400 -noout; then
    umask 077
    openssl req -x509 -newkey rsa:2048 -nodes -days 90 -subj '/CN=localhost' \
        -addext 'subjectAltName=DNS:localhost,IP:127.0.0.1' -keyout key.pem -out cert.pem
fi
