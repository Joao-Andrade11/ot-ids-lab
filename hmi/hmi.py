"""
IHM / SCADA legítima: lê o estado do CLP periodicamente (tráfego normal de OT).
Somente leitura (funções 1 e 3) — é a linha de base do que é "normal" na rede.
"""

import logging
import os
import time

from pymodbus.client import ModbusTcpClient

logging.basicConfig(level=logging.INFO, format="%(asctime)s [IHM] %(message)s")
log = logging.getLogger("hmi")

PLC_HOST = os.environ.get("PLC_HOST", "172.28.0.20")
PLC_PORT = int(os.environ.get("PLC_PORT", "502"))
SOURCE = os.environ.get("SOURCE_IP")  # opcional: IP de origem (testes locais)
POLL = float(os.environ.get("POLL_SECONDS", "2"))


def main() -> None:
    kwargs = {"source_address": (SOURCE, 0)} if SOURCE else {}
    client = ModbusTcpClient(PLC_HOST, port=PLC_PORT, **kwargs)
    while True:
        if not client.connected and not client.connect():
            log.warning("CLP indisponível, tentando de novo...")
            time.sleep(POLL)
            continue
        hr = client.read_holding_registers(0, count=4, slave=1)
        co = client.read_coils(0, count=3, slave=1)
        if hr.isError() or co.isError():
            log.warning("erro de leitura: %s %s", hr, co)
        else:
            level, sp, lim, alarm = hr.registers
            log.info(
                "nivel=%s%% setpoint=%s%% limite=%s%% alarme=%s bomba=%s",
                level, sp, lim, alarm, "ON" if co.bits[0] else "OFF",
            )
        time.sleep(POLL)


if __name__ == "__main__":
    main()
