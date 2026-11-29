# Guía de demostración en vivo — Red-Andina Telecom (Áncash)

Orden recomendado para la exposición. Cada bloque indica **qué abrir**, **qué ejecutar** y **qué debe verse**.

## 0. Antes de empezar (5 minutos)

1. Abrir **GNS3** y el proyecto `RED-ANDINA-ANCASH-FINAL`; pulsar ▶ (Start all). Esperar a que los 8 nodos queden en verde.
2. Abrir **Windows Terminal** y conectar al nodo de automatización (ver §2). Dejar la sesión lista.
3. Abrir **Postman** con la colección `RedAndina_NOC_Collection` ya importada.
4. Abrir el informe `evidencias/informe_evidencias.pdf` en una pestaña aparte.

## 1. Topología en GNS3 (§1)

- **Abrir:** GNS3 → proyecto `RED-ANDINA-ANCASH-FINAL`.
- **Mostrar:** 5 routers 3745, el switch Ethernet `SW-CORE` en el centro, `NAT-INTERNET` y `Nodo-Automatizacion`.
- **Consola de `RTR-CORE-HUARAZ`** (clic derecho → Console, usuario `admin` / `Cisco123!`):

```
show ip ospf neighbor          ! 4 vecinos FULL
show ip route ospf             ! 15 rutas /32 de las Loopbacks
show ip interface brief        ! Fa0/1 up + Loopback10/20/30 up
```

## 2. Nodo de automatización (Debian 12, 192.168.1.100)

- **Abrir:** Windows Terminal y conectar:

```
ssh -i $env:LOCALAPPDATA\Temp\opencode\lab\id_ed25519 analyst@192.168.1.100
cd suite_redandina_netdevops
source /home/analyst/venv/bin/activate
```

- **Comprobar conectividad:** `for i in 1 2 3 4 5; do ping -c1 192.168.1.$i | tail -2; done`

### §4 Aprovisionamiento y respaldos

```
python scripts/01_aprovisionar_red.py     # 15 Loopbacks + OSPF
python scripts/02_backup_masivo.py        # 5 routers, 10 archivos en backups/
ls -l backups/
```

### §5 Vigilante con triggers

```
python scripts/03_vigilante_triggers.py    # ronda completa: Trigger 1 y Trigger 2
tail -5 logs/auditoria_noc.log
```

Demostración de Trigger 1 (autorreparación), en la consola del router:

```
interface Loopback20
 shutdown
```

El vigilante detecta la interfaz caída, ejecuta `no shutdown` y lo registra en el log.

### §6 Inventario XML → JSON y API

```
python scripts/04_etl_inventario.py        # datos/inventario_regional.json
python scripts/05_enviar_reporte_api.py    # POST con Bearer token → 200 OK
```

## 3. Postman (§6)

- **Abrir:** Postman → colección `RedAndina_NOC_Collection`.
- **Mostrar:** las tres peticiones (GET, POST, PUT) y la cabecera `Authorization: Bearer …`.
- **Ejecutar:** menú `⋯` de la colección → **Run** → **Start run**.
- **Debe verse:** `All 6 · Passed 6 · Failed 0 · 0 errores`, cada petición con `200`.

## 4. Repositorio y Git (§7)

- **Abrir:** https://github.com/75749748-blip/suite_redandina_netdevops (pestaña **Network** para el grafo).
- **En el nodo o en VS Code:**

```
git log --graph --oneline --all --decorate
git status --short --branch      # ## main...origin/main
```

## 5. Informe de evidencias

- **Abrir:** `evidencias/informe_evidencias.pdf` (13 páginas).
- Recorrer: cumplimiento, topología, ping/SSH, OSPF, estructura, aprovisionamiento, respaldos, vigilante, XML→JSON, Postman (consola y GUI) e historial Git.

## Archivos que respaldan cada fase

| Fase | Archivo / carpeta |
| --- | --- |
| 1 Topología y SSH | `evidencias/topologia_gns3.png`, `informe` §1–§2 |
| 2 Estructura y OWASP | `README.md`, `.env.example`, `.gitignore` |
| 3 Aprovisionamiento y backups | `backups/` (10 archivos), `scripts/01`, `scripts/02` |
| 4 Vigilante | `logs/auditoria_noc.log`, `scripts/03` |
| 5 XML→JSON y API | `datos/inventario_regional.xml|json`, `scripts/04`, `scripts/05` |
| 6 Postman | `postman/RedAndina_NOC_Collection.json`, `evidencias/postman/` |
| 7 Git | ramas `feature/*` fusionadas en `main` |
