import ctypes
import locale
import sys

# Maps ISO 639-1 language prefixes to human-readable native names
SUPPORTED_LANGUAGES: dict[str, str] = {
    "en": "English",
    "cs": "Čeština",
    "fr": "Français",
    "de": "Deutsch",
    "it": "Italiano",
    "hu": "Magyar",
    "pl": "Polski",
    "es": "Español",
}

TRANSLATIONS: dict[str, dict[str, str]] = {
    "en": {
        "window_title": "Theocracy Save File Repair Tool",
        "language_label": "Language:",
        "select_folder_btn": "Select Save Folder...",
        "dialog_select_folder": "Select Theocracy Save Folder",
        "list_header": "Theocracy Save Files (.tsg) — select one to repair:",
        "repair_btn": "Repair Selected Save File",
        "refresh_btn": "Refresh List",
        "report_header": "Repair Report:",
        "unnamed_save": "<Unnamed Save>",
        "found_files": "Found {count} .tsg save file(s) in: {folder}",
        "dir_error_title": "Directory Error",
        "dir_error_msg": "Could not read folder:\n{err}",
        "no_selection_title": "No File Selected",
        "no_selection_msg": "Please select a save file from the list first.",
        "repair_failed_title": "Repair Failed",
        "repair_failed_msg": "Error repairing {filename}:\n{err}",
        "skipped_invalid": "Skipped '{filename}': not a valid Theocracy campaign save.",
        "already_clean": "'{filename}' is already clean (no bloated province patterns found).",
        "repaired_header": "Repaired '{filename}'!",
        "provinces_compacted": "  Provinces compacted : {fixed} / {total}",
        "size_reduced": "  Size reduced        : {old_size:,} -> {new_size:,} bytes (-{removed:,} bytes)",
        "backup_saved": "  Backup saved at     : {backup}",
        "overflow_detected": "\n  OVERFLOW DETECTED ({count} map(s) exceeded 0xFF):",
        "overflow_item": "    - {map_name}: {copies} saves x {pattern_len}B (true count {true_count} -> wrapped to 0x{stored:02X})",
        "no_overflow": "\n  No maps had overflowed 0xFF yet (compacted preventatively).",
    },
    "cs": {
        "window_title": "Nástroj pro opravu uložených her Theocracy",
        "language_label": "Jazyk:",
        "select_folder_btn": "Vybrat složku s uloženými hrami...",
        "dialog_select_folder": "Vyberte složku s uloženými hrami Theocracy",
        "list_header": "Uložené pozice Theocracy (.tsg) — vyberte jednu k opravě:",
        "repair_btn": "Opravit vybranou uloženou pozici",
        "refresh_btn": "Obnovit seznam",
        "report_header": "Zpráva o opravě:",
        "unnamed_save": "<Nepojmenovaná pozice>",
        "found_files": "Nalezeno {count} souborů .tsg ve složce: {folder}",
        "dir_error_title": "Chyba složky",
        "dir_error_msg": "Nepodařilo se načíst složku:\n{err}",
        "no_selection_title": "Není vybrán žádný soubor",
        "no_selection_msg": "Nejprve prosím vyberte uloženou pozici ze seznamu.",
        "repair_failed_title": "Oprava selhala",
        "repair_failed_msg": "Chyba při opravě souboru {filename}:\n{err}",
        "skipped_invalid": "Přeskočeno '{filename}': nejde o platnou uloženou kampaň hry Theocracy.",
        "already_clean": "Soubor '{filename}' je již v pořádku (nebyly nalezeny žádné poškozené bloky provincií).",
        "repaired_header": "Soubor '{filename}' byl úspěšně opraven!",
        "provinces_compacted": "  Opravené provincie  : {fixed} / {total}",
        "size_reduced": "  Zmenšení velikosti  : {old_size:,} -> {new_size:,} bajtů (-{removed:,} bajtů)",
        "backup_saved": "  Záloha uložena jako : {backup}",
        "overflow_detected": "\n  DETEKOVÁNO PŘETEČENÍ ({count} map překročilo hodnotu 0xFF):",
        "overflow_item": "    - {map_name}: {copies} uložení x {pattern_len} B (skutečný počet {true_count} -> přeteklo na 0x{stored:02X})",
        "no_overflow": "\n  Žádná mapa zatím nepřetekla přes 0xFF (provedena preventivní optimalizace).",
    },
    "fr": {
        "window_title": "Outil de réparation de sauvegardes Theocracy",
        "language_label": "Langue :",
        "select_folder_btn": "Choisir le dossier de sauvegardes...",
        "dialog_select_folder": "Sélectionner le dossier de sauvegardes Theocracy",
        "list_header": "Sauvegardes Theocracy (.tsg) — sélectionnez-en une à réparer :",
        "repair_btn": "Réparer la sauvegarde sélectionnée",
        "refresh_btn": "Actualiser la liste",
        "report_header": "Rapport de réparation :",
        "unnamed_save": "<Sauvegarde sans nom>",
        "found_files": "{count} fichier(s) .tsg trouvé(s) dans : {folder}",
        "dir_error_title": "Erreur de répertoire",
        "dir_error_msg": "Impossible de lire le dossier :\n{err}",
        "no_selection_title": "Aucun fichier sélectionné",
        "no_selection_msg": "Veuillez d'abord sélectionner une sauvegarde dans la liste.",
        "repair_failed_title": "Échec de la réparation",
        "repair_failed_msg": "Erreur lors de la réparation de {filename} :\n{err}",
        "skipped_invalid": "Ignoré '{filename}' : sauvegarde de campagne Theocracy non valide.",
        "already_clean": "'{filename}' est déjà sain (aucun motif répété de province détecté).",
        "repaired_header": "'{filename}' a été réparé !",
        "provinces_compacted": "  Provinces compactées : {fixed} / {total}",
        "size_reduced": "  Taille réduite       : {old_size:,} -> {new_size:,} octets (-{removed:,} octets)",
        "backup_saved": "  Sauvegarde créée     : {backup}",
        "overflow_detected": "\n  DÉPASSEMENT DÉTECTÉ ({count} carte(s) ont dépassé 0xFF) :",
        "overflow_item": "    - {map_name} : {copies} sauvegardes x {pattern_len} o (compte réel {true_count} -> bouclé à 0x{stored:02X})",
        "no_overflow": "\n  Aucune carte n'avait encore dépassé 0xFF (compactage préventif effectué).",
    },
    "de": {
        "window_title": "Theocracy Spielstand-Reparaturwerkzeug",
        "language_label": "Sprache:",
        "select_folder_btn": "Speicherordner wählen...",
        "dialog_select_folder": "Theocracy-Speicherordner auswählen",
        "list_header": "Theocracy-Spielstände (.tsg) — einen zur Reparatur auswählen:",
        "repair_btn": "Ausgewählten Spielstand reparieren",
        "refresh_btn": "Liste aktualisieren",
        "report_header": "Reparaturbericht:",
        "unnamed_save": "<Unbenannter Spielstand>",
        "found_files": "{count} .tsg-Spielstanddatei(en) gefunden in: {folder}",
        "dir_error_title": "Verzeichnisfehler",
        "dir_error_msg": "Ordner konnte nicht gelesen werden:\n{err}",
        "no_selection_title": "Keine Datei ausgewählt",
        "no_selection_msg": "Bitte wählen Sie zuerst einen Spielstand aus der Liste aus.",
        "repair_failed_title": "Reparatur fehlgeschlagen",
        "repair_failed_msg": "Fehler beim Reparieren von {filename}:\n{err}",
        "skipped_invalid": "Übersprungen '{filename}': kein gültiger Theocracy-Kampagnenspielstand.",
        "already_clean": "'{filename}' ist bereits sauber (keine aufgeblähten Provinz-Muster gefunden).",
        "repaired_header": "'{filename}' wurde repariert!",
        "provinces_compacted": "  Bereinigte Provinzen : {fixed} / {total}",
        "size_reduced": "  Dateigröße reduziert : {old_size:,} -> {new_size:,} Bytes (-{removed:,} Bytes)",
        "backup_saved": "  Sicherung gespeichert: {backup}",
        "overflow_detected": "\n  ÜBERLAUF ERKANNT ({count} Karte(n) haben 0xFF überschritten):",
        "overflow_item": "    - {map_name}: {copies} Speicherungen x {pattern_len} B (echter Zähler {true_count} -> Überlauf auf 0x{stored:02X})",
        "no_overflow": "\n  Keine Karte hat 0xFF bisher überschritten (präventiv bereinigt).",
    },
    "it": {
        "window_title": "Strumento di riparazione salvataggi Theocracy",
        "language_label": "Lingua:",
        "select_folder_btn": "Seleziona cartella salvataggi...",
        "dialog_select_folder": "Seleziona la cartella dei salvataggi di Theocracy",
        "list_header": "Salvataggi di Theocracy (.tsg) — selezionane uno da riparare:",
        "repair_btn": "Ripara il salvataggio selezionato",
        "refresh_btn": "Aggiorna elenco",
        "report_header": "Rapporto di riparazione:",
        "unnamed_save": "<Salvataggio senza nome>",
        "found_files": "Trovati {count} file di salvataggio .tsg in: {folder}",
        "dir_error_title": "Errore cartella",
        "dir_error_msg": "Impossibile leggere la cartella:\n{err}",
        "no_selection_title": "Nessun file selezionato",
        "no_selection_msg": "Seleziona prima un file di salvataggio dall'elenco.",
        "repair_failed_title": "Riparazione non riuscita",
        "repair_failed_msg": "Errore durante la riparazione di {filename}:\n{err}",
        "skipped_invalid": "Ignorato '{filename}': non è un salvataggio valido della campagna di Theocracy.",
        "already_clean": "'{filename}' è già integro (nessun blocco ripetuto trovato).",
        "repaired_header": "'{filename}' riparato con successo!",
        "provinces_compacted": "  Province compattate : {fixed} / {total}",
        "size_reduced": "  Dimensione ridotta  : {old_size:,} -> {new_size:,} byte (-{removed:,} byte)",
        "backup_saved": "  Backup salvato in   : {backup}",
        "overflow_detected": "\n  OVERFLOW RILEVATO ({count} mappa/e hanno superato 0xFF):",
        "overflow_item": "    - {map_name}: {copies} salvataggi x {pattern_len} B (conteggio reale {true_count} -> riavvolto a 0x{stored:02X})",
        "no_overflow": "\n  Nessuna mappa aveva ancora superato 0xFF (compattazione preventiva eseguita).",
    },
    "hu": {
        "window_title": "Theocracy mentésjavító eszköz",
        "language_label": "Nyelv:",
        "select_folder_btn": "Mentési mappa kiválasztása...",
        "dialog_select_folder": "Válassza ki a Theocracy mentési mappáját",
        "list_header": "Theocracy mentések (.tsg) — válasszon ki egyet a javításhoz:",
        "repair_btn": "Kiválasztott mentés javítása",
        "refresh_btn": "Lista frissítése",
        "report_header": "Javítási jelentés:",
        "unnamed_save": "<Névtelen mentés>",
        "found_files": "{count} db .tsg mentésfájl található itt: {folder}",
        "dir_error_title": "Mappahiba",
        "dir_error_msg": "A mappa nem olvasható:\n{err}",
        "no_selection_title": "Nincs kiválasztott fájl",
        "no_selection_msg": "Kérjük, először válasszon ki egy mentést a listából.",
        "repair_failed_title": "A javítás sikertelen",
        "repair_failed_msg": "Hiba történt a(z) {filename} javítása közben:\n{err}",
        "skipped_invalid": "Kihagyva: '{filename}' — nem érvényes Theocracy hadjáratmentés.",
        "already_clean": "A(z) '{filename}' fájl már tiszta (nem található ismétlődő tartományblokk).",
        "repaired_header": "A(z) '{filename}' javítása sikeres!",
        "provinces_compacted": "  Tömörített tartományok : {fixed} / {total}",
        "size_reduced": "  Méretcsökkenés         : {old_size:,} -> {new_size:,} bájt (-{removed:,} bájt)",
        "backup_saved": "  Biztonsági mentés      : {backup}",
        "overflow_detected": "\n  TÚLCSORDULÁS ÉSZLELVE ({count} térkép lépte túl a 0xFF értéket):",
        "overflow_item": "    - {map_name}: {copies} mentés x {pattern_len} B (valós érték: {true_count} -> átfordult erre: 0x{stored:02X})",
        "no_overflow": "\n  Egyetlen térkép sem lépte még túl a 0xFF értéket (megelőző tömörítés elvégezve).",
    },
    "pl": {
        "window_title": "Narzędzie naprawy zapisów gry Theocracy",
        "language_label": "Język:",
        "select_folder_btn": "Wybierz folder z zapisami...",
        "dialog_select_folder": "Wybierz folder z zapisami gry Theocracy",
        "list_header": "Pliki zapisu Theocracy (.tsg) — wybierz jeden do naprawy:",
        "repair_btn": "Napraw wybrany plik zapisu",
        "refresh_btn": "Odśwież listę",
        "report_header": "Raport naprawy:",
        "unnamed_save": "<Zapis bez nazwy>",
        "found_files": "Znaleziono {count} plików zapisu .tsg w: {folder}",
        "dir_error_title": "Błąd katalogu",
        "dir_error_msg": "Nie można odczytać folderu:\n{err}",
        "no_selection_title": "Nie wybrano pliku",
        "no_selection_msg": "Najpierw wybierz plik zapisu z listy.",
        "repair_failed_title": "Naprawa nie powiodła się",
        "repair_failed_msg": "Błąd podczas naprawiania pliku {filename}:\n{err}",
        "skipped_invalid": "Pominięto '{filename}': nieprawidłowy zapis kampanii Theocracy.",
        "already_clean": "Plik '{filename}' jest już czysty (nie znaleziono powielonych bloków prowincji).",
        "repaired_header": "Naprawiono plik '{filename}'!",
        "provinces_compacted": "  Naprawione prowincje : {fixed} / {total}",
        "size_reduced": "  Zmniejszono rozmiar  : {old_size:,} -> {new_size:,} bajtów (-{removed:,} bajtów)",
        "backup_saved": "  Kopia zapasowa       : {backup}",
        "overflow_detected": "\n  WYKRYTO PRZEPEŁNIENIE ({count} map przekroczyło wartość 0xFF):",
        "overflow_item": "    - {map_name}: {copies} zapisów x {pattern_len} B (rzeczywista liczba {true_count} -> zawinięto do 0x{stored:02X})",
        "no_overflow": "\n  Żadna mapa nie przekroczyła jeszcze 0xFF (wykonano kompaktowanie zapobiegawcze).",
    },
    "es": {
        "window_title": "Herramienta de reparación de partidas de Theocracy",
        "language_label": "Idioma:",
        "select_folder_btn": "Seleccionar carpeta de partidas...",
        "dialog_select_folder": "Seleccionar carpeta de partidas guardadas de Theocracy",
        "list_header": "Partidas guardadas de Theocracy (.tsg) — selecciona una para reparar:",
        "repair_btn": "Reparar partida seleccionada",
        "refresh_btn": "Actualizar lista",
        "report_header": "Informe de reparación:",
        "unnamed_save": "<Partida sin nombre>",
        "found_files": "Se encontraron {count} archivo(s) .tsg en: {folder}",
        "dir_error_title": "Error de directorio",
        "dir_error_msg": "No se pudo leer la carpeta:\n{err}",
        "no_selection_title": "Ningún archivo seleccionado",
        "no_selection_msg": "Por favor, selecciona primero una partida de la lista.",
        "repair_failed_title": "Error al reparar",
        "repair_failed_msg": "Error al reparar {filename}:\n{err}",
        "skipped_invalid": "Omitido '{filename}': no es una partida de campaña válida de Theocracy.",
        "already_clean": "'{filename}' ya está limpio (no se encontraron patrones repetidos).",
        "repaired_header": "¡'{filename}' reparado con éxito!",
        "provinces_compacted": "  Provincias compactadas : {fixed} / {total}",
        "size_reduced": "  Tamaño reducido        : {old_size:,} -> {new_size:,} bytes (-{removed:,} bytes)",
        "backup_saved": "  Copia de seguridad     : {backup}",
        "overflow_detected": "\n  DESBORDAMIENTO DETECTADO ({count} mapa(s) superaron 0xFF):",
        "overflow_item": "    - {map_name}: {copies} guardados x {pattern_len} B (conteo real {true_count} -> desbordado a 0x{stored:02X})",
        "no_overflow": "\n  Ningún mapa había superado 0xFF todavía (compactado de forma preventiva).",
    },
}

# Windows primary language IDs (low 10 bits of LANGID) -> ISO 639-1 codes
WINDOWS_PRIMARY_LANG_MAP: dict[int, str] = {
    0x09: "en",  # English
    0x05: "cs",  # Czech
    0x0C: "fr",  # French
    0x07: "de",  # German
    0x10: "it",  # Italian
    0x0E: "hu",  # Hungarian (Magyar)
    0x15: "pl",  # Polish
    0x0A: "es",  # Spanish
}

def detect_system_language() -> str:
    """Detects the OS UI language on Windows (via Win32 API) and Linux/macOS (via locale)."""
    # 1. Windows: query the active Windows Display Language directly
    if sys.platform == "win32":
        try:
            lang_id = ctypes.windll.kernel32.GetUserDefaultUILanguage()
            primary_lang = lang_id & 0x3FF  # Mask lower 10 bits for primary language ID
            if primary_lang in WINDOWS_PRIMARY_LANG_MAP:
                return WINDOWS_PRIMARY_LANG_MAP[primary_lang]
        except Exception:
            pass

    # 2. Linux / macOS (and fallback): initialize user locale and check code/name
    try:
        locale.setlocale(locale.LC_ALL, "")
        sys_locale, _ = locale.getlocale()
        if sys_locale:
            normalized = sys_locale.lower()
            code = normalized.split("_")[0].split("-")[0]
            if code in TRANSLATIONS:
                return code
            # Handle full Windows locale names like "Czech_Czechia" or "German_Germany"
            name_map = {
                "czech": "cs",
                "french": "fr",
                "german": "de",
                "italian": "it",
                "hungarian": "hu",
                "polish": "pl",
                "spanish": "es",
            }
            for prefix, iso in name_map.items():
                if normalized.startswith(prefix):
                    return iso
    except Exception:
        pass

    return "en"
    
class Translator:
    def __init__(self, lang: str | None = None) -> None:
        self.lang = lang if lang in TRANSLATIONS else detect_system_language()

    def set_language(self, lang: str) -> None:
        if lang in TRANSLATIONS:
            self.lang = lang

    def t(self, key: str, **kwargs: object) -> str:
        """Looks up a translated string and formats placeholders (falls back to English)."""
        table = TRANSLATIONS.get(self.lang, TRANSLATIONS["en"])
        template = table.get(key, TRANSLATIONS["en"].get(key, key))
        return template.format(**kwargs) if kwargs else template
