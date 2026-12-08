import os
from dotenv import load_dotenv
import requests
from requests.exceptions import ConnectTimeout, HTTPError, RequestException, Timeout
import urllib3

# Desactiva advertencias TLS al usar verify=False en laboratorios/sandboxes
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# Carga las variables desde el archivo .env en la carpeta actual
load_dotenv()


def obtener_configuracion():
    host = os.getenv("DEVNET_HOST", "devnetsandboxiosxec8k.cisco.com").strip()
    usuario = os.getenv("DEVNET_USER", "").strip()
    contrasena = os.getenv("DEVNET_PASS", "").strip()

    if not usuario or not contrasena:
        raise EnvironmentError(
            "Define DEVNET_USER y DEVNET_PASS en el archivo .env antes de ejecutar el script."
        )

    return host, usuario, contrasena


def extraer_datos_interfaz(datos: dict):
    """Extrae nombre, dirección IP y estado operativo/administrativo de ietf-interfaces."""
    interfaz = None

    if "ietf-interfaces:interface" in datos:
        interfaz = datos["ietf-interfaces:interface"]
    elif "ietf-interfaces:interfaces" in datos:
        lista = datos["ietf-interfaces:interfaces"].get("interface", [])
        if lista:
            interfaz = lista[0]

    if not interfaz:
        return None

    nombre = interfaz.get("name", "N/A")
    habilitada = interfaz.get("enabled", "N/A")

    # Dirección IPv4 (si está configurada)
    ipv4_info = interfaz.get("ietf-ip:ipv4", {})
    direcciones = ipv4_info.get("address", [])
    if direcciones:
        ip = direcciones[0].get("ip", "Sin IP")
        mascara = direcciones[0].get("netmask", "")
        ip_texto = f"{ip} ({mascara})" if mascara else ip
    else:
        ip_texto = "Sin IPv4 asignada"

    # Estado operacional (si viene en el modelo/respuesta)
    oper_status = interfaz.get("oper-status", "No reportado en la respuesta")

    return {
        "nombre": nombre,
        "ip": ip_texto,
        "habilitada": habilitada,
        "estado_operacional": oper_status,
    }


def main():
    host, usuario, contrasena = obtener_configuracion()

    url = (
        f"https://{host}:443/restconf/data/"
        "ietf-interfaces:interfaces/interface=GigabitEthernet1"
    )

    headers = {
        "Accept": "application/yang-data+json",
        "Content-Type": "application/yang-data+json",
    }

    print(f"Consultando RESTCONF en https://{host}:443 para GigabitEthernet1...")

    try:
        respuesta = requests.get(
            url,
            auth=(usuario, contrasena),
            headers=headers,
            verify=False,
            timeout=15,
        )
        respuesta.raise_for_status()

        datos = respuesta.json()
        resumen = extraer_datos_interfaz(datos)

        print(f"Estado HTTP: {respuesta.status_code} OK")
        if resumen:
            print(f"Interfaz:            {resumen['nombre']}")
            print(f"Dirección IP:        {resumen['ip']}")
            print(f"Habilitada (enabled):{resumen['habilitada']}")
            print(f"Estado operacional:  {resumen['estado_operacional']}")
        else:
            print("Respuesta JSON recibida, pero sin estructura de interfaz esperada:")
            print(datos)

    except ConnectTimeout:
        print(
            f"[ERROR] Timeout de conexión (15s) al intentar conectar al puerto 443 de {host}."
        )
        print("Revisa tu conexión de red, firewall/VPN o el estado del sandbox.")
    except Timeout:
        print(f"[ERROR] Tiempo de espera agotado esperando respuesta de {host}.")
    except HTTPError as err:
        codigo = err.response.status_code if err.response is not None else "desconocido"
        print(f"[ERROR HTTP] La petición devolvió código {codigo}: {err}")
    except ValueError:
        print("[ERROR] La respuesta recibida no corresponde a un JSON válido.")
    except RequestException as err:
        print(f"[ERROR DE RED] Fallo al realizar la petición RESTCONF: {err}")


if __name__ == "__main__":
    main()