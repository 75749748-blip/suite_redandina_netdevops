# Suite RedAndina NetDevOps

Automatización de la red regional **Áncash** de *Red-Andina Telecom*: aprovisionamiento
masivo por SSH, respaldo de configuraciones, monitoreo con autoreparación, inventario
XML → JSON y consumo de APIs.

---

## 1. Topología del laboratorio

Laboratorio desplegado en **GNS3** con 5 routers Cisco IOS (c3745, IOS 12.4(25d)),
un switch Ethernet central, un nodo NAT hacia Internet y el nodo de automatización
Linux (`Nodo-Automatizacion`, Debian 12, `192.168.1.100`).

```
                    ┌──────────────────────────────┐
                    │      SW-CORE (Ethernet)      │
                    └──┬───┬───┬───┬───┬───┬───┬───┘
                       │   │   │   │   │   │   │
        Fa0/1          │   │   │   │   │   │   │        eth0
   ┌───────────────────┘   │   │   │   │   │   └──────────────────┐
   │                       │   │   │   │   │                      │
┌──┴──────────────┐  ┌─────┴─┐ │   │   │ ┌─┴──────────────┐  ┌────┴─────────────┐
│ RTR-CORE-HUARAZ │  │ CARAZ │ │   │   │ │ CHIMBOTE       │  │ Nodo-Automatiz.  │
│ 192.168.1.1     │  │ .2    │ │   │   │ │ 192.168.1.5    │  │ 192.168.1.100    │
└─────────────────┘  └───────┘ │   │   │ └────────────────┘  └──────────────────┘
                        ┌──────┴─┐ │ ┌─┴────────┐
                        │CARHUAZ │ │ │ YUNGAY   │        ┌──────────────┐
                        │ .3     │ │ │ .4       │        │ NAT-INTERNET │
                        └────────┘ │ └──────────┘        │  (uplink)    │
                                   │                     └──────────────┘
                            (segmento de gestión 192.168.1.0/24)
```

## 2. Direccionamiento

| Dispositivo | Interfaz | IP de gestión | Loopback 10 (Gestión) | Loopback 20 (Clientes) | Loopback 30 (Servicios) |
|---|---|---|---|---|---|
| RTR-CORE-HUARAZ | Fa0/1 | 192.168.1.1/24 | 10.1.10.1/32 | 10.1.20.1/32 | 10.1.30.1/32 |
| RTR-SUC-CARAZ | Fa0/1 | 192.168.1.2/24 | 10.2.10.1/32 | 10.2.20.1/32 | 10.2.30.1/32 |
| RTR-SUC-CARHUAZ | Fa0/1 | 192.168.1.3/24 | 10.3.10.1/32 | 10.3.20.1/32 | 10.3.30.1/32 |
| RTR-SUC-YUNGAY | Fa0/1 | 192.168.1.4/24 | 10.4.10.1/32 | 10.4.20.1/32 | 10.4.30.1/32 |
| RTR-SUC-CHIMBOTE | Fa0/1 | 192.168.1.5/24 | 10.5.10.1/32 | 10.5.20.1/32 | 10.5.30.1/32 |
| Nodo-Automatizacion | eth0 | 192.168.1.100/24 | — | — | — |

**Acceso remoto:** SSH versión 2, usuario `admin` (privilegio 15), dominio
`redandina.local`, claves RSA de 1024 bits. **OSPF** proceso 1, área 0.

## 3. Estructura del proyecto

```
suite_redandina_netdevops/
├── .env                     # credenciales reales (NO se versiona)
├── .env.example             # plantilla de variables
├── .gitignore               # remediación OWASP
├── README.md
├── requirements.txt
├── scripts/
│   ├── 01_aprovisionar_red.py
│   ├── 02_backup_masivo.py
│   ├── 03_vigilante_triggers.py
│   ├── 04_etl_inventario.py
│   └── 05_enviar_reporte_api.py
├── backups/                 # 10 respaldos generados
├── datos/
│   ├── inventario_regional.xml
│   └── inventario_regional.json
├── logs/
│   └── auditoria_noc.log
└── postman/
    └── RedAndina_NOC_Collection.json
```

## 4. Requisitos

* Python 3.10+
* Acceso SSH a los 5 routers (segmento `192.168.1.0/24`)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env      # completar credenciales
```

## 5. Ejecución

| Script | Comando | Resultado |
|---|---|---|
| 01 | `python3 scripts/01_aprovisionar_red.py` | 15 Loopbacks + OSPF en los 5 routers |
| 02 | `python3 scripts/02_backup_masivo.py` | 10 archivos en `backups/` |
| 03 | `python3 scripts/03_vigilante_triggers.py` | 3 rondas de monitoreo, `logs/auditoria_noc.log` |
| 04 | `python3 scripts/04_etl_inventario.py` | `datos/inventario_regional.json` |
| 05 | `python3 scripts/05_enviar_reporte_api.py` | POST a la API (200 OK) |

Parámetros opcionales del vigilante:

```bash
RONDAS=3 INTERVALO=15 python3 scripts/03_vigilante_triggers.py
```

## 6. Seguridad (OWASP Top 10)

* **A02 / A05 – Fallas criptográficas y de configuración:** las credenciales viven
  únicamente en `.env`; el código las lee con `python-dotenv`.
* `.gitignore` bloquea `.env`, `__pycache__/`, entornos virtuales y logs temporales.
* `.env.example` documenta los nombres de las variables sin valores reales.
* Acceso a los routers exclusivamente por **SSH v2** (`transport input ssh`).

## 7. Colección Postman

`postman/RedAndina_NOC_Collection.json` contiene 3 peticiones con Bearer Token:

1. **GET** `https://httpbin.org/get?sede=Huaraz&router=RTR-CORE-HUARAZ`
2. **POST** `https://httpbin.org/post` (body: `inventario_regional.json`)
3. **PUT** `https://httpbin.org/put` (body: `{"interfaz": "Loopback10", "estado": "ACTIVO"}`)

## 8. Evidencias de ejecución

El informe consolidado `evidencias/informe_evidencias.pdf` reúne las salidas reales de cada
fase: topología del laboratorio, vecindad OSPF, respaldos, prueba de estrés, Postman y Git.

* `evidencias/topologia_gns3.png` — laboratorio GNS3 con los ocho nodos activos (5 routers, switch SW-CORE, NAT y nodo de automatización).
* `evidencias/newman_postman_*.txt` — colección ejecutada (3/3 peticiones, 6 aserciones).
* `logs/` — aprovisionamiento, respaldos, auditoría del vigilante y envío a la API.

## 9. Autor

Ivan — Red-Andina Telecom, Región Áncash.
