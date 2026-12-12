# Sidereal

Projekt Python do obliczania pozycji planet dla dokładnej daty, godziny i
miejsca urodzenia. Domyślnie używa zodiaku siderealnego Lahiri, ale dostępny
jest też zodiak tropikalny.

## Funkcje

- geokodowanie miejscowości oraz wyznaczanie strefy czasowej,
- konwersja lokalnej godziny urodzenia na UTC z uwzględnieniem DST,
- klasyczne pozycje Słońca, Księżyca, planet, North Node i South Node,
- dokładny Ascendent w interfejsie i w CSV,
- wyłącznie zodiak siderealny Lahiri,
- wykres diamentowy w stylu Jyotish z planetami rozmieszczonymi w domach,
- pełny zestaw wykresów D1–D60 w jednym widoku,
- CSV zawiera każdy dom każdego wykresu oraz planety znajdujące się w tym domu,
- domy Jyotish używają znaków całych, a numer znaku następuje kolejno od ascendentu,
- etykieta `H1 · Libra` oznacza dom 1 zajmowany przez znak Libra,
- bez Urana, Neptuna i Plutona, które nie są częścią klasycznej Jyotish,
- obliczanie domu (system Placidus),
- wykrywanie głównych aspektów,
- eksport CSV w formacie tabeli Vedic: metadata, obiekty, nakshatry, pady,
  domy i planety w każdym domu dla wszystkich wykresów D,
- brak kolumny retrogradacji w eksporcie,
- opis fazy Księżyca wraz z procentem oświetlenia w interfejsie i na końcu CSV,
- kąty w interfejsie są prezentowane w stopniach, minutach i sekundach,
- CSV zachowuje kąty jako liczby dziesiętne do analiz,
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
