# Assist Speaker ID Router

<p align="center">
  <img src="icon.png" alt="Assist Speaker ID Router" width="160">
</p>

[English](README.md) | [Česky](README.cs.md)

<!-- ha-marketplace:exclude-start -->

**Rychlá instalace a nastavení:**

[![Otevřít repozitář v Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=johnyrepp&repository=assist-speaker-id-router&category=integration)

[![Přidat integraci do Home Assistantu](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=speaker_id_router)

První tlačítko otevře repozitář v Marketplace. Druhé použijte až po instalaci integrace a restartu Home Assistantu, pokud je vyžadován.

<!-- ha-marketplace:exclude-end -->

**Automatický výběr konverzačního asistenta Home Assistant Assist, TTS enginu a hlasu podle rozpoznaného mluvčího.**

Assist Speaker ID Router je vlastní integrace pro Home Assistant, která doplňuje [Assist Speaker ID](https://github.com/witold-gren/home-assistant-assist-speaker-id). Využívá identitu mluvčího z aktuálního hlasového požadavku a podle ní předá konverzaci nastavenému asistentovi a odpověď příslušné službě syntézy řeči. Nenahrazuje rozpoznávání mluvčího ani samotného konverzačního asistenta.

## Funkce

- Vlastní konverzační asistent, TTS engine a hlas pro různé mluvčí.
- Povinný výchozí profil pro neznámé mluvčí a osoby bez vlastního profilu.
- Až pět profilů mluvčích vedle výchozího profilu, společných pro všechny satelity nebo upravených pro jednotlivé satelity.
- Automatické načtení registrovaných mluvčích pomocí služby `speaker_id.list_speakers` s možností ručního zadání ID.
- Výběr hlasů z dostupných TTS enginů s kontrolou příslušnosti hlasu k vybranému enginu.
- Vytvoření, úprava a aktivace profilu v jednom formuláři; deaktivace profilů nebo obnova sdíleného nastavení satelitu bez odstranění integrace.

## Požadavky

- Home Assistant s podporou vlastních integrací.
- Nainstalovaný a funkční [Assist Speaker ID](https://github.com/witold-gren/home-assistant-assist-speaker-id) s registrovanými mluvčími.
- Alespoň jeden nakonfigurovaný konverzační asistent a jeden TTS engine odlišný od Speaker ID Routeru.
- Doporučený způsob instalace je integrovaný [Home Assistant Marketplace](https://www.home-assistant.io/integrations/marketplace/) (Home Assistant 2026.11 nebo novější). Podporována je i ruční instalace.

[HA MCP Assist](https://github.com/Moballo-LLC/ha-mcp-assist) je volitelný. Jeho konverzační profily lze využívat jako cíle směrování stejně jako jiné kompatibilní konverzační asistenty Home Assistantu.

## Instalace

### Varianta A — Marketplace (doporučeno)

1. V Home Assistantu otevřete **Nastavení → Marketplace**.
2. Vyberte **Add from link (Přidat z odkazu)** a zadejte `https://github.com/johnyrepp/assist-speaker-id-router`.
3. Pokud se zobrazí výzva, připojte účet GitHub. Zvolte **Add (Přidat)**; pokud je nutné vybrat typ obsahu, zvolte **Integration (Integrace)**.
4. V Marketplace otevřete **Assist Speaker ID Router**, zvolte **Install (Instalovat)** a potvrďte vybranou verzi.
5. Pokud vás k tomu Home Assistant vyzve, restartujte jej. Pokud se nastavení neotevře automaticky, pokračujte podle kapitoly [Prvotní nastavení](#prvotní-nastavení).

Od verze Home Assistant 2026.11 je Marketplace součástí systému a HACS se samostatně neinstaluje. Ve starších verzích lze repozitář přidat v HACS přes **Custom repositories → Integration**. Kompatibilita se staršími verzemi Home Assistantu není garantována.

### Varianta B — Ruční instalace

1. Stáhněte ZIP zdrojových souborů požadované verze ze sekce [Releases](https://github.com/johnyrepp/assist-speaker-id-router/releases). Chcete-li testovat vývojovou verzi, použijte v repozitáři **Code → Download ZIP**.
2. Rozbalte archiv a zkopírujte jeho složku `custom_components/speaker_id_router` do složky `custom_components` v konfiguračním adresáři Home Assistantu.
3. Ověřte, že manifest je přímo v cestě `/config/custom_components/speaker_id_router/manifest.json`, bez další vnořené složky repozitáře.
4. Restartujte Home Assistant.
5. Pokračujte podle kapitoly [Prvotní nastavení](#prvotní-nastavení).

Používejte buď Marketplace (HACS ve starších verzích), nebo ruční instalaci, aby nedocházelo k přepisování stejných souborů.

## Prvotní nastavení

1. Otevřete **Nastavení → Zařízení a služby → Přidat integraci**.
2. Vyhledejte **Assist Speaker ID Router**.
3. Nastavte povinný výchozí profil **Default**:
   - **Název profilu:** vlastní popisný název (volitelný).
   - **Konverzační agent:** skutečný asistent, který bude odpovídat jako výchozí.
   - **TTS engine:** skutečná služba syntézy řeči.
   - **TTS hlas:** hlas patřící ke zvolenému enginu, případně jeho výchozí hlas.
4. Uložením formuláře vytvořte integraci.

> **Důležité:** Výchozí profil musí obsahovat konverzačního agenta a TTS engine. Jako cíl uvnitř profilu nikdy nevybírejte samotný Speaker ID Router. Výchozí profil nelze deaktivovat.

Integrace se vytvoří v režimu sdílených profilů. Pokud ve stávající instalaci chybí výchozí agent nebo TTS engine, po otevření nabídky **Konfigurovat** se zobrazí přímo editor výchozího profilu.

## Správa profilů

Otevřete **Nastavení → Zařízení a služby → Assist Speaker ID Router → Konfigurovat**.

### Přidání profilu mluvčího

1. Zvolte **Shared voice profiles (Sdílené hlasové profily) → Add profile (Přidat profil)**.
2. Vyberte registrovaného mluvčího nebo zadejte jeho přesné Speaker ID ručně.
3. Zadejte název profilu, vyberte konverzačního agenta, TTS engine a odpovídající hlas.
4. Profil uložte. Všechna pole se nastavují společně.

Zobrazovaný název je pouze popisek; přiřazení probíhá podle skutečného Speaker ID. Stejné Speaker ID nelze přiřadit více aktivním profilům v jedné sadě profilů. Pokud u profilu mluvčího není určen agent nebo TTS engine, router může použít příslušnou hodnotu z výchozího profilu.

| Položka | Význam |
| --- | --- |
| Speaker ID | Identita vracená integrací Assist Speaker ID. |
| Název profilu | Popisek pro snadnou orientaci. |
| Konverzační agent | Asistent, který zpracuje požadavek. |
| TTS engine | Poskytovatel syntézy řeči. |
| TTS hlas | Hlas vybraného poskytovatele. |
| Ruční Speaker ID (volitelné) | Přesné ID mluvčího; vyplněná hodnota má přednost před výběrem v nabídce. |
| Ruční ID hlasu (volitelné) | Přesný identifikátor hlasu daného poskytovatele; vyplněná hodnota má přednost před výběrem v nabídce. |

Ruční pole nechte prázdná, pokud požadované hodnoty najdete v nabídkách. U hlasů je uveden příslušný TTS engine. Dostupnost hlasů závisí na poskytovateli a podporovaných jazycích; poskytovatel bez možnosti výběru vlastního hlasu může nastavený hlas ignorovat.

### Úprava a deaktivace profilu

Zvolte **Shared voice profiles → Edit or disable a profile (Upravit nebo deaktivovat profil)**, vyberte profil a poté **Edit / enable profile (Upravit / aktivovat profil)** nebo **Disable profile (Deaktivovat profil)**. Deaktivace zachová uložené nastavení a vyžaduje potvrzení. Profil lze úpravou znovu aktivovat; pokud jsou všechny pozice obsazené, nový profil může využít pozici deaktivovaného profilu.

### Sdílené profily a profily jednotlivých satelitů

V nabídce **Konfigurovat → Satellite mode (Režim satelitů)** zvolte:

- **Shared profiles for all satellites:** všechny hlasové satelity používají sdílené profily.
- **Separate profiles for each satellite:** sdílené profily tvoří základ a jednotlivé satelity mohou mít vlastní nastavení.

V režimu samostatných profilů otevřete **Per-satellite voice profiles (Profily jednotlivých satelitů)**, vyberte satelit a nastavte jeho profily. Akce **Restore shared profile (Obnovit sdílený profil)** odstraní pouze místní nastavení daného profilu, aniž by změnila sdílené nastavení. Satelity bez vlastních úprav nadále používají sdílené profily.

## Nastavení Home Assistant Assist

Otevřete **Nastavení → Hlasoví asistenti**, upravte asistenta používaného hlasovým satelitem a nastavte:

| Součást hlasového pipeline | Vybraná hodnota |
| --- | --- |
| Převod řeči na text (STT) | **Speech to text with speaker** (poskytuje Assist Speaker ID) |
| Konverzační agent | **Speaker ID Router** |
| Převod textu na řeč (TTS) | **Speaker ID Router** |

Integrace se zobrazuje jako **Assist Speaker ID Router**, zatímco její konverzační a TTS entity mají název **Speaker ID Router**.

> Pro směrování konverzace i hlasového výstupu musí být router vybraný jako konverzační agent i TTS engine. Pokud je přímo v pipeline vybrán jiný TTS engine, směrování hlasu podle mluvčího se nepoužije.

Ověřte, že je takto nakonfigurovaný hlasový asistent přiřazen k testovanému satelitu.

### Příklad

| Rozpoznaný mluvčí | Konverzační agent | TTS hlas |
| --- | --- | --- |
| Mluvčí A | Asistent A | Hlas A |
| Mluvčí B | Asistent B | Hlas B |
| Neznámý mluvčí | Výchozí asistent | Výchozí hlas |

Assist Speaker ID rozpozná mluvčího, router vybere profil a předá požadavek příslušnému konverzačnímu asistentovi. TTS část routeru následně použije odpovídající engine a hlas. Vybraný asistent si zachovává vlastní model, poskytovatele, prompty a nástroje.

## Aktualizace

- **Marketplace:** otevřete **Nastavení → Aktualizace**, nainstalujte dostupnou aktualizaci integrace a restartujte Home Assistant.
- Pro příjem testovacích vydání povolte entitu **Pre-release** na stránce zařízení daného repozitáře v **Nastavení → Zařízení a služby → Marketplace** a zapněte její přepínač. Na stránce repozitáře lze také zvolit **Install another version (Instalovat jinou verzi)**. Pokud se potřebujete vrátit po aktualizaci ke starší verzi, obnovte zálohu.
- **Starší Home Assistant s HACS:** použijte aktualizace v HACS a následně restartujte systém.
- **Ručně:** zazálohujte instalaci, nahraďte složku integrace novou verzí a restartujte Home Assistant.

Běžná aktualizace nevyžaduje odstranění integrace ani opětovné vytvoření profilů. Verze 0.2.11 zachovává formát ukládání profilů z 0.2.10. Po aktualizaci ověřte výchozí profil, režim satelitů a směrování skutečným hlasovým příkazem.

## Řešení problémů

| Projev | Co zkontrolovat |
| --- | --- |
| Mluvčí chybí v nabídce | Ověřte registraci mluvčího a dostupnost služby `speaker_id.list_speakers`; případně zadejte přesné Speaker ID ručně. |
| Vždy odpovídá výchozí asistent | Ověřte STT a konverzačního agenta v pipeline, přesné Speaker ID, aktivní profil a případné místní nastavení satelitu. |
| Agent nebo TTS engine není nastaven | Otevřete Konfigurovat, doplňte výchozí profil a ověřte dostupnost cílových integrací. |
| Agent se přepíná, ale hlas nikoli | Vyberte Speaker ID Router jako TTS v pipeline, ověřte engine a odpovídající hlas profilu a podporu výběru hlasu u poskytovatele. |
| Satelit používá neočekávaný profil | Ověřte přiřazeného hlasového asistenta, režim satelitů a místní nastavení. Případně obnovte sdílený profil. |

Pro podrobnější diagnostiku zapněte ladicí protokolování integrace Assist Speaker ID Router, zopakujte problém a vyhledejte v protokolu Home Assistant Core záznamy `SID-DIAG` nebo `speaker_id_router`. Poté ladicí protokolování vypněte.

## Kompatibilita a zabezpečení

Projekt byl testován s Home Assistant Core 2026.12.0, Assist Speaker ID 0.4.0 a volitelným HA MCP Assist 1.22.0. V reálném Home Assistantu byly testovány verze routeru 0.2.10 a beta verze 0.2.11; finální změny 0.2.11 zahrnují také offline regresní kontroly. Jde o testovanou kombinaci, nikoli garantované minimální verze.

Rozpoznávání mluvčího není bezpečnostní ani autentizační mechanismus. Nastavte odpovídající omezení přístupu cílových asistentů a zpřístupněte pouze potřebné entity. Zpracování hlasových dat a AI požadavků závisí na Assist Speaker ID a vybraných poskytovatelích.

## Související projekty a podpora

- [Assist Speaker ID](https://github.com/witold-gren/home-assistant-assist-speaker-id) — rozpoznávání mluvčích.
- [HA MCP Assist](https://github.com/Moballo-LLC/ha-mcp-assist) — volitelný konverzační asistent využívající MCP s nastavitelnými AI profily a nástroji.

Jde o nezávislý doplňkový projekt, nikoli oficiální součást Home Assistantu ani uvedených projektů.

Chyby a návrhy na nové funkce hlaste prostřednictvím [GitHub Issues](https://github.com/johnyrepp/assist-speaker-id-router/issues). Uveďte použité verze, očekávané a skutečné chování a případně anonymizovaný protokol. Nikdy nezveřejňujte přístupové tokeny, API klíče ani jiné přihlašovací údaje.
