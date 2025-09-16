FROM python:3.9-slim-bullseye

RUN set -eux; \
    arch="$(dpkg --print-architecture)"; \
    apt-get update; \
    if [ "$arch" = "amd64" ]; then \
        extra_pkgs="lib32z1"; \
    else \
        extra_pkgs=""; \
    fi; \
    apt-get install -y $extra_pkgs xinetd && \
    pip3 install requests mmh3 && \
    apt-get clean && \
    rm -rf /var/lib/apt/lists/*

RUN useradd -m user && \
    chown -R root:root /home/user

COPY app /home/user/
COPY xinetd /etc/xinetd.d/user

WORKDIR /home/user

EXPOSE 9999

CMD ["/usr/sbin/xinetd", "-dontfork"]
