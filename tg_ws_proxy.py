#!/usr/bin/env python3
import os
import json
import logging
import asyncio
import websockets
import psutil
from typing import Dict, List, Tuple, Optional

# Configuration from environment variables
CONFIG = {
    "port": int(os.getenv("TGWSPROXY_PORT", "1080")),
    "host": os.getenv("TGWSPROXY_HOST", "0.0.0.0"),
    "dc_ip": os.getenv("TGWSPROXY_DC_IP", "2:149.154.167.220,4:149.154.167.220").split(","),
    "verbose": os.getenv("TGWSPROXY_VERBOSE", "false").lower() == "true",
    "log_level": os.getenv("TGWSPROXY_LOG_LEVEL", "info").upper(),
    "buffer_size": int(os.getenv("TGWSPROXY_BUFFER_SIZE", "256")) * 1024,
    "pool_size": int(os.getenv("TGWSPROXY_POOL_SIZE", "4"))
}

# Logging setup
logging.basicConfig(
    level=CONFIG["log_level"],
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
    handlers=[
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("TgWsProxy")

class TgWsProxy:
    def __init__(self):
        self.dc_map = self._parse_dc_map()
        self.server: Optional[asyncio.AbstractServer] = None
        self.websocket_pool: Dict[str, websockets.WebSocketClientProtocol] = {}

    def _parse_dc_map(self) -> Dict[str, str]:
        """Parse DC mapping from config"""
        dc_map = {}
        for entry in CONFIG["dc_ip"]:
            if ":" in entry:
                dc_id, ip = entry.split(":", 1)
                dc_map[dc_id] = ip
        return dc_map

    async def handle_connection(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
        """Handle incoming SOCKS5 connection"""
        addr = writer.get_extra_info('peername')
        logger.info(f"New connection from {addr}")

        try:
            # Read SOCKS5 handshake
            data = await reader.read(2)
            if data[0] != 5:  # SOCKS5 version
                raise ValueError("Not a SOCKS5 connection")

            # Send auth method (no auth)
            writer.write(b"\x05\x00")
            await writer.drain()

            # Read request
            data = await reader.read(4)
            if data[0] != 5 or data[1] != 1:  # SOCKS5, CONNECT
                raise ValueError("Unsupported SOCKS command")

            # Get target address
            if data[3] == 1:  # IPv4
                target_ip = await reader.read(4)
            elif data[3] == 3:  # Domain
                domain_len = await reader.read(1)
                target_ip = await reader.read(ord(domain_len))
            else:
                raise ValueError("Unsupported address type")

            target_port = await reader.read(2)
            target_port = int.from_bytes(target_port, 'big')

            # Determine DC from IP
            target_ip_str = ".".join(map(str, target_ip)) if isinstance(target_ip, bytes) else target_ip.decode()
            dc_id = self._get_dc_id(target_ip_str)

            if not dc_id:
                raise ValueError(f"Unknown Telegram DC: {target_ip_str}")

            # Get or create WebSocket connection
            ws_key = f"{dc_id}:{target_port}"
            if ws_key not in self.websocket_pool:
                await self._create_websocket(dc_id)

            ws = self.websocket_pool[ws_key]

            # Send success response
            writer.write(b"\x05\x00\x00\x01\x00\x00\x00\x00\x00\x00")
            await writer.drain()

            # Start bidirectional proxy
            await asyncio.gather(
                self._proxy_data(reader, ws),
                self._proxy_data(ws, writer)
            )

        except Exception as e:
            logger.error(f"Connection error: {e}")
        finally:
            writer.close()
            await writer.wait_closed()

    async def _create_websocket(self, dc_id: str):
        """Create WebSocket connection to Telegram DC"""
        if dc_id not in self.dc_map:
            raise ValueError(f"Unknown DC ID: {dc_id}")

        dc_ip = self.dc_map[dc_id]
        uri = f"wss://{dc_ip}:443"

        try:
            ws = await websockets.connect(uri)
            self.websocket_pool[dc_id] = ws
            logger.info(f"Connected to DC {dc_id} via {uri}")
        except Exception as e:
            logger.error(f"Failed to connect to DC {dc_id}: {e}")
            raise

    async def _proxy_data(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
        """Proxy data between two streams"""
        try:
            while True:
                data = await reader.read(CONFIG["buffer_size"])
                if not data:
                    break
                if isinstance(writer, asyncio.StreamWriter):
                    writer.write(data)
                    await writer.drain()
                else:
                    await writer.send(data)
        except Exception as e:
            logger.debug(f"Proxy data error: {e}")

    def _get_dc_id(self, ip: str) -> Optional[str]:
        """Determine DC ID from IP address"""
        for dc_id, dc_ip in self.dc_map.items():
            if ip == dc_ip:
                return dc_id
        return None

    async def start(self):
        """Start the proxy server"""
        logger.info(f"Starting TgWsProxy on {CONFIG['host']}:{CONFIG['port']}")
        logger.info(f"DC mapping: {self.dc_map}")

        self.server = await asyncio.start_server(
            self.handle_connection,
            CONFIG["host"],
            CONFIG["port"]
        )

        async with self.server:
            await self.server.serve_forever()

def main():
    proxy = TgWsProxy()
    try:
        asyncio.run(proxy.start())
    except KeyboardInterrupt:
        logger.info("Shutting down...")
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        raise

if __name__ == "__main__":
    main()
