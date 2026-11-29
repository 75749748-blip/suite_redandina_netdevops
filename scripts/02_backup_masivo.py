#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
=============================================================================
 Script 02 - Respaldo masivo de configuraciones y tablas de rutas
 Red-Andina Telecom | Suite NetDevOps
-----------------------------------------------------------------------------
 Objetivo:
   * Recorrer los 5 routers del segmento de gestion.
   * Extraer "show running-config" y "show ip route".
   * Guardar 2 archivos por router en backups/ con la fecha en el nombre:
        backups/running_<HOSTNAME>_<AAAA>.txt
        backups/rutas_<HOSTNAME>_<AAAA>.txt
   * Total esperado: 10 archivos.
=============================================================================
"""

import os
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

BACKUP_DIR = os.path.join(BASE_DIR, "backups")
os.makedirs(BACKUP_DIR, exist_ok=True)

ROUTERS = [
    {"hostname": "RTR-CORE-HUARAZ", "ip": "192.168.1.1"},
    {"hostname": "RTR-SUC-CARAZ", "ip": "192.168.1.2"},
    {"hostname": "RTR-SUC-CARHUAZ", "ip": "192.168.1.3"},
    {"hostname": "RTR-SUC-YUNGAY", "ip": "192.168.1.4"},
    {"hostname": "RTR-SUC-CHIMBOTE", "ip": "192.168.1.5"},
]


def conectar(router):
    return ConnectHandler(
        device_type="cisco_ios",
        host=router["ip"],
        username=SSH_USER,
        password=SSH_PASS,
        secret=SSH_PASS,
        timeout=30,
        conn_timeout=20,
        fast_cli=False,
        global_delay_factor=1.5,
        disabled_algorithms={"pubkeys": ["rsa-sha2-256", "rsa-sha2-512"]},
    )


def guardar(nombre_archivo, contenido):
    ruta = os.path.join(BACKUP_DIR, nombre_archivo)
    with open(ruta, "w", encoding="utf-8") as archivo:
        archivo.write(contenido)
    tamano = os.path.getsize(ruta)
    print(f"    -> {nombre_archivo} ({tamano} bytes)", flush=True)
    return ruta


def respaldar(router, anio):
    print(f"\n[+] Respladando {router['hostname']} ({router['ip']}) ...", flush=True)
    conexion = conectar(router)

    running = conexion.send_command("show running-config", read_timeout=120)
    rutas = conexion.send_command("show ip route", read_timeout=60)

    guardar(f"running_{router['hostname']}_{anio}.txt", running)
    guardar(f"rutas_{router['hostname']}_{anio}.txt", rutas)

    conexion.disconnect()


def main():
    print("=" * 70)
    print(" RESPALDO MASIVO DE CONFIGURACIONES - RED ANDINA")
    print("=" * 70)

    anio = datetime.now().strftime("%Y")
    inicio = time.time()
    exitos, fallos = 0, 0

    for router in ROUTERS:
        try:
            respaldar(router, anio)
            exitos += 1
        except NetmikoTimeoutException:
            fallos += 1
            print(f"[ERROR] Timeout SSH con {router['hostname']}", flush=True)
        except NetmikoAuthenticationException:
            fallos += 1
            print(f"[ERROR] Autenticacion fallida en {router['hostname']}", flush=True)
        except Exception as exc:  # noqa: BLE001
            fallos += 1
            print(f"[ERROR] {router['hostname']}: {exc}", flush=True)

    archivos = sorted(os.listdir(BACKUP_DIR))
    print("\n" + "=" * 70)
    print(f" RESUMEN: {exitos} routers respaldados / {fallos} con error")
    print(f" Archivos en backups/: {len(archivos)}")
    for nombre in archivos:
        print(f"   - {nombre}")
    print(f" Duracion: {time.time() - inicio:.1f} segundos")
    print("=" * 70)


if __name__ == "__main__":
    main()
