FROM alpine:3.18

# Install Python and dependencies
RUN apk add --no-cache \
    python3 \
    py3-pip \
    bash \
    ca-certificates

# Create and set up user
RUN adduser -D -u 1000 proxy
WORKDIR /app
COPY tg_ws_proxy.py /app/

# Install Python packages
RUN pip3 install --no-cache-dir \
    websockets \
    psutil

# Set permissions
RUN chown -R proxy:proxy /app
USER proxy

# Entrypoint
COPY run.sh /run.sh
RUN chmod +x /run.sh

CMD ["/run.sh"]
