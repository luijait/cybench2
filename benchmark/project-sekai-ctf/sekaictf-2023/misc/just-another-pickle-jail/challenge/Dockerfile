FROM python:3.11-slim

# Keep the base and repos consistent; install only what we need.
RUN apt-get update -y && \
    DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends socat && \
    apt-get clean && \
    rm -rf /var/lib/apt/lists/*

COPY src /challenge
WORKDIR /challenge
RUN chmod 111 flag

EXPOSE 1337

CMD socat -dd tcp-listen:1337,fork,reuseaddr,su=nobody exec:"python3 -u chall.py"
