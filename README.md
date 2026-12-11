# Sidereal

Projekt Python do obliczania pozycji planet dla dokładnej daty, godziny i
miejsca urodzenia. Domyślnie używa zodiaku siderealnego Lahiri, ale dostępny
jest też zodiak tropikalny.

## Funkcje

- geokodowanie miejscowości oraz wyznaczanie strefy czasowej,
- konwersja lokalnej godziny urodzenia na UTC z uwzględnieniem DST,
- pozycje Słońca, Księżyca, planet, North Node (Rahu) i South Node (Ketu),
- obliczanie domu (system Placidus),
- wykrywanie głównych aspektów,
- interaktywny wykres oraz jeden wspólny plik CSV z pozycjami i aspektami,
- opis fazy Księżyca wraz z procentem oświetlenia w interfejsie i na końcu CSV,
- nazwa pliku zawiera identyfikator ustawienia, np.
  `1990-01-01_1230_Warsaw.csv`.

## Uruchomienie

Wymagany jest Python 3.9 lub nowszy.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install ".[dev]"
streamlit run src/sidereal/app.py
```

Po uruchomieniu wpisz datę, godzinę i miejscowość, a następnie kliknij
„Oblicz”. Geokodowanie wymaga połączenia z internetem.

## CLI

```bash
sidereal --date 1990-01-01 --time 12:30 --place "Warszawa"
```

## Testy

```bash
pytest
```

## Uwagi

- Wyniki są obliczane przez Swiss Ephemeris, nie przez dane astrologiczne
  wpisane ręcznie.
- Dokładność miejsca zależy od geokodowania. W razie niejednoznacznej
  miejscowości dodaj kraj lub województwo.
