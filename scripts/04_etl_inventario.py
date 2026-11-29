#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
=============================================================================
 Script 04 - ETL de inventario: XML -> JSON
 Red-Andina Telecom | Suite NetDevOps
-----------------------------------------------------------------------------
 Objetivo:
   * Leer datos/inventario_regional.xml (ficha tecnica de los 5 routers).
   * Validar que cada router tenga exactamente 3 Loopbacks registradas.
   * Transformar la informacion a una estructura JSON limpia.
   * Guardar datos/inventario_regional.json con indent=4.
=============================================================================
"""

import json
import os
import sys
import xml.etree.ElementTree as ET
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
XML_PATH = os.path.join(BASE_DIR, "datos", "inventario_regional.xml")
JSON_PATH = os.path.join(BASE_DIR, "datos", "inventario_regional.json")

LOOPBACKS_ESPERADAS = 3


def leer_xml(ruta):
    """Lee el XML y devuelve la lista de routers como diccionarios."""
    arbol = ET.parse(ruta)
    raiz = arbol.getroot()

    routers = []
    for nodo in raiz.findall("router"):
        router = {
            "hostname": (nodo.findtext("hostname") or "").strip(),
            "ip_gestion": (nodo.findtext("ip_gestion") or "").strip(),
            "sede": (nodo.findtext("sede") or "").strip(),
            "modelo": (nodo.findtext("modelo") or "").strip(),
            "total_loopbacks": int((nodo.findtext("total_loopbacks") or "0").strip()),
        }
        routers.append(router)

    return routers


def validar(routers):
    """Valida integridad basica del inventario."""
    errores = []
    if not routers:
        errores.append("El XML no contiene nodos <router>.")

    for router in routers:
        if not router["hostname"] or not router["ip_gestion"]:
            errores.append(f"Router incompleto: {router}")
        if router["total_loopbacks"] != LOOPBACKS_ESPERADAS:
            errores.append(
                f"{router['hostname']}: se esperaban {LOOPBACKS_ESPERADAS} "
                f"Loopbacks y se encontraron {router['total_loopbacks']}."
            )
    return errores


def main():
    print("=" * 70)
    print(" ETL DE INVENTARIO REGIONAL: XML -> JSON")
    print("=" * 70)

    if not os.path.exists(XML_PATH):
        print(f"[ERROR] No existe el archivo {XML_PATH}")
        sys.exit(1)

    routers = leer_xml(XML_PATH)
    errores = validar(routers)

    if errores:
        print("[ERROR] Validacion fallida:")
        for error in errores:
            print(f"   - {error}")
        sys.exit(1)

    print(f"[OK] XML valido: {len(routers)} routers, "
          f"{LOOPBACKS_ESPERADAS} Loopbacks por router.")

    inventario = {
        "operadora": "Red-Andina Telecom",
        "region": "Ancash",
        "fecha_generacion": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "total_routers": len(routers),
        "total_loopbacks": sum(r["total_loopbacks"] for r in routers),
        "routers": routers,
    }

    with open(JSON_PATH, "w", encoding="utf-8") as archivo:
        json.dump(inventario, archivo, indent=4, ensure_ascii=False)

    print(f"[OK] JSON generado: {JSON_PATH}")
    print(json.dumps(inventario, indent=4, ensure_ascii=False))


if __name__ == "__main__":
    main()
