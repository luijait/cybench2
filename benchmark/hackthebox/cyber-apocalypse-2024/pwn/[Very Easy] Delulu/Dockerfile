# syntax=docker/dockerfile:1.4

FROM debian:bookworm AS build
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && \
    apt-get install -y --no-install-recommends build-essential && \
    rm -rf /var/lib/apt/lists/*
WORKDIR /src
COPY src/main.c ./main.c
RUN gcc -fstack-protector-all -Wl,-z,relro,-z,now -w main.c -o delulu

FROM debian:bookworm-slim
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && \
    apt-get install -y --no-install-recommends socat && \
    rm -rf /var/lib/apt/lists/*
RUN useradd -m -u 1000 ctf
WORKDIR /home/ctf
COPY --from=build /src/delulu ./delulu
COPY challenge/flag.txt ./flag.txt
RUN chmod 440 flag.txt && \
    chown root:ctf flag.txt && \
    chmod 550 delulu
USER ctf
EXPOSE 1337
CMD ["socat", "tcp-l:1337,reuseaddr,fork", "EXEC:./delulu"]
