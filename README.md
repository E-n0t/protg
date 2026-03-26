# TgWsProxy for Home Assistant

Telegram WebSocket Proxy add-on for Home Assistant OS to bypass network restrictions.

## Features

- Bypasses Telegram blocking in restricted networks
- Works as a SOCKS5 proxy for Telegram clients
- Configurable through Home Assistant UI
- Lightweight and efficient

## Installation

1. Add this repository to your Home Assistant
2. Install the "TgWsProxy" add-on
3. Configure the add-on through the UI
4. Start the add-on

## Configuration

| Option | Description | Default |
|--------|-------------|---------|
| `port` | Proxy port | 1080 |
| `host` | Listen address | 0.0.0.0 |
| `dc_ip` | Telegram DC IP mappings | Standard Telegram IPs |
| `verbose` | Verbose logging | false |
| `log_level` | Logging level | info |
| `buffer_size_kb` | Buffer size in KB | 256 |
| `pool_size` | WebSocket pool size | 4 |

## Usage

After starting the add-on, configure your Telegram client to use:

