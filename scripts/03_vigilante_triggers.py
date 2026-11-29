#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
=============================================================================
 Script 03 - Sistema Vigilante (Triggers) y Manejo de Excepciones
 Red-Andina Telecom | Suite NetDevOps
-----------------------------------------------------------------------------
 Funciones:
   * Ejecuta 3 rondas de verificacion cada 15 segundos (configurable).
   * Trigger 1: si una interfaz monitoreada (FastEthernet0/1, Loopback10,
     Loopback20 o Loopback30) esta down / administratively down, ejecuta
     automaticamente "no shutdown" para levantarla.
   * Trigger 2: en RTR-CORE-HUARAZ valida que existan 4 vecinos OSPF en
     estado FULL; si hay menos, emite una ALERTA CRITICA.
   * try/except: si un router esta apagado o pierde la sesion SSH, el
     programa continua auditando el resto.
   * Bitacora: logs/auditoria_noc.log con marca de tiempo
     YYYY-MM-DD HH:MM:SS.
=============================================================================
"""

import os
import re
import time
from datetime import datetime

from dotenv import load_dotenv
from netmiko import ConnectHandler
from netmiko.exceptions import (
    NetmikoAuthenticationException,
    NetmikoTimeoutException,
)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(BASE_DIR, ".env"))

SSH_USER = os.getenv("SSH_USER")
SSH_PASS = os.getenv("SSH_PASS")

LOG_DIR = os.path.join(BASE_DIR, "logs")
os.makedirs(LOG_DIR, exist_ok=True)
LOG_FILE = os.path.join(LOG_DIR, "auditoria_noc.log")

RONDAS = int(os.getenv("RONDAS", "3"))
INTERVALO = int(os.getenv("INTERVALO", "15"))

ROUTERS = [
    {"hostname": "RTR-CORE-HUARAZ", "ip": "192.168.1.1"},
    {"hostname": "RTR-SUC-CARAZ", "ip": "192.168.1.2"},
    {"hostname": "RTR-SUC-CARHUAZ", "ip": "192.168.1.3"},
    {"hostname": "RTR-SUC-YUNGAY", "ip": "192.168.1.4"},
    {"hostname": "RTR-SUC-CHIMBOTE", "ip": "192.168.1.5"},
]

INTERFACES_VIGILADAS = ["FastEthernet0/1", "Loopback10", "Loopback20", "Loopback30"]
CORE = ROUTERS[0]
VECINOS_ESPERADOS = 4


def log(mensaje, nivel="INFO"):
    """Escribe en consola y en la bitacora de auditoria."""
    marca = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    linea = f"[{marca}] [{nivel}] {mensaje}"
    print(linea, flush=True)
    with open(LOG_FILE, "a", encoding="utf-8") as archivo:
        archivo.write(linea + "\n")


def conectar(router):
    return ConnectHandler(
        device_type="cisco_ios",
        host=router["ip"],
        username=SSH_USER,
        password=SSH_PASS,
        secret=SSH_PASS,
        timeout=20,
        conn_timeout=15,
        fast_cli=False,
        global_delay_factor=1.5,
        disabled_algorithms={"pubkeys": ["rsa-sha2-256", "rsa-sha2-512"]},
    )


PATRON_INTERFAZ = re.compile(
    r"^(?P<intf>\S+)\s+(?P<ip>\S+)\s+\S+\s+\S+\s+"
    r"(?P<estado>administratively down|up|down)\s+(?P<proto>up|down)\s*$"
)


def parsear_interfaces(salida):
    """Devuelve {interfaz: (estado, protocolo)} desde 'show ip interface brief'."""
    resultado = {}
    for linea in salida.splitlines():
        coincidencia = PATRON_INTERFAZ.match(linea.strip())
        if coincidencia:
            resultado[coincidencia.group("intf")] = (
                coincidencia.group("estado"),
                coincidencia.group("proto"),
            )
    return resultado


def vigilar_interfaces(router, conexion):
    """Trigger 1: autoreparacion de interfaces caidas."""
    salida = conexion.send_command("show ip interface brief", read_timeout=60)
    estados = parsear_interfaces(salida)

    for intf in INTERFACES_VIGILADAS:
        if intf not in estados:
            continue
        estado, protocolo = estados[intf]
        if estado == "up" and protocolo == "up":
            continue

        log(
            f"{router['hostname']}: interfaz {intf} en estado '{estado}/{protocolo}'. "
            f"TRIGGER 1 -> ejecutando 'no shutdown'.",
            "WARNING",
        )
        conexion.send_config_set([f"interface {intf}", "no shutdown"], read_timeout=60)

        # Verificacion posterior
        time.sleep(3)
        salida_post = conexion.send_command("show ip interface brief", read_timeout=60)
        estados_post = parsear_interfaces(salida_post)
        nuevo = estados_post.get(intf, ("desconocido", "desconocido"))
        if nuevo == ("up", "up"):
            log(f"{router['hostname']}: interfaz {intf} REPARADA (up/up).", "INFO")
        else:
            log(
                f"{router['hostname']}: interfaz {intf} sigue en "
                f"'{nuevo[0]}/{nuevo[1]}' tras la reparacion.",
                "ERROR",
            )


def vigilar_ospf(conexion):
    """Trigger 2: valida la vecindad OSPF del router core."""
    salida = conexion.send_command("show ip ospf neighbor", read_timeout=60)
    vecinos = [l for l in salida.splitlines() if "FULL" in l]
    total = len(vecinos)

    if total < VECINOS_ESPERADOS:
        log(
            f"ALERTA CRITICA: RTR-CORE-HUARAZ solo tiene {total}/{VECINOS_ESPERADOS} "
            f"vecinos OSPF activos.",
            "CRITICAL",
        )
        for linea in salida.splitlines()[1:]:
            if linea.strip():
                log(f"  vecindad: {linea.strip()}", "DEBUG")
    else:
        log(f"RTR-CORE-HUARAZ: {total} vecinos OSPF activos (OK).", "INFO")


def auditar_router(router):
    """Audita un router completo; cualquier fallo SSH se captura aqui."""
    try:
        conexion = conectar(router)
        try:
            vigilar_interfaces(router, conexion)
        finally:
            conexion.disconnect()
    except NetmikoTimeoutException:
        log(
            f"Router {router['hostname']} ({router['ip']}) INALCANZABLE: "
            f"timeout de conexion SSH.",
            "ERROR",
        )
    except NetmikoAuthenticationException:
        log(
            f"Router {router['hostname']} ({router['ip']}): autenticacion SSH fallida.",
            "ERROR",
        )
    except Exception as exc:  # noqa: BLE001
        log(f"Router {router['hostname']} ({router['ip']}): error -> {exc}", "ERROR")


def auditar_ospf_core():
    try:
        conexion = conectar(CORE)
        try:
            vigilar_ospf(conexion)
        finally:
            conexion.disconnect()
    except NetmikoTimeoutException:
        log(f"RTR-CORE-HUARAZ INALCANZABLE: no se pudo validar OSPF.", "CRITICAL")
    except Exception as exc:  # noqa: BLE001
        log(f"Error validando OSPF en RTR-CORE-HUARAZ -> {exc}", "ERROR")


def main():
    log("=" * 62)
    log(" INICIO DEL SISTEMA VIGILANTE - RED ANDINA TELECOM")
    log(f" Rondas: {RONDAS} | Intervalo: {INTERVALO}s")
    log("=" * 62)

    for ronda in range(1, RONDAS + 1):
        log(f"--- RONDA {ronda}/{RONDAS} ---")

        for router in ROUTERS:
            auditar_router(router)

        auditar_ospf_core()

        if ronda < RONDAS:
            log(f"Esperando {INTERVALO} segundos para la siguiente ronda...")
            time.sleep(INTERVALO)

    log(" FIN DEL MONITOREO - revision completada")


if __name__ == "__main__":
    main()
