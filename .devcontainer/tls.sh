# Gives the programs in this dev container the same TLS settings as in CI. Node.js, ssh and curl's SFTP need their own.
sudo tee -a /etc/ssl/openssl.cnf <<'EOF'
[default]
config_diagnostics = 0
nodejs_conf = nodejs_init
[nodejs_init]
ssl_conf = ssl_init
[openssl_init]
ssl_conf = ssl_init
[ssl_init]
system_default = tls
[tls]
CipherString = DEFAULT:!kDHE:!kRSA:!SHA1:!PSK:@SECLEVEL=2
SignatureAlgorithms = ECDSA+SHA256:ECDSA+SHA384:ECDSA+SHA512:rsa_pss_pss_sha256:rsa_pss_pss_sha384:rsa_pss_pss_sha512:RSA-PSS+SHA256:RSA-PSS+SHA384:RSA-PSS+SHA512:RSA+SHA256:RSA+SHA384:RSA+SHA512
1.Groups = P-384:P-521:P-256
2.Groups = secp384r1:secp384r1:?-secp384r1/?*X25519MLKEM768:?SecP384r1MLKEM1024/?P-521:?*P-384:?P-521:?none/?P-256:?P-256
2.SignatureAlgorithms = $SignatureAlgorithms:?mldsa65:?mldsa87
EOF
sudo install -Dm644 /etc/ssl/openssl.cnf /usr/local/ssl/openssl.cnf
sudo mkdir -p /etc/gnutls
printf '%s\n' '[overrides]' 'tls-disabled-kx = dhe-rsa' 'tls-disabled-group = group-'{ffdhe{2048,3072,4096,6144,8192},x25519,x448} 'insecure-sig = dsa-sha'{1,224,256,384,512,3-{224,256,384,512}} 'insecure-sig = eddsa-ed'{25519,448} |
  sudo tee -a /etc/gnutls/config
sudo find /usr/lib/jvm -name java.security -exec sed -i 's/^jdk.tls.disabledAlgorithms=/&DiffieHellman, DSA, x25519, x448, Ed25519, Ed448, /' {} +
if wget --version | grep -q ssl/openssl; then echo 'ciphers = DEFAULT:!kDHE:!kRSA' | sudo tee -a /etc/wgetrc; fi

# Takes finite-field Diffie-Hellman out of Node.js's own list of ciphers. -z and $ leave alone the copy in its snapshot, which has a checksum.
sudo find /usr/local -path '*/bin/node' -type f -exec sed -zi 's/:!eNULL:!EXPORT\(:.*CAMELLIA\)$/:!NULL:!EXP:!DH\1/' {} +
printf '%s\n' 'Host *' '    KexAlgorithms -diffie-hellman-*' | sudo tee -a /etc/ssh/ssh_config
# ssh-keyscan doesn't read that line.
sudo sed -i 's/\(nistp521\|openssh.com\),diffie-/\1\x00diffie-/g' /usr/bin/ssh /usr/bin/ssh-keyscan
mkdir -p ~/.config && sudo mkdir -p /root/.config && echo 'proto = "-sftp,-scp,-rtmpe,-rtmpte"' | sudo tee -a /root/.config/curlrc >> ~/.config/curlrc
sudo dpkg --purge sq # an OpenPGP program that takes no TLS settings
