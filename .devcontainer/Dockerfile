FROM mcr.microsoft.com/devcontainers/python:3-trixie

# devcontainer.json's features are installed before its onCreateCommand, so their downloads get the TLS settings here
COPY tls.sh /root/
RUN tr -d '\r' < /root/tls.sh | bash || true
ARG NODE_OPTIONS=--tls-cipher-list=TLS_AES_256_GCM_SHA384:TLS_CHACHA20_POLY1305_SHA256:TLS_AES_128_GCM_SHA256:HIGH:!kDHE:!aNULL:!PSK:!SRP:!CAMELLIA

# Takes finite-field Diffie-Hellman out of Python's own list of ciphers. The colons keep its length.
RUN grep -rl :DHE+AES: /usr/local/lib | xargs -r sed -i 's/:DHE+AES:/:!kDHE:::/'

USER vscode

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

RUN echo "[[ -d .venv ]] && source .venv/bin/activate || export PATH=\$PATH" >> /home/vscode/.bashrc
