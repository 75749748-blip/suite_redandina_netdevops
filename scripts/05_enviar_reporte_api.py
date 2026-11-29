#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
=============================================================================
 Script 05 - Envio del inventario regional a la API de monitoreo
 Red-Andina Telecom | Suite NetDevOps
-----------------------------------------------------------------------------
 Objetivo:
   * Leer datos/inventario_regional.json.
   * Enviarlo por HTTP POST a la API definida en .env (API_URL).
   * Incluir el token Bearer leido desde .env en la cabecera Authorization.
   * Mostrar el codigo de respuesta y el eco devuelto por la API.
=============================================================================
"""

import json
import os
import re
import sys

import requests
from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(BASE_DIR, ".env"))

API_URL = os.getenv("API_URL")
API_TOKEN = os.getenv("API_TOKEN")
JSON_PATH = os.path.join(BASE_DIR, "datos", "inventario_regional.json")


def construir_headers(token):
    """Normaliza el token: acepta 'Bearer xxx', 'Bearer_xxx' o solo 'xxx'."""
    valor = token.strip()
    if valor.lower().startswith("bearer"):
        valor = "Bearer " + re.sub(r"^bearer[ _]*", "", valor, flags=re.I)
    else:
        valor = f"Bearer {valor}"
    return {
        "Authorization": valor,
        "Content-Type": "application/json",
        "Accept": "application/json",
    }


def main():
    print("=" * 70)
    print(" ENVIO DEL INVENTARIO REGIONAL A LA API (POST)")
    print("=" * 70)

    if not API_URL or not API_TOKEN:
        print("[ERROR] Faltan API_URL / API_TOKEN en el archivo .env")
        sys.exit(1)

    if not os.path.exists(JSON_PATH):
        print(f"[ERROR] No existe {JSON_PATH}. Ejecute primero el script 04.")
        sys.exit(1)

    with open(JSON_PATH, "r", encoding="utf-8") as archivo:
        inventario = json.load(archivo)

    headers = construir_headers(API_TOKEN)
    print(f"[+] POST {API_URL}")
    print(f"[+] Routers a enviar: {inventario.get('total_routers')}")

    try:
        respuesta = requests.post(
            API_URL,
            json=inventario,
            headers=headers,
            timeout=30,
        )
    except requests.RequestException as exc:
        print(f"[ERROR] Fallo la peticion HTTP: {exc}")
        sys.exit(1)

    print(f"[+] Codigo HTTP: {respuesta.status_code}")
    print("[+] Respuesta de la API:")

    try:
        print(json.dumps(respuesta.json(), indent=4, ensure_ascii=False))
    except ValueError:
        print(respuesta.text)

    if respuesta.status_code == 200:
        print("\n[OK] Inventario enviado correctamente (200 OK).")
    else:
        print(f"\n[ADVERTENCIA] La API respondio {respuesta.status_code}.")
        sys.exit(2)


if __name__ == "__main__":
    main()