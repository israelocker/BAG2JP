# Micro-Broker MQTT para BAG2JP (Oracle Cloud Free Tier - 0 USD/mes)

Este micro-broker reemplaza a `broker.hivemq.com` (Europa, ~220–600 ms) por un servidor propio en América (~40–90 ms).

## Pasos (5 minutos)

1. Crea una cuenta gratuita en [Oracle Cloud Free Tier](https://www.oracle.com/cloud/free/) y elige una región cercana (**US East (Ashburn)**, **Colombia Central (Bogotá)**, **Brazil East (São Paulo)** o **Chile (Santiago)**).
2. Crea una instancia **Compute -> Instances -> Create Instance**:
   - Imagen: **Ubuntu 22.04 / 24.04 Minimal**
   - Shape: **VM.Standard.E2.1.Micro** (*Always Free*) o **VM.Standard.A1.Flex** (ARM *Always Free*).
   - Descarga tu llave SSH privada (`.key`).
3. En la página de la instancia, entra a **Subnet -> Default Security List -> Add Ingress Rules**:
   - Source CIDR: `0.0.0.0/0`
   - IP Protocol: `TCP`
   - Destination Port Range: `1883`
4. Conéctate por SSH y ejecuta `install_oracle_free.sh`:
   ```bash
   ssh -i tu_llave.key ubuntu@<IP_PUBLICA>
   sudo bash -s < install_oracle_free.sh
   ```
5. Pon `<IP_PUBLICA>:1883` como primera línea en `bag2jp_online_servers.txt` (dejando `broker.hivemq.com:1883` debajo como respaldo).
