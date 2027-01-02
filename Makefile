CFLAGS ?= -std=c11 -O3 -Wall -Wextra -Werror
PYTHON ?= python3
LIBFLAGS ?= -ffp-contract=off
JOBS = $(sort $(wildcard fighters/goodboy/jobs/*.boy))
CHANGES = $(sort $(wildcard fighters/goodboy/changes/*.boy))
CHANGED = $(foreach src,$(JOBS),$(if $(filter $(notdir $(src)),$(notdir $(CHANGES))),fighters/goodboy/changes/$(notdir $(src)),$(src)))
LIB = $(patsubst stdlib/%.c,build/lib/%.o,$(wildcard stdlib/*.c)) build/lib/order.o
HEADERS = $(wildcard stdlib/*.h runtime/*.h)

.PHONY: all kit test probe fusion ladder
all: build/arena
kit: build/goodboy build/action.boy build/experience.boy build/remember.boy build/goodboy-cc build/goodboy-search build/include/.ready $(LIB)
.PHONY: dual-test practice-test docs-test
docs-test: kit
	$(PYTHON) -B tests/documentation.py
practice-test: kit
	sh tests/practice43/smoke.sh
dual-test: kit
	sh tests/dual43.sh
build/goodboy-search: compiler/search.c | build
	$(CC) -std=c11 -O3 $< -o $@
build/action.boy build/experience.boy build/remember.boy: build/%.boy: compiler/%.boy | build
	cp $< $@
build/goodboy: compiler/goodboy | build
	cp $< $@
	chmod +x $@
build/goodboy-cc: compiler/frontend.c $(wildcard compiler/*.h) | build
	$(CC) $(CFLAGS) $< -o $@
build/include/.ready: $(HEADERS) | build
	mkdir -p build/include
	cp $(HEADERS) build/include/
	touch $@
build/lib/%.o: stdlib/%.c $(HEADERS) | build
	mkdir -p build/lib
	$(CC) $(CFLAGS) $(LIBFLAGS) -Istdlib -Iruntime -c $< -o $@
build/lib/order.o: runtime/order.c runtime/order.h | build
	mkdir -p build/lib
	$(CC) $(CFLAGS) $(LIBFLAGS) -c $< -o $@
build/arena: $(JOBS) build/goodboy-cc build/goodboy build/include/.ready $(LIB)
	build/goodboy release $@ $(JOBS)
build/changed: $(CHANGED) build/goodboy-cc build/goodboy build/include/.ready $(LIB)
	build/goodboy build $@ $(CHANGED)
test: typed-jobs rank-study test-codec build/test-order build/test-stencil build/arena build/changed
	./build/test-order
	./build/test-stencil
	$(PYTHON) tests/frontend.py
	./build/arena --test fighters/goodboy/tests/*.boy
	$(PYTHON) tools/check.py $(NUMBERS)
probe: build/probe
	./build/probe > build/policy.csv
	$(PYTHON) tools/probe.py < build/policy.csv
fusion: build/fusion
	./build/fusion > build/fusion.csv
	$(PYTHON) tools/fusion.py $(NUMBERS) < build/fusion.csv
ladder:
	$(PYTHON) tools/ladder.py
build/test-stencil: tests/stencil.c build/lib/stencil.o build/lib/core.o | build
	$(CC) $(CFLAGS) -Istdlib -Iruntime $^ -o $@
build/test-order: tests/order.c runtime/order.c runtime/order.h | build
	$(CC) $(CFLAGS) $< runtime/order.c -o $@
build/%: tools/%.c runtime/order.c runtime/order.h | build
	$(CC) $(CFLAGS) $< runtime/order.c -o $@
build:
	mkdir -p build

.PHONY: example sanitize
example: kit
	build/goodboy build build/records examples/records.boy
	./build/records --test examples/records.test
	build/goodboy build build/median examples/median.boy
	./build/median --test examples/median.test
sanitize: kit
	sh tools/sanitize.sh


.PHONY: rank-study
rank-study: kit
	build/goodboy build build/rank tests/rank.boy
	$(PYTHON) tests/rank_test.py build/rank
	$(CC) $(CFLAGS) -Iruntime tests/stream_rank.c runtime/order.c -o build/stream-test
	build/stream-test

.PHONY: test-codec
test-codec: build/test-squeeze
	./build/test-squeeze
	@for n in small large; do for err in truncate extend capacity; do \
	    ./build/test-squeeze $$n-$$err 2>/dev/null; test $$? -eq 2 || exit 1; \
	done; done
build/test-squeeze: tests/squeeze.c build/lib/core.o build/lib/text.o | build
	$(CC) $(CFLAGS) -Istdlib -Iruntime $^ -o $@

include tests/checked.mk

.PHONY: bundle
bundle:
	$(PYTHON) -B tools/bundle.py

.PHONY: research
research: bundle
	$(PYTHON) -B tools/research_kit.py

.PHONY: typed-jobs
typed-jobs: kit
	CC=/no-c-backend build/goodboy check $(JOBS)
	CC=/no-c-backend build/goodboy check $(CHANGED)

# Optional offline research engine. The standard kit has no dependency on the experiments.
.PHONY: cards
cards: kit build/goodboy-cards
build/goodboy-cards: tests/learn43/plugin.c evidence/learn43/messages/k/receive.c evidence/learn43/shrink/small.bin evidence/learn43/engine/core.h evidence/learn43/revised/f/policy.h | build
	mkdir -p build/cards
	cp evidence/learn43/revised/f/policy.h build/cards/strong.h
	od -An -v -tu1 evidence/learn43/shrink/small.bin | awk '{for(i=1;i<=NF;i++)printf "%d,",$$i}' > build/cards/small.inc
	$(CC) -std=c11 -O3 -Ibuild/cards -Ievidence/learn43/engine $< -lm -o $@

.PHONY: culture
culture: kit build/goodboy-learner build/goodboy-behavior
build/goodboy-learner: tests/culture43/learner.boy | kit
	build/goodboy release $@ $<
build/goodboy-behavior: tests/culture43/behavior.boy | kit
	build/goodboy release $@ $<

.PHONY: questions
questions: kit build/goodboy-question
build/goodboy-question: tests/cert43/question.boy | kit
	build/goodboy release $@ $<

.PHONY: questions-fast
questions-fast: kit build/goodboy-ask
build/goodboy-ask: tests/cert43/ask.boy | kit
	build/goodboy release $@ $<
questions-fast: build/goodboy-instrument
build/goodboy-instrument: examples/instrument.boy | kit
	build/goodboy release $@ $<

.PHONY: open-study
open-study: kit build/goodboy-instrument build/open-first
build/open-first: tests/open43/translate.boy | kit
	build/goodboy release $@ $<
open-study: build/open-edit
build/open-edit: tests/open43/edit.boy | kit
	build/goodboy release $@ $<
open-study: build/goodboy-inquire build/open-control build/open-pressure
build/open-control: tests/open43/ablate.py tests/open43/pressure.py tests/open43/edit.boy tests/open43/risk.boy | kit
	$(PYTHON) -B $< > $@.boy
	build/goodboy release $@ $@.boy
build/open-pressure: tests/open43/pressure.py tests/open43/edit.boy tests/open43/risk.boy | kit
	$(PYTHON) -B $< > $@.boy
	build/goodboy release $@ $@.boy
build/goodboy-inquire: examples/inquire.boy | kit
	build/goodboy release $@ $<

open-study: build/open-mend build/open-mend-first
build/open-mend: tests/open43/mend.sh tests/open43/mend.boy examples/inquire.boy | kit
	sh $< > $@.boy
	build/goodboy release $@ $@.boy
build/open-mend-first: tests/open43/first-mend.sh tests/open43/mend.boy examples/inquire.boy | kit
	sh $< > $@.boy
	build/goodboy release $@ $@.boy


.PHONY: find-study
find-study: kit build/find-lab
	sh tests/find43/replay.sh

build/find-lab: tests/find43/lab.c $(wildcard tests/find43/independent/*/gp_*.h) compiler/frontend.c $(wildcard compiler/*.h) | build
	$(CC) $(CFLAGS) -Icompiler $< -o $@

.PHONY: decide-test
decide-test: kit
	$(PYTHON) -B tests/decide43/check.py
	$(PYTHON) -B tests/decide43/compare.py
	$(CC) $(CFLAGS) tests/decide43/kernel/stub.c -o build/decide-kernel
	$(PYTHON) -B tests/decide43/kernel/reference.py ./build/decide-kernel

.PHONY: quay quay-test
quay: kit
	build/goodboy release build/quay examples/counter.boy examples/route.boy examples/quay.boy
quay-test: kit
	sh tests/quay43/recheck.sh

.PHONY: next next-test
next:
	$(MAKE) -C next all
next-test:
	$(MAKE) -C next test
