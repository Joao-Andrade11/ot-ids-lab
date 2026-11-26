"""
Simulador de CLP (PLC) Modbus/TCP de uma estação de bombeamento.

Processo simulado: um tanque de água com bomba de enchimento e válvula de saída.
O CLP roda uma lógica de controle simples a cada ciclo (scan), como um CLP real.

Mapa de memória Modbus (endereços começando em 0):
  Holding registers (função 3 lê, 6/16 escreve)
    HR0  nível do tanque (%)         -> atualizado pelo processo
    HR1  setpoint de nível (%)       -> operador ajusta pela IHM (padrão 70)
    HR2  limite de alarme alto (%)   -> intertravamento de segurança (padrão 90)
    HR3  alarme ativo (0/1)
  Coils (função 1 lê, 5/15 escreve)
    C0   bomba de enchimento (liga/desliga)
    C1   válvula de saída (aberta/fechada)
    C2   modo manual (1 = lógica automática desligada)
"""

import logging
import os
import threading
import time

from pymodbus.datastore import (
    ModbusSequentialDataBlock,
    ModbusServerContext,
    ModbusSlaveContext,
)
from pymodbus.device import ModbusDeviceIdentification
from pymodbus.server import StartTcpServer

HR_LEVEL, HR_SETPOINT, HR_ALARM_LIMIT, HR_ALARM = 0, 1, 2, 3
C_PUMP, C_VALVE, C_MANUAL = 0, 1, 2

logging.basicConfig(level=logging.INFO, format="%(asctime)s [PLC] %(message)s")
log = logging.getLogger("plc")


def build_context() -> ModbusServerContext:
    store = ModbusSlaveContext(
        co=ModbusSequentialDataBlock(0, [0, 1, 0] + [0] * 13),
        hr=ModbusSequentialDataBlock(0, [50, 70, 90, 0] + [0] * 12),
        di=ModbusSequentialDataBlock(0, [0] * 16),
        ir=ModbusSequentialDataBlock(0, [0] * 16),
        zero_mode=True,
    )
    return ModbusServerContext(slaves=store, single=True)


def scan_cycle(context: ModbusServerContext, period: float = 1.0) -> None:
    """Lógica do CLP: controla a bomba pelo setpoint e aciona o alarme."""
    slave = context[0]
    while True:
        level, setpoint, alarm_limit, _ = slave.getValues(3, HR_LEVEL, 4)
        pump, valve, manual = slave.getValues(1, C_PUMP, 3)

        if not manual:
            if level < setpoint - 5:
                pump = 1
            elif level >= setpoint:
                pump = 0

        # intertravamento: acima do limite de alarme, a bomba é desligada
        alarm = 1 if level >= alarm_limit else 0
        if alarm and not manual:
            pump = 0

        # física do tanque
        level += (3 if pump else 0) - (1 if valve else 0)
        level = max(0, min(level, 120))  # >100 = transbordo

        slave.setValues(1, C_PUMP, [pump])
        slave.setValues(3, HR_LEVEL, [level])
        slave.setValues(3, HR_ALARM, [alarm])

        state = f"nivel={level}% setpoint={setpoint}% alarme_lim={alarm_limit}% bomba={'ON' if pump else 'OFF'} manual={manual}"
        if level > 100:
            log.warning("TRANSBORDO DO TANQUE! %s", state)
        else:
            log.info(state)
        time.sleep(period)


def main() -> None:
    context = build_context()
    identity = ModbusDeviceIdentification(
        info_name={
            "VendorName": "LabOT",
            "ProductCode": "PLC-SIM",
            "ProductName": "Estacao de Bombeamento",
            "MajorMinorRevision": "1.0",
        }
    )
    threading.Thread(target=scan_cycle, args=(context,), daemon=True).start()
    host = os.environ.get("PLC_BIND", "0.0.0.0")
    port = int(os.environ.get("PLC_PORT", "502"))
    log.info("CLP ouvindo em %s:%s", host, port)
    StartTcpServer(context=context, identity=identity, address=(host, port))


if __name__ == "__main__":
    main()
