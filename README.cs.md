# Assist Speaker ID Router

<p align="center">
  <img src="icon.png" alt="Assist Speaker ID Router" width="160">
</p>

**Směrování konverzace Home Assistant Assist a hlasového výstupu podle rozpoznaného mluvčího.**

Assist Speaker ID Router je doplňková vlastní integrace pro [Assist Speaker ID](https://github.com/witold-gren/home-assistant-assist-speaker-id). Využívá identitu mluvčího rozpoznanou integrací Assist Speaker ID a podle ní vybere odpovídajícího konverzačního asistenta Home Assistantu a případně také TTS engine a hlas.

Rozšiřuje původní integraci pro rozpoznávání mluvčího. **Nenahrazuje ji.**

[English](README.md) | [Česky](README.cs.md)

## Funkce

- Výběr konverzačního asistenta podle rozpoznaného mluvčího.
- Možnost nastavit pro každý profil mluvčího vlastní TTS engine a hlas.
- Použití výchozího profilu, pokud je mluvčí neznámý nebo pro něj není nalezen odpovídající profil.
- Podpora společného nastavení profilů pro všechny hlasové satelity nebo samostatného nastavení pro jednotlivé satelity.
- Automatické načtení registrovaných mluvčích pomocí služby `speaker_id.list_speakers`, pokud je dostupná.
- Ruční zadání Speaker ID, pokud automatické načítání mluvčích není dostupné.
- Možnost používat více konverzačních asistentů bez zásahu do jejich vlastní konfigurace.

Vybraný konverzační asistent si nadále spravuje vlastního poskytovatele AI, model, systémový prompt, nástroje a nastavení konverzace. Router pouze vybere nakonfigurovaného asistenta; jeho interní nastavení nenahrazuje.

## Jak integrace funguje

Jednotlivé integrace mají odlišné úlohy:

1. **Assist Speaker ID** rozpozná mluvčího a předá informaci o jeho identitě do aktuálního požadavku hlasového pipeline.
2. **Assist Speaker ID Router** podle této identity vybere nakonfigurovaného konverzačního asistenta a nastavení TTS.
3. **Vybraný konverzační asistent** zpracuje požadavek a vytvoří odpověď.
4. **TTS část Routeru** vybere pro odpověď nastavený hlasový engine a hlas.

## Správné nastavení hlasového pipeline v Home Assistantu

Pro směrování konverzace a hlasového výstupu podle mluvčího nastavte hlasový pipeline takto:

1. **Převod řeči na text (STT):** vyberte **Speech to text with speaker**, které poskytuje Assist Speaker ID.
2. **Konverzační asistent:** vyberte **Assist Speaker ID Router**.
3. **Převod textu na řeč (TTS):** pokud chcete, aby Router vybíral TTS engine a hlas podle profilu mluvčího, vyberte také **Assist Speaker ID Router**.

> **Důležité:** Pouhé nastavení Assist Speaker ID Router jako konverzačního asistenta nestačí pro směrování TTS podle mluvčího. Router musí být vybraný také jako TTS engine hlasového pipeline. Pokud zde vyberete přímo jinou TTS integraci, hlasový výstup zpracuje tato integrace místo Routeru.

## Konfigurace

Po instalaci integrace:

1. Otevřete **Nastavení → Zařízení a služby**.
2. Vyberte **Přidat integraci**.
3. Vyhledejte **Assist Speaker ID Router**.
4. V konfiguračním průvodci nastavte povinného výchozího agenta a TTS engine.
5. Vyberte, zda mají být profily společné pro všechny satelity, nebo nastavené samostatně pro jednotlivé satelity.
6. Otevřete **Konfigurovat → Shared voice profiles** pro správu profilů.
7. Aktivujte a nastavte potřebné profily mluvčích.
8. U každého aktivního profilu vyberte identitu mluvčího, konverzačního asistenta, TTS engine a TTS hlas.
9. Uložte konfiguraci.
10. Nastavte Assist Speaker ID Router v hlasovém pipeline podle předchozí kapitoly.

### Doporučené nastavení výchozího profilu

Výchozí profil se použije v případě, že je mluvčí neznámý nebo pro rozpoznanou identitu neexistuje odpovídající nakonfigurovaný profil.

Všechny tři položky nastavte záměrně:

- **Konverzační asistent:** asistent, který má odpovídat při nerozpoznaném mluvčím nebo osobě bez vlastního profilu.
- **TTS engine:** hlasová služba, která se má použít pro výchozí profil.
- **TTS hlas:** hlas, který se má s vybraným enginem používat.

Výchozí profil nelze deaktivovat a musí odkazovat na platného konverzačního asistenta a funkční TTS konfiguraci. Zajistí tak předvídatelné chování i v případě, kdy se nepodaří mluvčího rozpoznat.

### Ukázka nastavení výchozího asistenta

Následující obrázky ukazují konfiguraci výchozího profilu asistenta:

<p align="center">
  <img src="docs/images/default_assist.png"
       alt="Nastavení výchozího profilu asistenta"
       width="800">
</p>

<p align="center">
  <img src="docs/images/default_assist1.png"
       alt="Nastavení výchozího profilu asistenta – další nastavení"
       width="800">
</p>

> **Poznámka ke konfiguraci:** Všechna pole jednoho profilu lze upravit a uložit současně. Obrázky výše zachycují starší editor. Vyberte hlas označený příslušným enginem nebo zadejte přesné ID ručně. Deaktivované profily lze znovu aktivovat; u satelitu lze obnovit sdílený profil.

### Profily mluvčích

Každý aktivní profil propojuje identitu mluvčího s těmito položkami:

- konverzační asistent;
- TTS engine;
- TTS hlas.

Nastavené Speaker ID musí odpovídat identitě, kterou vrací Assist Speaker ID. Zobrazované jméno slouží pouze pro přehlednější orientaci.

### Společné nastavení a nastavení podle satelitů

Integrace podporuje dva režimy konfigurace:

- **Společné profily:** stejné přiřazení mluvčích, asistentů a TTS nastavení pro všechny hlasové satelity.
- **Profily podle satelitu:** každý satelit může mít vlastní přiřazení profilů.

Samostatné nastavení podle satelitů použijte v případě, kdy mají různé místnosti nebo zařízení používat odlišné asistenty, hlasy nebo mapování mluvčích.

## Doporučená doplňková integrace: HA MCP Assist

Assist Speaker ID Router spolupracuje s kompatibilními konverzačními asistenty Home Assistantu. **HA MCP Assist není podmínkou fungování Routeru**, ale je užitečným rozšířením pro pokročilejší AI hlasové asistenty.

[HA MCP Assist](https://github.com/Moballo-LLC/ha-mcp-assist) je samostatná konverzační integrace Home Assistantu, která zpřístupňuje možnosti Home Assistantu AI modelům prostřednictvím **Model Context Protocol (MCP)**.

Místo toho, aby se do každého promptu posílaly všechny zpřístupněné entity a jejich stavy, může MCP Assist podle potřeby dynamicky vyhledávat relevantní oblasti, zařízení a entity. Díky tomu jsou prompty menší a lépe se pracuje i s rozsáhlou instalací Home Assistantu.

Podle zapnutých nástrojů a konfigurace umí HA MCP Assist například:

- vyhledávat oblasti, zařízení a zpřístupněné entity;
- získávat aktuální stavy a podrobnosti entit;
- ovládat zpřístupněné entity Home Assistantu;
- spouštět skripty a automatizace;
- pracovat s historií Recorderu;
- získávat informace z kalendářů a předpovědi počasí;
- používat volitelné nástroje, například webové vyhledávání, čtení URL a převody jednotek;
- pracovat s Music Assistant;
- používat více konverzačních profilů s různým nastavením poskytovatele a modelu;
- využívat volitelné paměťové nástroje pro uživatelem schválené poznámky a informace.

Podporuje různé lokální i cloudové poskytovatele AI modelů. Konkrétní možnosti závisejí na zvoleném modelu a zapnutých MCP nástrojích. Doporučují se modely se spolehlivou podporou volání nástrojů a funkcí (tool/function calling).

### Proč používat obě integrace společně?

Vzájemně se doplňují:

- **Assist Speaker ID** odpovídá na otázku: *Kdo právě mluví?*
- **Assist Speaker ID Router** rozhoduje: *Který asistent a hlas má tomuto člověku odpovídat?*
- **HA MCP Assist** poskytuje AI konverzační profily a nástroje pro práci s Home Assistantem.

Jednotliví členové domácnosti tak mohou být směrováni do různých profilů HA MCP Assist. Každý profil může mít vlastní nastavení poskytovatele, modelu a systémového promptu.

HA MCP Assist není povinnou závislostí Assist Speaker ID Routeru. V profilech lze používat i jiné kompatibilní konverzační asistenty Home Assistantu.

## Testovaná konfigurace

Při testování projektu byla použita tato kombinace:

| Komponenta               | Testovaná verze |
| ------------------------ | --------------: |
| Home Assistant Core      |     `2026.12.0` |
| Assist Speaker ID        |         `0.4.0` |
| HA MCP Assist            |        `1.22.0` |
| Assist Speaker ID Router |        `0.2.10` |

Tabulka uvádí verze použité při testování. Neznamená to, že byly otestovány všechny kombinace starších nebo novějších verzí. Kompatibilita se může měnit s vývojem Home Assistantu a doplňkových integrací.

## Požadavky

- Home Assistant s podporou vlastních integrací a konfiguračních průvodců.
- [Assist Speaker ID](https://github.com/witold-gren/home-assistant-assist-speaker-id), nainstalovaný a nakonfigurovaný, pro rozpoznávání mluvčího.
- Alespoň jeden kompatibilní konverzační asistent Home Assistantu.
- Nakonfigurovaná TTS integrace, pokud chcete používat hlasový výstup podle mluvčího.

HA MCP Assist je volitelný.

## Instalace přes HACS

1. Otevřete HACS.
2. Otevřete nabídku HACS a vyberte **Custom repositories**.
3. Přidejte tento repozitář:

   `https://github.com/johnyrepp/assist-speaker-id-router`

4. Jako kategorii vyberte **Integration**.
5. Přidejte repozitář.
6. Vyhledejte **Assist Speaker ID Router** a nainstalujte jej.
7. Restartujte Home Assistant.
8. Otevřete **Nastavení → Zařízení a služby → Přidat integraci**.
9. Vyhledejte **Assist Speaker ID Router** a dokončete nastavení.

## Řešení problémů

### V seznamu profilů chybí mluvčí

- Ověřte, že je Assist Speaker ID nainstalovaný a funkční.
- Zkontrolujte dostupnost služby `speaker_id.list_speakers`.
- Pokud automatické načtení není dostupné, zadejte Speaker ID ručně.

### Konverzační asistent se přepne, ale hlas zůstává stejný

- Ověřte, že je Assist Speaker ID Router nastavený jako TTS engine hlasového pipeline i jako konverzační asistent.
- Zkontrolujte, zda má profil vybraný TTS engine a hlas.
- Ověřte, že je vybraná TTS integrace nainstalovaná a nakonfigurovaná.

### Nerozpoznaný mluvčí dostává nesprávného asistenta nebo hlas

- Zkontrolujte výchozí profil.
- Ověřte jeho konverzačního asistenta, TTS engine a hlas.
- Zkontrolujte, zda Speaker ID v jednotlivých profilech odpovídá identitě vracené Assist Speaker ID.

### Satelit používá neočekávaný profil

- Zkontrolujte, zda je zvolen společný režim, nebo režim samostatných profilů pro satelity.
- V režimu samostatných profilů zkontrolujte přiřazení pro satelit, který požadavek zpracovává.

### Profil stále používá výchozího asistenta

- Zkontrolujte skutečné Speaker ID, nikoli pouze zobrazovaný název profilu.
- V režimu satelitů ověřte, zda není místní profil deaktivovaný nebo nepřepisuje sdílený profil.
- Akce **Obnovit sdílený profil** odstraní pouze místní nastavení.
- Verze 0.2.11 zachovává směrování a formát dat z 0.2.10. Pokud ve stávající konfiguraci chybí výchozí agent nebo TTS engine, nejprve se otevře editor výchozího profilu. Regresní testy spustíte příkazem `python check_router_regression.py`.

## Soukromí a zabezpečení

Rozpoznávání mluvčího a zpracování AI mohou zahrnovat hlasová data, stavy entit Home Assistantu a externí poskytovatele AI.

Zpřístupněte pouze ty entity Home Assistantu, ke kterým má mít asistent přístup. Prostudujte si dokumentaci ochrany soukromí a zabezpečení integrací Assist Speaker ID, HA MCP Assist a používaného poskytovatele AI.

Do snímků obrazovky, logů ani hlášení problémů nikdy nevkládejte API klíče, přístupové tokeny ani jiné soukromé údaje.

## Související projekty

- [Assist Speaker ID](https://github.com/witold-gren/home-assistant-assist-speaker-id) — lokální rozpoznávání mluvčího pro Home Assistant Assist.
- [HA MCP Assist](https://github.com/Moballo-LLC/ha-mcp-assist) — volitelný konverzační asistent Home Assistantu využívající MCP.

Assist Speaker ID Router je samostatný doplňkový projekt. Není oficiální součástí žádného z uvedených projektů.

## Podpora

Chyby a návrhy na nové funkce hlaste prostřednictvím [GitHub Issues projektu Assist Speaker ID Router](https://github.com/johnyrepp/assist-speaker-id-router/issues).
