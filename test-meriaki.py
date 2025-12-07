#!/usr/bin/env python3
"""
Test połączenia z Meraki Sandbox - Windows
"""

import requests
import json

API_KEY = "0dfcb2e7c3fcf2b460ba976b4c24c6f34673c72c"
BASE_URL = "https://api.meraki.com/api/v1"

headers = {
    "X-Cisco-Meraki-API-Key": API_KEY,
    "Content-Type": "application/json"
}


def test_connection():
    print("=" * 50)
    print("  MERAKI SANDBOX - TEST POLACZENIA")
    print("=" * 50)

    # 1. Organizacje
    print("\n[1] Pobieranie organizacji...")
    try:
        response = requests.get(f"{BASE_URL}/organizations", headers=headers)

        if response.status_code == 200:
            orgs = response.json()
            print(f"    OK!  Znaleziono {len(orgs)} organizacji:")
            for org in orgs:
                print(f"    - {org['name']} (ID: {org['id']})")

            if orgs:
                org_id = orgs[0]['id']

                # 2.  Sieci
                print(f"\n[2] Pobieranie sieci...")
                response = requests.get(
                    f"{BASE_URL}/organizations/{org_id}/networks",
                    headers=headers
                )

                if response.status_code == 200:
                    networks = response.json()
                    print(f"    OK!  Znaleziono {len(networks)} sieci:")
                    for net in networks[:5]:
                        print(f"    - {net['name']}")

                    if networks:
                        net_id = networks[0]['id']

                        # 3. Urządzenia
                        print(f"\n[3] Pobieranie urzadzen...")
                        response = requests.get(
                            f"{BASE_URL}/networks/{net_id}/devices",
                            headers=headers
                        )

                        if response.status_code == 200:
                            devices = response.json()
                            print(f"    OK!  Znaleziono {len(devices)} urzadzen:")
                            for dev in devices[:5]:
                                name = dev.get('name', 'Brak nazwy')
                                model = dev.get('model', 'N/A')
                                print(f"    - {name} | Model: {model}")

                        # 4. Klienci
                        print(f"\n[4] Pobieranie klientow...")
                        response = requests.get(
                            f"{BASE_URL}/networks/{net_id}/clients",
                            headers=headers,
                            params={"timespan": 86400}
                        )

                        if response.status_code == 200:
                            clients = response.json()
                            print(f"    OK! Znaleziono {len(clients)} klientow (24h)")

                # 5.  Statusy urządzeń
                print(f"\n[5] Pobieranie statusow urzadzen...")
                response = requests.get(
                    f"{BASE_URL}/organizations/{org_id}/devices/statuses",
                    headers=headers
                )

                if response.status_code == 200:
                    statuses = response.json()
                    online = sum(1 for s in statuses if s.get('status') == 'online')
                    offline = sum(1 for s in statuses if s.get('status') != 'online')
                    print(f"    OK! Online: {online}, Offline: {offline}")

            print("\n" + "=" * 50)
            print("  SUKCES! Polaczenie z Meraki API dziala!")
            print("=" * 50)

        else:
            print(f"    BLAD: {response.status_code}")
            print(f"    {response.text}")

    except Exception as e:
        print(f"    BLAD: {e}")


if __name__ == "__main__":
    test_connection()
    input("\nNacisnij ENTER aby zamknac...")