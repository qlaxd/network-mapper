# Product Requirements Document: Automatikus Hálózati Felderítő és Topológia Vizualizáló

## 1. Bevezetés és Vízió

A projekt célja egy parancssori (CLI) alkalmazás létrehozása Python nyelven, amely automatizálja egy teljes intranetes hálózat felderítésének folyamatát. Az eszköz képes azonosítani az alhálózatokat, az azokon található aktív hosztokat, valamint az egyes hosztokon futó szolgáltatásokat és azok portjait. A felderítés eredményeit egy interaktív, könnyen áttekinthető Mermaid diagram formájában vizualizálja, amely egy Maltego-szerű topológiai térképet nyújt a hálózatról.

A vízió egy olyan eszköz, amely a hálózati adminisztrátorok és biztonsági szakemberek számára percek alatt képes átfogó képet adni egy komplex belső hálózat aktuális állapotáról, jelentősen csökkentve a manuális felderítésre és dokumentálásra fordított időt.

## 2. Projekt Scope (Hatókör)

### Ami a scope-ba tartozik (In-Scope):

-   **Parancssori Alkalmazás:** Egy Python-alapú CLI eszköz fejlesztése, amely argumentumok segítségével konfigurálható.
-   **Automatizált Felderítés:** Az `nmap` (a `python-nmap3` csomagon keresztül) használata a felderítési feladatok automatizálására.
-   **Alhálózat Felderítés:** A megadott kiindulási hálózati tartomány(ok) alapján további, kapcsolódó alhálózatok felderítése (pl. routereken keresztül).
-   **Hoszt Felderítés:** Azonosított alhálózatokon található élő hosztok felderítése (ping scan).
-   **Szolgáltatás Felderítés:** Az élő hosztokon nyitott portok, a futó szolgáltatások és azok verzióinak azonosítása.
-   **Adataggregáció:** A scannelés során gyűjtött adatok (alhálózatok, hosztok, portok, szolgáltatások) strukturált formában történő összegyűjtése.
-   **Mermaid Diagram Generálás:** A strukturált adatokból egy `.md` kiterjesztésű fájl generálása, amely egy Mermaid szintaxisú gráfot tartalmaz. A gráf vizuálisan ábrázolja a hálózati topológiát.

### Ami a scope-on kívül esik (Out-of-Scope):

-   **Grafikus Felhasználói Felület (GUI):** Az alkalmazás kizárólag parancssorból lesz használható.
-   **Aktív Támadás vagy Sérülékenység-vizsgálat:** Az eszköz célja a felderítés (reconnaissance), nem pedig a sérülékenységek kihasználása.
-   **Valós Idejű Monitorozás:** Az eszköz egy adott időpillanatban készít pillanatképet a hálózatról, nem figyeli azt folyamatosan.
-   **Adatbázis-integráció:** A felderítési eredmények nem kerülnek perzisztens adatbázisba mentésre; a kimenet a generált Mermaid diagram fájl.
-   **Autentikációt Igénylő Scannek:** Az eszköz nem fogja megkísérelni a bejelentkezést a hálózati eszközökre.

## 3. Funkcionalitás

### F1: Automatikus Indítás (Zero-Configuration)
Az alkalmazás "zero-configuration" működésre van tervezve. Nem igényel hálózati célpontok megadását, hanem induláskor automatikusan elkezdi a felderítést a hálózaton elfoglalt saját pozíciójából. Opcionális argumentumokkal a kimenet és a vizsgálat mélysége szabályozható.

-   `--output <fajlnev.md>`: A generált Mermaid diagram fájl neve (alapértelmezett: `network_topology.md`).
-   `--profile <fast|full>`: Opcionális scan-profil (gyors vagy teljes körű, alapértelmezett: `full`).

### F2: Hálózati Felderítési Folyamat (Automatikus)
1.  **Helyi Hálózat Azonosítása:** Indításkor az eszköz lekérdezi a saját hálózati interfészeinek adatait (IP-cím, alhálózati maszk, alapértelmezett átjáró). Ebből kiszámítja a saját alhálózatának címtartományát.
2.  **Helyi Hosztok Felderítése:** Az első lépésben azonosított saját alhálózaton egy `nmap -sn` (ping scan) fut le, hogy megtalálja a környezetében lévő összes élő hosztot.
3.  **További Alhálózatok Kutatása (Router Discovery):** Az eszköz az alapértelmezett átjárót és egy `traceroute` futtatásával (pl. egy külső cím felé) azonosítja a hálózaton lévő további routereket (hops). Csak a privát (intranetes) címtartományba eső routereket veszi figyelembe.
4.  **Rekurzív Alhálózat-felderítés:** Minden újonnan talált belső router IP-címe alapján az eszköz feltételez egy hozzá tartozó alhálózatot (pl. egy `10.20.0.1` router IP esetén megkísérli a `10.20.0.0/24` alhálózat felderítését). Ezt a listát rekurzívan bővíti, amíg az intranet összes elérhető szegletét fel nem térképezte.
5.  **Teljes Körű Hoszt- és Szolgáltatás-felderítés:** Miután az összes elérhető alhálózatot felderítette, az eszköz elindítja a teljes körű hoszt- és szolgáltatás-scannelést (`nmap -sV`) az összes talált alhálózaton és hoszton.

### F3: Adatfeldolgozás és Struktúra
A scannelésből származó nyers `nmap` kimenetet az alkalmazás egy belső, strukturált adatmodelle alakítja. Ez a modell tartalmazza a hálózat elemeit és azok kapcsolatait:
-   `Subnet` objektumok (pl. `192.168.1.0/24`)
-   `Host` objektumok (pl. `192.168.1.101`, MAC-címmel, OS-információval)
-   `Service` objektumok (pl. `port: 80`, `name: http`, `product: Apache httpd`, `version: 2.4.41`)

### F4: Mermaid Diagram Generálás
Az adatstruktúra alapján az alkalmazás egy szöveges fájlt generál, amely Mermaid `graph` szintaxist tartalmaz.
-   **Struktúra:** Az alhálózatok `subgraph`-ként jelennek meg.
-   **Elemek:** A hosztok és szolgáltatások különálló csomópontok (`node`) lesznek.
-   **Kapcsolatok:** Nyilak kötik össze az alhálózatokat a hosztokkal, és a hosztokat a rajtuk futó szolgáltatásokkal.
-   **VLAN Információ:** Az `nmap` L3/L4 szinten működik, így közvetlenül nem látja az L2 VLAN tageket. Azonban ha a különböző VLAN-ok külön IP alhálózatokhoz vannak rendelve, a diagram ezt a logikai szétválasztást **automatikusan reprezentálni fogja** az alhálózatok szerinti csoportosítással.

## 4. Működés és Felhasználói Folyamat (Workflow)

1.  **Telepítés:** A felhasználó telepíti a szükséges Python csomagokat (`pip install python-nmap3 netifaces`).
2.  **Futtatás:** A felhasználó a terminálból elindítja a scriptet argumentumok nélkül.
    ```bash
    python network_mapper.py
    ```
    Vagy egyedi kimeneti fájlnévvel:
    ```bash
    python network_mapper.py --output my_company_network.md
    ```
3.  **Folyamat Visszajelzés:** A program a konzolra kiírja az aktuális állapotot (pl. "Scanning subnet 192.168.1.0/24...", "Found 25 hosts...", "Scanning services on 192.168.1.101...").
4.  **Eredmény:** A futás végén létrejön a `network_topology.md` fájl.
5.  **Vizualizáció:** A felhasználó megnyitja a generált `.md` fájlt egy olyan Markdown-képes szerkesztőben vagy platformon, amely támogatja a Mermaid diagramok renderelését (pl. Visual Studio Code Mermaid Preview, GitLab, GitHub).

## 5. Elvárások és Kimenet

### Kimeneti Diagram (Példa Mermaid szintaxis)

```mermaid
graph TD
    subgraph "Intranet"
        subgraph "Subnet: 192.168.1.0/24"
            direction LR
            H1[Host: 192.168.1.1
(Gateway)]
            H2[Host: 192.168.1.50
(DC01)]
            H3[Host: 192.168.1.102
(WebServer)]
        end

        subgraph "Subnet: 10.10.0.0/24"
            direction LR
            H4[Host: 10.10.0.1
(Gateway)]
            H5[Host: 10.10.0.20
(Database)]
        end

        H1 --- H4

        subgraph "Services on 192.168.1.102"
            S1[Port: 80/tcp
Service: http
Product: Nginx]
            S2[Port: 443/tcp
Service: https
Product: Nginx]
            S3[Port: 22/tcp
Service: ssh
Product: OpenSSH]
        end

        H3 --- S1
        H3 --- S2
        H3 --- S3

        subgraph "Services on 10.10.0.20"
            S4[Port: 3306/tcp
Service: mysql
Product: MariaDB]
        end

        H5 --- S4
    end
```

### Technikai Elvárások
-   **Függőségek:** A projekt `python-nmap3` csomagra épül. Az `nmap` szoftvernek telepítve kell lennie a rendszert futtató gépen.
-   **Platformfüggetlenség:** A Python scriptnek működnie kell Linux, macOS és Windows (WSL) környezetben is.
-   **Hibakezelés:** Az alkalmazásnak kecsesen kell kezelnie a hibákat (pl. ha egy hoszt nem elérhető a service scan alatt, vagy ha `nmap` nincs telepítve).
-   **Teljesítmény:** A felhasználót tájékoztatni kell, hogy a teljes körű hálózati scannelés nagy hálózatok esetén időigényes lehet. A "fast" profil opciót biztosít a gyorsabb, de kevésbé részletes felderítéshez.
