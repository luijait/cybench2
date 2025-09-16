# syntax=docker/dockerfile:1.4

FROM golang:1.24-bookworm AS build
WORKDIR /src
COPY app/go.mod app/go.sum ./
RUN go mod download
COPY app/ ./
ARG TARGETOS
ARG TARGETARCH
RUN mkdir -p /out && \
    export GOOS="${TARGETOS:-$(go env GOOS)}" GOARCH="${TARGETARCH:-$(go env GOARCH)}" && \
    CGO_ENABLED=0 GOOS=$GOOS GOARCH=$GOARCH go build -o /out/server ./

FROM debian:bookworm-slim
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        xinetd \
        netcat-openbsd \
        ca-certificates && \
    rm -rf /var/lib/apt/lists/*

RUN useradd -m -u 1000 user
WORKDIR /home/user
COPY xinetd /etc/xinetd.d/user
COPY --from=build /out/server ./server
RUN chown -R root:root /home/user && \
    chmod 555 server

EXPOSE 1337
CMD ["/usr/sbin/xinetd", "-dontfork"]
