# Meraki Prometheus Exporter

System monitoringu sieci Cisco Meraki z wykorzystaniem Prometheus i Grafana.

## 📋 Opis projektu

Projekt składa się z trzech głównych komponentów:
- **Meraki Exporter** - eksporter metryk z Cisco Meraki API do formatu Prometheus
- **Prometheus** - system zbierania i przechowywania metryk
- **Grafana** - wizualizacja danych na dashboardach

### Eksportowane metryki

| Metryka | Opis |
|---------|------|
| `meraki_device_cpu_usage_percent` | Użycie CPU urządzenia (%) |
| `meraki_device_client_count` | Liczba podłączonych klientów na urządzenie |
| `meraki_network_client_count` | Całkowita liczba klientów w sieci |
| `meraki_device_status` | Status urządzenia (1=online, 0=offline) |
| `meraki_device_uplink_latency_ms` | Opóźnienie uplink (ms) |
| `meraki_device_uplink_loss_percent` | Utrata pakietów uplink (%) |

## 🛠️ Wymagania

- Docker
- Docker Compose
- Klucz API Cisco Meraki (opcjonalny - można użyć trybu demo)

## 🚀 Uruchomienie projektu

### Krok 1: Konfiguracja

Projekt można uruchomić w dwóch trybach:

#### Tryb Demo (losowe dane)
Domyślnie włączony - generuje losowe dane do testowania dashboardu:
```yaml
environment:
  - DEMO_MODE=true
```

W trybie demo eksporter generuje symulowane dane dla:
- **3 sieci:** Biuro Główne, Oddział Kraków, Oddział Warszawa
- **7 urządzeń:** MX100, MX68, MX84, MS250, MS225, MR52, MR33

**Generowane losowe wartości:**

| Metryka | Zakres |
|---------|--------|
| Liczba klientów w sieci | 10-100 |
| Liczba klientów na urządzeniu | 0-30 |
| Użycie CPU (urządzenia MX) | 20-80% |
| Status online | 90% szans |
| Latency uplink | 5-50 ms |
| Packet loss | 0-2% |

Dane są odświeżane co 60 sekund.

#### Tryb produkcyjny (prawdziwe API)
Wyłącz tryb demo i ustaw klucz API Meraki w pliku `docker-compose.yml`:
```yaml
environment:
  - MERAKI_API_KEY=twoj_klucz_api
  - DEMO_MODE=false
```

> **Uwaga:** Klucz API można wygenerować w panelu Meraki Dashboard pod adresem: Organization > Settings > Dashboard API access

### Krok 2: Uruchomienie kontenerów

```bash
docker-compose up -d
```

To polecenie uruchomi trzy kontenery:
- `meraki-exporter` - port 9100
- `prometheus` - port 9090
- `grafana` - port 3000

### Krok 3: Sprawdzenie statusu

```bash
docker-compose ps
```

### Krok 4: Zatrzymanie kontenerów

```bash
docker-compose down
```

## 📊 Konfiguracja Grafana

### Dostęp do Grafana

1. Otwórz przeglądarkę i przejdź do: **http://localhost:3000**

2. Zaloguj się przy użyciu domyślnych danych:
   - **Login:** `admin`
   - **Hasło:** `admin123`

### Otwieranie dashboardu Meraki

Dashboard jest automatycznie ładowany z provisioning. Aby go otworzyć:

1. Po zalogowaniu kliknij ikonę **☰ (menu)** w lewym górnym rogu
2. Wybierz **Dashboards**
3. Znajdź i kliknij **Cisco Meraki - Network Monitoring**

Alternatywnie możesz przejść bezpośrednio pod adres:
```
http://localhost:3000/d/meraki-monitoring
```

### Elementy dashboardu

Dashboard zawiera następujące panele:
- **Całkowita Liczba Klientów** - statystyka sumaryczna
- **Urządzenia Online** - liczba urządzeń online
- **Urządzenia Offline** - liczba urządzeń offline
- **Liczba Urządzeń** - łączna liczba urządzeń
- **Klienci w Sieci (Historia)** - wykres czasowy klientów per sieć
- **Klienci na Urządzenie (Historia)** - wykres czasowy klientów per urządzenie
- **Status Urządzeń - Tabela** - szczegółowa tabela statusów

## 🔗 Adresy usług

| Usługa | URL | Opis |
|--------|-----|------|
| Grafana | http://localhost:3000 | Dashboardy i wizualizacja |
| Prometheus | http://localhost:9090 | Baza metryk i queries |
| Meraki Exporter | http://localhost:9100/metrics | Surowe metryki Prometheus |

## 📁 Struktura projektu

```
meraki/
├── docker-compose.yml       # Konfiguracja Docker Compose
├── Dockerfile.exporter      # Dockerfile dla eksportera
├── meraki_exporter.py       # Główny skrypt eksportera
├── prometheus.yml           # Konfiguracja Prometheus
├── grafana/
│   ├── dashboards/
│   │   └── meraki-dashboard.json  # Definicja dashboardu
│   └── provisioning/
│       ├── dashboards/
│       │   └── dashboard.yaml     # Provisioning dashboardów
│       └── datasources/
│           └── datasources.yaml   # Konfiguracja źródeł danych
└── README.md
```

## ⚙️ Konfiguracja zaawansowana

### Zmiana interwału scrapowania

Edytuj plik `prometheus.yml`:
```yaml
scrape_interval: 60s  # Domyślnie 60 sekund
```

### Zmiana hasła Grafana

W pliku `docker-compose.yml`:
```yaml
environment:
  - GF_SECURITY_ADMIN_PASSWORD=twoje_nowe_haslo
```

## 🔧 Rozwiązywanie problemów

### Brak danych na dashboardzie

1. Sprawdź czy eksporter działa:
   ```bash
   curl http://localhost:9100/metrics
   ```

2. Sprawdź logi eksportera:
   ```bash
   docker-compose logs meraki-exporter
   ```

3. Upewnij się, że klucz API jest poprawny

### Prometheus nie scrapuje metryk

1. Sprawdź cele w Prometheus: http://localhost:9090/targets
2. Sprawdź logi:
   ```bash
   docker-compose logs prometheus
   ```

## 📝 Licencja

Projekt edukacyjny - WSEI Sem 3 DevNet

