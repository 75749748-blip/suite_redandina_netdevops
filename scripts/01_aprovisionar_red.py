#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
=============================================================================
 Script 01 - Aprovisionamiento masivo de la red regional Ancash
 Red-Andina Telecom | Suite NetDevOps
-----------------------------------------------------------------------------
 Objetivo:
   * Conectarse por SSH (Netmiko) a los 5 routers del segmento de gestion.
   * Crear las 3 interfaces Loopback (10/20/30) con su IP y descripcion.
   * Configurar OSPF proceso 1, area 0, publicando la LAN de gestion y
     las redes /32 de cada Loopback.
   * Guardar la configuracion (write memory).

 Credenciales: se leen de .env (nunca se escriben en el codigo).
=============================================================================
"""

import os
import sys
import time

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

# ---------------------------------------------------------------------------
# Inventario regional (lista de diccionarios)
# ---------------------------------------------------------------------------
ROUTERS = [
    {
        "hostname": "RTR-CORE-HUARAZ",
        "ip": "192.168.1.1",
        "sede": "Huaraz",
        "loopbacks": [
            {"name": "Loopback10", "ip": "10.1.10.1", "desc": "Gestion - Sede Huaraz"},
            {"name": "Loopback20", "ip": "10.1.20.1", "desc": "Clientes - Sede Huaraz"},
            {"name": "Loopback30", "ip": "10.1.30.1", "desc": "Servicios - Sede Huaraz"},
        ],
    },
    {
        "hostname": "RTR-SUC-CARAZ",
        "ip": "192.168.1.2",
        "sede": "Caraz",
        "loopbacks": [
            {"name": "Loopback10", "ip": "10.2.10.1", "desc": "Gestion - Sede Caraz"},
            {"name": "Loopback20", "ip": "10.2.20.1", "desc": "Clientes - Sede Caraz"},
            {"name": "Loopback30", "ip": "10.2.30.1", "desc": "Servicios - Sede Caraz"},
        ],
    },
    {
        "hostname": "RTR-SUC-CARHUAZ",
        "ip": "192.168.1.3",
        "sede": "Carhuaz",
        "loopbacks": [
            {"name": "Loopback10", "ip": "10.3.10.1", "desc": "Gestion - Sede Carhuaz"},
            {"name": "Loopback20", "ip": "10.3.20.1", "desc": "Clientes - Sede Carhuaz"},
            {"name": "Loopback30", "ip": "10.3.30.1", "desc": "Servicios - Sede Carhuaz"},
        ],
    },
    {
        "hostname": "RTR-SUC-YUNGAY",
        "ip": "192.168.1.4",
        "sede": "Yungay",
        "loopbacks": [
            {"name": "Loopback10", "ip": "10.4.10.1", "desc": "Gestion - Sede Yungay"},
            {"name": "Loopback20", "ip": "10.4.20.1", "desc": "Clientes - Sede Yungay"},
            {"name": "Loopback30", "ip": "10.4.30.1", "desc": "Servicios - Sede Yungay"},
        ],
    },
    {
        "hostname": "RTR-SUC-CHIMBOTE",
        "ip": "192.168.1.5",
        "sede": "Chimbote",
        "loopbacks": [
            {"name": "Loopback10", "ip": "10.5.10.1", "desc": "Gestion - Sede Chimbote"},
            {"name": "Loopback20", "ip": "10.5.20.1", "desc": "Clientes - Sede Chimbote"},
            {"name": "Loopback30", "ip": "10.5.30.1", "desc": "Servicios - Sede Chimbote"},
        ],
    },
]


def conectar(router):
    """Abre una sesion SSH con el router indicado."""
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
        # IOS 12.4 solo soporta host-key ssh-rsa (SHA1)
        disabled_algorithms={"pubkeys": ["rsa-sha2-256", "rsa-sha2-512"]},
    )


def construir_comandos(router):
    """Genera la lista de comandos IOS para un router."""
    comandos = []

    # 1) Interfaces Loopback con IP /32 y descripcion por sede/servicio
    for lb in router["loopbacks"]:
        comandos.extend(
            [
                f"interface {lb['name']}",
                f"description {lb['desc']}",
                f"ip address {lb['ip']} 255.255.255.255",
                "no shutdown",
                "exit",
            ]
        )

    # 2) Enrutamiento dinamico OSPF proceso 1, area 0
    comandos.extend(
        [
            "router ospf 1",
            f"router-id {router['ip']}",
            "network 192.168.1.0 0.0.0.255 area 0",
        ]
    )
    for lb in router["loopbacks"]:
        comandos.append(f"network {lb['ip']} 0.0.0.0 area 0")
    comandos.append("exit")

    return comandos


def aprovisionar(router):
    print(f"\n[+] Conectando a {router['hostname']} ({router['ip']}) ...", flush=True)
    conexion = conectar(router)

    comandos = construir_comandos(router)
    salida = conexion.send_config_set(comandos, read_timeout=90)
    print(salida)

    # Verificacion de las Loopbacks creadas
    verif = conexion.send_command("show ip interface brief | include Loopback")
    print(f"[+] Loopbacks en {router['hostname']}:\n{verif}", flush=True)

    conexion.save_config()
    print(f"[OK] Configuracion guardada en {router['hostname']}", flush=True)
    conexion.disconnect()


def main():
    if not SSH_USER or not SSH_PASS:
        print("[ERROR] Faltan SSH_USER / SSH_PASS en el archivo .env")
        sys.exit(1)

    print("=" * 70)
    print(" APROVISIONAMIENTO MASIVO - RED REGIONAL ANCASH")
    print("=" * 70)

    inicio = time.time()
    exitos, fallos = 0, 0

    for router in ROUTERS:
        try:
            aprovisionar(router)
            exitos += 1
        except NetmikoTimeoutException:
            fallos += 1
            print(f"[ERROR] Timeout SSH con {router['hostname']} ({router['ip']})")
        except NetmikoAuthenticationException:
            fallos += 1
            print(f"[ERROR] Autenticacion fallida en {router['hostname']}")
        except Exception as exc:  # noqa: BLE001
            fallos += 1
            print(f"[ERROR] {router['hostname']}: {exc}")

    print("\n" + "=" * 70)
    print(f" RESUMEN: {exitos} routers aprovisionados / {fallos} con error")
    print(f" Duracion: {time.time() - inicio:.1f} segundos")
    print("=" * 70)


if __name__ == "__main__":
    main()
