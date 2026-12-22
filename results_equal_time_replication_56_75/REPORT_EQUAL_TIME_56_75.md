# Porównanie VNS i Tabu Search — eksperyment equal-time

**Data raportu:** 2026-12-22
**Zbiór:** 600 grafów MAX-CUT, seedy 56–75
**Bootstrap:** 20 000 replik hierarchicznych

## Streszczenie

Porównano Variable Neighborhood Search (VNS) i Tabu Search przy jednakowych limitach czasu na 600 grafach MAX-CUT o 22 wierzchołkach. Wykorzystano wszystkie 30 grafów testowych dla każdego z 20 seedów, bez selekcji zależnej od różnicy początkowych partycji.

Wyniki wskazują na interakcję między algorytmem, pochodzeniem rozwiązania startowego, siłą perturbacji i budżetem czasu. Przy starcie z rozwiązania VNS Tabu uzyskał wyższą średnią we wszystkich 16 warunkach. Przy starcie z rozwiązania Tabu VNS uzyskał przewagę w części warunków z budżetem 5–10 ms. Nie ma podstaw do wskazania jednej metody jako uniwersalnie lepszej.

## 1. Konfiguracja eksperymentu

- Problem: MAX-CUT.
- 22 wierzchołki na graf.
- Generator: Erdős–Rényi, p=0,5.
- Wagi krawędzi: 1–10.
- Seedy: 56–75, łącznie 600 grafów.
- VNS: 25 iteracji.
- Tabu Search: 250 kroków, tenure=7.
- Źródła startu: rozwiązanie bazowe VNS lub Tabu.
- Perturbacje: 1, 2, 3 lub 5 flipów.
- 50 prób na graf, źródło i siłę perturbacji.
- Budżety: 1, 2, 5 i 10 ms.

## 2. Procedura

Dla każdego grafu wyznaczono rozwiązania bazowe obu metod. Następnie generowano zaburzone rozwiązania startowe i uruchamiano oba silniki na tej samej partycji początkowej oraz z jednakowym budżetem czasu. Kolejność uruchamiania była naprzemienna.

Zastosowano lokalne implementacje eksperymentalne z jawnym rozwiązaniem startowym i kontrolą limitu czasu. Nie były to bezpośrednie, niezmodyfikowane wywołania natywnych interfejsów algorytmów. Testy zgodności przeprowadzone na ograniczonych przypadkach nie dowodzą pełnej równoważności we wszystkich sytuacjach.

Limity czasu są miękkie: termin jest sprawdzany wewnątrz pętli, bez twardego przerwania procesu. Rzeczywisty czas może przekroczyć zadany budżet. Znacznik timed_out=1 jest zgodny z konstrukcją eksperymentu i nie oznacza sam w sobie błędu.

## 3. Metoda analizy

Dla każdego grafu i warunku obliczono średni wynik z 50 prób osobno dla obu algorytmów. Sparowana różnica:

**Δ = średni wynik VNS − średni wynik Tabu.**

Wartość dodatnia oznacza przewagę VNS, ujemna — Tabu. Wygrane, przegrane i remisy określono na podstawie średnich per graf.

Przedziały ufności 95% wyznaczono metodą hierarchicznego bootstrapu z 20 000 replik. W każdej replice losowano ze zwracaniem seedy, a następnie grafy wewnątrz wylosowanych seedów. Jednostką analizy jest graf, nie pojedyncze uruchomienie.

## 4. Wyniki

| Start | Flipy | Budżet ms | Śr. VNS | Śr. Tabu | Δ VNS−Tabu | CI 95% | Wygrane VNS / Tabu / remisy |
|---|---:|---:|---:|---:|---:|---:|---:|
| Tabu | 1 | 1 | 444.5275 | 444.9721 | -0.4446 | [-0.5171; -0.3805] | 28 / 491 / 81 |
| Tabu | 1 | 2 | 444.8771 | 444.9861 | -0.1090 | [-0.1689; -0.0553] | 51 / 369 / 180 |
| Tabu | 1 | 5 | 445.0943 | 444.9901 | 0.1042 | [0.0529; 0.1570] | 52 / 199 / 349 |
| Tabu | 1 | 10 | 445.1539 | 444.9917 | 0.1622 | [0.1093; 0.2193] | 52 / 108 / 440 |
| Tabu | 2 | 1 | 444.1137 | 444.9888 | -0.8752 | [-0.9812; -0.7826] | 14 / 548 / 38 |
| Tabu | 2 | 2 | 444.6683 | 445.0057 | -0.3373 | [-0.4135; -0.2713] | 42 / 450 / 108 |
| Tabu | 2 | 5 | 445.0348 | 445.0125 | 0.0223 | [-0.0265; 0.0711] | 63 / 261 / 276 |
| Tabu | 2 | 10 | 445.1220 | 445.0140 | 0.1080 | [0.0588; 0.1597] | 65 / 173 / 362 |
| Tabu | 3 | 1 | 443.5661 | 444.9700 | -1.4039 | [-1.5551; -1.2638] | 4 / 588 / 8 |
| Tabu | 3 | 2 | 444.4347 | 445.0193 | -0.5846 | [-0.6963; -0.4940] | 32 / 509 / 59 |
| Tabu | 3 | 5 | 444.9599 | 445.0290 | -0.0691 | [-0.1195; -0.0222] | 71 / 307 / 222 |
| Tabu | 3 | 10 | 445.0892 | 445.0294 | 0.0598 | [0.0170; 0.1047] | 83 / 195 / 322 |
| Tabu | 5 | 1 | 442.2471 | 444.9555 | -2.7084 | [-2.9731; -2.4699] | 0 / 600 / 0 |
| Tabu | 5 | 2 | 443.8101 | 445.0129 | -1.2029 | [-1.3732; -1.0554] | 3 / 579 / 18 |
| Tabu | 5 | 5 | 444.7531 | 445.0327 | -0.2796 | [-0.3548; -0.2121] | 73 / 384 / 143 |
| Tabu | 5 | 10 | 445.0095 | 445.0324 | -0.0229 | [-0.0702; 0.0213] | 98 / 225 / 277 |
| VNS | 1 | 1 | 444.6211 | 445.1669 | -0.5458 | [-0.6270; -0.4750] | 2 / 524 / 74 |
| VNS | 1 | 2 | 444.9013 | 445.1802 | -0.2789 | [-0.3345; -0.2306] | 0 / 427 / 173 |
| VNS | 1 | 5 | 445.0723 | 445.1847 | -0.1124 | [-0.1486; -0.0824] | 0 / 234 / 366 |
| VNS | 1 | 10 | 445.1186 | 445.1850 | -0.0664 | [-0.0938; -0.0433] | 0 / 125 / 475 |
| VNS | 2 | 1 | 444.1831 | 445.1427 | -0.9596 | [-1.0630; -0.8649] | 0 / 572 / 28 |
| VNS | 2 | 2 | 444.7048 | 445.1709 | -0.4661 | [-0.5493; -0.3926] | 1 / 494 / 105 |
| VNS | 2 | 5 | 445.0143 | 445.1807 | -0.1664 | [-0.2022; -0.1342] | 14 / 310 / 276 |
| VNS | 2 | 10 | 445.0977 | 445.1807 | -0.0830 | [-0.1080; -0.0617] | 26 / 186 / 388 |
| VNS | 3 | 1 | 443.6898 | 445.1056 | -1.4159 | [-1.5510; -1.2965] | 2 / 591 / 7 |
| VNS | 3 | 2 | 444.4720 | 445.1532 | -0.6812 | [-0.7831; -0.5947] | 1 / 549 / 50 |
| VNS | 3 | 5 | 444.9320 | 445.1675 | -0.2355 | [-0.2872; -0.1906] | 25 / 355 / 220 |
| VNS | 3 | 10 | 445.0576 | 445.1675 | -0.1099 | [-0.1395; -0.0826] | 52 / 215 / 333 |
| VNS | 5 | 1 | 442.2833 | 445.0138 | -2.7305 | [-2.9956; -2.5066] | 0 / 598 / 2 |
| VNS | 5 | 2 | 443.8656 | 445.0844 | -1.2188 | [-1.3744; -1.0847] | 4 / 576 / 20 |
| VNS | 5 | 5 | 444.7467 | 445.1116 | -0.3649 | [-0.4448; -0.2978] | 40 / 405 / 155 |
| VNS | 5 | 10 | 444.9822 | 445.1160 | -0.1339 | [-0.1769; -0.0942] | 91 / 239 / 270 |

## 5. Interpretacja

### Start z rozwiązania VNS

We wszystkich 16 warunkach różnica Δ była ujemna, a cały 95-procentowy przedział ufności znajdował się poniżej zera. W tym zbiorze Tabu uzyskiwał wyższą średnią niż VNS.

### Start z rozwiązania Tabu

Przy budżetach 1 i 2 ms różnica była ujemna dla wszystkich sił perturbacji. Przy 5 ms przedział ufności wskazywał przewagę VNS tylko dla 1 flipa. Dla 2 flipów obejmował zero (dodatnia różnica średnia), a dla 3 i 5 flipów był w całości ujemny, co wskazuje przewagę Tabu. Przy 10 ms VNS miał przewagę dla 1, 2 i 3 flipów. Dla 5 flipów przedział obejmował zero.

### Znaczenie wyników

Względna skuteczność metod zależy od stanu początkowego, siły perturbacji i budżetu. Jest to wzorzec zgodny z interakcją między algorytmem a pochodzeniem rozwiązania startowego. Nie dowodzi jednak uniwersalnej przewagi ani konkretnego mechanizmu przyczynowego.

## 6. Ograniczenia

1. Badanie obejmuje wyłącznie grafy MAX-CUT o 22 wierzchołkach z jedną rodziną generatora i określonym zakresem wag.
2. Wyników nie należy uogólniać na większe grafy, inne rozkłady, inne problemy ani inne zakresy wag.
3. Zastosowano lokalne implementacje eksperymentalne z jawnym startem, a nie niezmodyfikowane natywne procedury inicjalizacji.
4. Limity czasu są miękkie i nie gwarantują twardego czasu rzeczywistego.
5. 50 prób w obrębie grafu nie oznacza 50 niezależnych grafów. Analiza uwzględnia 600 grafów zgrupowanych w 20 seedach.
6. Przedziały bootstrapowe nie obejmują wszystkich możliwych błędów implementacyjnych i modelowych.

## 7. Wnioski

W niezależnym zbiorze 600 grafów, bez selekcji zależnej od różnicy początkowych partycji, stwierdzono zależność wyników porównania VNS i Tabu od źródła rozwiązania startowego. Tabu uzyskiwał wyższą średnią we wszystkich warunkach rozpoczynających od rozwiązania VNS. VNS uzyskiwał przewagę w części warunków rozpoczynających od rozwiązania Tabu, szczególnie przy budżecie 10 ms i perturbacjach 1–3 flipów.

Najbezpieczniejszy wniosek: w badanej konfiguracji equal-time skuteczność VNS i Tabu zależy od inicjalizacji i budżetu. Nie można wskazać jednego algorytmu jako bezwarunkowo lepszego. Potrzebne są dalsze badania na większych grafach, innych rodzinach instancji oraz z natywnymi procedurami inicjalizacji.

## 8. Pliki źródłowe i reprodukowalność

- Dane surowe: `equal_time_trials.csv`.
- Podsumowanie: `analysis_v1/summary.csv`.
- Średnie per graf: `analysis_v1/per_graph_means.csv`.
- Metadane: `analysis_v1/metadata.json`.
- Skrypt eksperymentu: `scripts/equal_time_replication.py`.
- Skrypt analizy: `scripts/analyze_equal_time_replication.py`.
- Bootstrap: 20 000 replik.

Raport wygenerowano na podstawie zapisanych wyników. Przed wykorzystaniem w publikacji należy uzupełnić szczegóły sprzętowe i środowiskowe oraz niezależnie zweryfikować protokół i implementację.
