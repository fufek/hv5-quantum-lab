# Audyt produkcyjnych VNS/Tabu i interfejsu grafów — Hybrid v0.2

Data audytu: 2026-12-31  
Audytowany ref: `main`  
Audytowany commit: `90b0dd81d291c66477be818b6dab953d1fcadf8d`  
Zakres: odczyt kodu; bez zmian w produkcyjnych algorytmach i bez uruchamiania benchmarku.

## 1. Werdykt

HV5 zawiera rzeczywiste implementacje VNS i Tabu w `hv5/algorithms.py`. Nie są to jednak interfejsy gotowe do eksperymentu z inicjalizacją GNN: obie funkcje konstruują stan początkowy wewnątrz algorytmu i nie przyjmują argumentu `initial_solution` / `initial_assignment`.

- `tabu_search(graph, steps=200, tenure=7, problem="max_cut", seed=0)` inicjuje Max-Cut losową partycją w `_fast_tabu_max_cut`.
- `variable_neighborhood_search(graph, iterations=30, k_max_neighbors=4, problem="max_cut", seed=0)` rozpoczyna od `local_search(..., restarts=1, strategy="first", seed=seed)`; ta ścieżka generuje losowe partycje startowe.
- `research.run_candidate` deleguje do tych samych funkcji i nie przekazuje partycji startowej.

W konsekwencji obecny adapter hybrydowy nie może być uznany za wywołanie produkcyjnych VNS/Tabu z zadaną inicjalizacją. Nie należy na tej podstawie przypisywać produkcyjnemu HV5 przewagi lub regresji inicjalizacji GNN.

## 2. Interfejs algorytmów

### Tabu

Lokalizacja: `hv5/algorithms.py`, `tabu_search` i `_fast_tabu_max_cut`.

- Dla Max-Cut ścieżka szybka zaczyna od `[rng.randrange(2) for _ in range(n)]`.
- Utrzymuje przyrostowe delty ruchów i tabu tenure.
- Parametry sterujące istnieją: `steps`, `tenure`, `seed`.
- Brakuje parametru inicjalnej partycji i punktu obserwacji postępu.

### VNS

Lokalizacja: `hv5/algorithms.py`, `variable_neighborhood_search`.

- Parametry sterujące istnieją: `iterations`, `k_max_neighbors`, `seed`.
- Start jest wynikiem `local_search`, a nie przekazaną partycją.
- W każdej iteracji wykonuje shaking i lokalne polerowanie; dla Max-Cut wywołuje `_local_polish` dwukrotnie.
- Brakuje parametru inicjalnej partycji i punktu obserwacji postępu.

### Research wrapper

Lokalizacja: `hv5/research.py`, `run_candidate`.

Wrapper przekazuje `seed` i parametry kandydata do produkcyjnych funkcji. Nie obsługuje wspólnego stanu początkowego. Nie jest więc wystarczającym interfejsem dla paired comparison GNN/greedy/random.

## 3. Interfejs grafów

Lokalizacja: `hv5/graph.py`.

- `Graph` jest dataclass z polami `n` i `edges`; krawędzie mają postać krotki `(u, v, w)`.
- `adjacency` jest leniwie obliczaną, cache'owaną, niemodyfikowalną strukturą list sąsiedztwa; krawędzie są traktowane jako nieskierowane i ważone.
- `cut_value(assignment)` liczy sumę wag krawędzi przecinających partycję i sprawdza długość przypisania.
- `evaluate_objective(..., "max_cut")` deleguje do `cut_value`.
- Dostępne są generatory grafów i loader GSET / ogólnych formatów plikowych.

Kontrakt dla inicjalizatora powinien być jawny: sekwencja długości `graph.n`, wartości binarne 0/1, oceniana przez `graph.cut_value`. Sam `cut_value` kontroluje długość, ale nie waliduje, czy wartości są binarne. Walidację wejścia należy dodać w warstwie eksperymentalnej lub w kontrolowanym API, nie zakładać jej po stronie Graph.

## 4. Pomiar anytime — ważna pułapka

`hv5/anytime.py::trace_anytime_run` ma pomiar `time.perf_counter` i zapis trajektorii, ale implementuje własną pętlę Tabu / simulated annealing. Nie wywołuje publicznego `tabu_search` i nie śledzi produkcyjnego VNS. Użycie tej funkcji jako pomiaru produkcyjnego Tabu byłoby metodologicznie błędne.

Dla v0.2 należy instrumentować te same pętle produkcyjnych algorytmów, np. przez opcjonalny callback postępu lub wewnętrzny observer, z domyślnym zachowaniem identycznym jak dotychczas. Rejestrować monotoniczny czas od początku właściwego algorytmu, liczbę ocen/ruchów oraz najlepszy dotychczasowy wynik. Koszt inferencji GNN mierzyć osobno i raportować zarówno czas end-to-end (inferencja + search), jak i sam czas search.

## 5. Zalecany minimalny zakres zmian API

Na osobnej gałęzi eksperymentalnej, nie na `main`:

1. Dodać opcjonalny `initial_assignment: Sequence[int] | None = None` do publicznych `tabu_search` i `variable_neighborhood_search`.
2. Gdy wartość jest podana: skopiować ją, zweryfikować długość i domenę 0/1, a następnie użyć jako stanu początkowego. Gdy brak: zachować dotychczasowe zachowanie i losowość.
3. Dla VNS ominąć wyłącznie losową inicjalizację przez `local_search`; dalszy mechanizm VNS pozostawić bez zmian.
4. Dla Tabu przekazać stan do szybkiej pętli Max-Cut; zachować aktualizację delt zgodną z tym stanem.
5. Dodać opcjonalny callback/observer postępu bez zmiany wartości zwracanej przez algorytmy.
6. Dodać testy regresji: brak argumentu = zachowanie zgodne ze starą ścieżką przy tym samym seedzie; zadana partycja = pierwsza oceniana konfiguracja; walidacja długości i wartości; wynik zwracany ma poprawną długość i wartość Max-Cut.
7. Zmierzyć narzut observera i nie włączać go w podstawowym API, jeśli callback jest nieobecny.

Nie należy refaktoryzować całych algorytmów ani zmieniać ich domyślnych parametrów w ramach tego zadania.

## 6. Interfejs eksperymentu v0.2

Wszystkie trzy metody muszą otrzymać identyczną instancję grafu i tę samą definicję budżetu. Dla każdej instancji i seeda zapisać osobne rekordy:

- identyfikator instancji, hash danych, n, m, rodzinę i split;
- metodę inicjalizacji oraz hash/partycję startową;
- algorytm, parametry, seed i wersję/commit kodu;
- czas inferencji GNN, czas search, czas end-to-end;
- trajektorię `(elapsed_ms, evaluations_or_steps, best_cut)`;
- końcowy wynik i status osiągnięcia progów jakości.

Porównanie jakości powinno być sparowane per instancja i seed. Bootstrap wykonywać na parach/instancjach, nie na pojedynczych próbkach z trajektorii. Ustalić budżet przed testem; nie stroić na zbiorze testowym.

## 7. Status i ograniczenia

- To jest audyt statyczny kodu na wskazanym commicie, nie pełne uruchomienie testów ani profilowanie.
- Nie wykonano żadnych zmian w `main`.
- Nie zmieniono PR #2 ani jego gałęzi bazowej.
- Nie uruchomiono Hybrid v0.2.
- Następny krok: osobny, mały PR eksperymentalny z rozszerzeniem inicjalizacji i observerem oraz testami regresji; dopiero po jego weryfikacji przygotować właściwy benchmark.

## Źródła kodu

- `hv5/algorithms.py`: `tabu_search`, `_fast_tabu_max_cut`, `variable_neighborhood_search`, `local_search`.
- `hv5/research.py`: `run_candidate`.
- `hv5/graph.py`: `Graph`, `cut_value`, `evaluate_objective`, generatory i loadery.
- `hv5/anytime.py`: `trace_anytime_run`.
