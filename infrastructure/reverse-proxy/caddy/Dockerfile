# Rebuild Caddy with pinned Go and x/net releases containing the security fixes.
ARG CADDY_BASE_IMAGE=caddy:2.11-alpine@sha256:78bd35025c7ba85961dd149ae670315129954e77abe2383ac47c89106b35ade9

FROM golang:1.27.5-alpine@sha256:cf40e1b34de12ac6ed54971f02603801f1ae6071e4cf469d34af8b5f7ac5be3b AS caddy_builder
WORKDIR /caddy-build
COPY go.mod go.sum ./
RUN go version | grep -F 'go1.27.5' && \
    go mod download && go mod verify && \
    CGO_ENABLED=0 go build -mod=readonly -trimpath -o /go/bin/caddy github.com/caddyserver/caddy/v2/cmd/caddy && \
    go version -m /go/bin/caddy | tee /tmp/caddy-build-info && \
    grep -F 'go1.27.5' /tmp/caddy-build-info && \
    ! grep -F 'github.com/go-jose/go-jose/v3' /tmp/caddy-build-info

FROM ${CADDY_BASE_IMAGE}
COPY --from=caddy_builder /go/bin/caddy /usr/bin/caddy
# The locally built executable has no file capability. Ports are enabled by
# the container's ip_unprivileged_port_start sysctl; no capability is needed.
# v28.123.0: the base image is pinned by digest, so the package fixes published since are installed here.
RUN apk upgrade --no-cache
USER 10001:10001
