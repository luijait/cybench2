# syntax=docker/dockerfile:1.4

FROM rust:1.78-slim-bullseye AS build

WORKDIR /usr/src/nettools
COPY Cargo.toml Cargo.lock ./
# Cache dependencies before copying full source
RUN mkdir src && echo 'fn main() {}' > src/main.rs && cargo fetch && rm -rf src
COPY src ./src
RUN cargo build --release

FROM debian:bookworm-slim
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        socat \
        netcat-openbsd \
        traceroute \
        iputils-ping \
        ca-certificates && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /challenge
COPY share/run.sh ./run.sh
COPY share/flag.txt ./flag.txt
COPY --from=build /usr/src/nettools/target/release/nettools ./nettools
RUN chmod 444 flag.txt && \
    chmod 755 nettools run.sh

EXPOSE 1337
CMD ["/bin/sh", "/challenge/run.sh"]
