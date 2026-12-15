FROM mcr.microsoft.com/devcontainers/python:3-trixie

# TLS settings for programs with OpenSSL or GnuTLS
RUN printf '%s\n' '[default]' 'config_diagnostics = 0' '[openssl_init]' 'ssl_conf = ssl' '[ssl]' 'system_default = tls' '[tls]' \
  'CipherString = DEFAULT:!kDHE:!kDHEPSK:!aDSS' \
  'Groups = DEFAULT:-ffdhe2048:-ffdhe3072' \
  'SignatureAlgorithms = ECDSA+SHA256:ECDSA+SHA384:ECDSA+SHA512:ed25519:rsa_pss_pss_sha256:rsa_pss_pss_sha384:rsa_pss_pss_sha512:RSA-PSS+SHA256:RSA-PSS+SHA384:RSA-PSS+SHA512:RSA+SHA256:RSA+SHA384:RSA+SHA512:?mldsa65:?mldsa87' \
  >> /etc/ssl/openssl.cnf \
  && mkdir -p /etc/gnutls \
  && printf '%s\n' '[overrides]' 'tls-disabled-kx = dhe-rsa' >> /etc/gnutls/config \
  && printf 'tls-disabled-group = group-ffdhe%s\n' 2048 3072 4096 6144 8192 >> /etc/gnutls/config \
  && printf 'insecure-sig = dsa-sha%s\n' 1 224 256 384 512 3-224 3-256 3-384 3-512 >> /etc/gnutls/config

USER vscode

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

RUN echo "[[ -d .venv ]] && source .venv/bin/activate || export PATH=\$PATH" >> /home/vscode/.bashrc
