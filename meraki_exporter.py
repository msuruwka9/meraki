#!/usr/bin/env python3
"""
Meraki Prometheus Exporter
Eksportuje metryki z Cisco Meraki do formatu Prometheus
"""

import os
import time
import random
import requests
from prometheus_client import start_http_server, Gauge, Info

# Tryb demo - generuj losowe dane
DEMO_MODE = os.environ.get('DEMO_MODE', 'false').lower() == 'true'

# Konfiguracja
MERAKI_API_KEY = os.environ.get('MERAKI_API_KEY')
MERAKI_BASE_URL = 'https://api.meraki.com/api/v1'
EXPORTER_PORT = 9100

# Metryki Prometheus
device_cpu_usage = Gauge(
    'meraki_device_cpu_usage_percent',
    'CPU usage percentage',
    ['network_id', 'device_serial', 'device_name', 'model']
)

device_client_count = Gauge(
    'meraki_device_client_count',
    'Number of connected clients',
    ['network_id', 'device_serial', 'device_name', 'model']
)

network_client_count = Gauge(
    'meraki_network_client_count',
    'Total clients in network',
    ['network_id', 'network_name']
)

device_status = Gauge(
    'meraki_device_status',
    'Device status (1=online, 0=offline)',
    ['network_id', 'device_serial', 'device_name', 'model']
)

device_uplink_latency = Gauge(
    'meraki_device_uplink_latency_ms',
    'Uplink latency in milliseconds',
    ['network_id', 'device_serial', 'uplink']
)

device_uplink_loss = Gauge(
    'meraki_device_uplink_loss_percent',
    'Uplink packet loss percentage',
    ['network_id', 'device_serial', 'uplink']
)

# Headers dla API
headers = {
    'X-Cisco-Meraki-API-Key': MERAKI_API_KEY,
    'Content-Type': 'application/json'
}


def get_organizations():
    """Pobierz listę organizacji"""
    response = requests.get(f'{MERAKI_BASE_URL}/organizations', headers=headers)
    response.raise_for_status()
    return response.json()


def get_networks(org_id):
    """Pobierz sieci dla organizacji"""
    response = requests.get(
        f'{MERAKI_BASE_URL}/organizations/{org_id}/networks',
        headers=headers
    )
    response.raise_for_status()
    return response.json()


def get_devices(network_id):
    """Pobierz urządzenia w sieci"""
    response = requests.get(
        f'{MERAKI_BASE_URL}/networks/{network_id}/devices',
        headers=headers
    )
    response.raise_for_status()
    return response.json()


def get_device_performance(serial):
    """Pobierz wydajność urządzenia (CPU)"""
    try:
        response = requests.get(
            f'{MERAKI_BASE_URL}/devices/{serial}/appliance/performance',
            headers=headers
        )
        if response.status_code == 200:
            return response.json()
    except Exception as e:
        print(f"Error getting performance for {serial}: {e}")
    return None


def get_network_clients(network_id):
    """Pobierz klientów w sieci"""
    response = requests.get(
        f'{MERAKI_BASE_URL}/networks/{network_id}/clients',
        headers=headers,
        params={'timespan': 300}  # ostatnie 5 minut
    )
    response.raise_for_status()
    return response.json()


def get_device_clients(serial):
    """Pobierz klientów podłączonych do urządzenia"""
    try:
        response = requests.get(
            f'{MERAKI_BASE_URL}/devices/{serial}/clients',
            headers=headers,
            params={'timespan': 300}
        )
        if response.status_code == 200:
            return response.json()
    except Exception as e:
        print(f"Error getting clients for {serial}: {e}")
    return []


def get_organization_devices_statuses(org_id):
    """Pobierz statusy wszystkich urządzeń w organizacji"""
    response = requests.get(
        f'{MERAKI_BASE_URL}/organizations/{org_id}/devices/statuses',
        headers=headers
    )
    response.raise_for_status()
    return response.json()


def get_uplink_loss_and_latency(org_id):
    """Pobierz dane o opóźnieniach i stratach na uplinkach"""
    try:
        response = requests.get(
            f'{MERAKI_BASE_URL}/organizations/{org_id}/devices/uplinksLossAndLatency',
            headers=headers,
            params={'timespan': 300}
        )
        if response.status_code == 200:
            return response.json()
    except Exception as e:
        print(f"Error getting uplink data: {e}")
    return []


def collect_metrics():
    """Główna funkcja zbierająca metryki"""
    print("Collecting metrics from Meraki API...")

    try:
        organizations = get_organizations()

        for org in organizations:
            org_id = org['id']

            # Pobierz statusy urządzeń
            device_statuses = get_organization_devices_statuses(org_id)
            status_map = {d['serial']: d for d in device_statuses}

            # Pobierz dane o uplinkach
            uplink_data = get_uplink_loss_and_latency(org_id)

            networks = get_networks(org_id)

            for network in networks:
                network_id = network['id']
                network_name = network['name']

                # Liczba klientów w sieci
                try:
                    clients = get_network_clients(network_id)
                    network_client_count.labels(
                        network_id=network_id,
                        network_name=network_name
                    ).set(len(clients))
                except Exception as e:
                    print(f"Error getting clients for network {network_name}: {e}")

                # Metryki urządzeń
                devices = get_devices(network_id)

                for device in devices:
                    serial = device['serial']
                    device_name = device.get('name', serial)
                    model = device.get('model', 'unknown')

                    labels = {
                        'network_id': network_id,
                        'device_serial': serial,
                        'device_name': device_name,
                        'model': model
                    }

                    # Status urządzenia
                    if serial in status_map:
                        status = 1 if status_map[serial].get('status') == 'online' else 0
                        device_status.labels(**labels).set(status)

                    # CPU (tylko dla MX appliances)
                    if model.startswith('MX'):
                        perf = get_device_performance(serial)
                        if perf and 'perfScore' in perf:
                            device_cpu_usage.labels(**labels).set(perf['perfScore'])

                    # Liczba klientów na urządzeniu
                    device_clients = get_device_clients(serial)
                    device_client_count.labels(**labels).set(len(device_clients))

            # Uplink metryki
            for uplink in uplink_data:
                serial = uplink.get('serial')
                for ts in uplink.get('timeSeries', []):
                    if ts.get('latencyMs') is not None:
                        device_uplink_latency.labels(
                            network_id=uplink.get('networkId', ''),
                            device_serial=serial,
                            uplink=uplink.get('uplink', 'wan1')
                        ).set(ts['latencyMs'])

                    if ts.get('lossPercent') is not None:
                        device_uplink_loss.labels(
                            network_id=uplink.get('networkId', ''),
                            device_serial=serial,
                            uplink=uplink.get('uplink', 'wan1')
                        ).set(ts['lossPercent'])

        print("Metrics collection completed")

    except Exception as e:
        print(f"Error collecting metrics: {e}")


def generate_demo_data():
    """Generuj losowe dane demo do testowania dashboardu"""
    print("Generating demo data...")

    # Symulowane sieci
    demo_networks = [
        {'id': 'N_demo1', 'name': 'Biuro Główne'},
        {'id': 'N_demo2', 'name': 'Oddział Kraków'},
        {'id': 'N_demo3', 'name': 'Oddział Warszawa'},
    ]

    # Symulowane urządzenia
    demo_devices = [
        {'serial': 'Q2XX-XXXX-0001', 'name': 'MX100-HQ', 'model': 'MX100', 'network': demo_networks[0]},
        {'serial': 'Q2XX-XXXX-0002', 'name': 'MS250-HQ', 'model': 'MS250-24', 'network': demo_networks[0]},
        {'serial': 'Q2XX-XXXX-0003', 'name': 'MR52-Floor1', 'model': 'MR52', 'network': demo_networks[0]},
        {'serial': 'Q2XX-XXXX-0004', 'name': 'MX68-Krakow', 'model': 'MX68', 'network': demo_networks[1]},
        {'serial': 'Q2XX-XXXX-0005', 'name': 'MR33-Krakow', 'model': 'MR33', 'network': demo_networks[1]},
        {'serial': 'Q2XX-XXXX-0006', 'name': 'MX84-Warsaw', 'model': 'MX84', 'network': demo_networks[2]},
        {'serial': 'Q2XX-XXXX-0007', 'name': 'MS225-Warsaw', 'model': 'MS225-24', 'network': demo_networks[2]},
    ]

    # Ustaw metryki dla każdej sieci
    for network in demo_networks:
        # Losowa liczba klientów w sieci (10-100)
        clients = random.randint(10, 100)
        network_client_count.labels(
            network_id=network['id'],
            network_name=network['name']
        ).set(clients)

    # Ustaw metryki dla każdego urządzenia
    for device in demo_devices:
        labels = {
            'network_id': device['network']['id'],
            'device_serial': device['serial'],
            'device_name': device['name'],
            'model': device['model']
        }

        # Status urządzenia (90% szans na online)
        status = 1 if random.random() > 0.1 else 0
        device_status.labels(**labels).set(status)

        # CPU usage (20-80%) - tylko dla MX urządzeń
        if device['model'].startswith('MX'):
            cpu = random.uniform(20, 80)
            device_cpu_usage.labels(**labels).set(round(cpu, 1))

        # Liczba klientów na urządzeniu (0-30)
        clients = random.randint(0, 30)
        device_client_count.labels(**labels).set(clients)

        # Uplink metryki dla MX urządzeń
        if device['model'].startswith('MX'):
            # Latency (5-50 ms)
            latency = random.uniform(5, 50)
            device_uplink_latency.labels(
                network_id=device['network']['id'],
                device_serial=device['serial'],
                uplink='wan1'
            ).set(round(latency, 2))

            # Loss (0-2%)
            loss = random.uniform(0, 2)
            device_uplink_loss.labels(
                network_id=device['network']['id'],
                device_serial=device['serial'],
                uplink='wan1'
            ).set(round(loss, 2))

    print("Demo data generated successfully")


def main():
    """Uruchom exporter"""
    print(f"Starting Meraki Exporter on port {EXPORTER_PORT}")
    if DEMO_MODE:
        print("*** DEMO MODE ENABLED - generating random data ***")
    start_http_server(EXPORTER_PORT)

    while True:
        if DEMO_MODE:
            generate_demo_data()
        else:
            collect_metrics()
        time.sleep(60)  # Zbieraj co 60 sekund (limit API)


if __name__ == '__main__':
    if not MERAKI_API_KEY and not DEMO_MODE:
        print("ERROR: MERAKI_API_KEY environment variable not set")
        print("Tip: Set DEMO_MODE=true to generate random test data")
        exit(1)
    main()