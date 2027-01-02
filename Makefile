CFLAGS ?= -std=c11 -O3 -Wall -Wextra -Werror
PYTHON ?= python3
LIBFLAGS ?= -ffp-contract=off
LIB = $(patsubst stdlib/%.c,build/lib/%.o,$(wildcard stdlib/*.c)) build/lib/order.o
# Both linkers consume a directory. Set aside products of removed units.
UNITS = $(patsubst build/lib/%.o,build/wasi/%.c,$(LIB))
STALE := $(filter-out $(LIB) $(UNITS),$(wildcard build/lib/*.o build/wasi/*.c))
HEADERS = $(wildcard stdlib/*.h runtime/*.h)

.PHONY: all kit test
all: kit
RELATIONS = $(wildcard compiler/relations/*.c)
kit: build/modules/dialogue.boy build/modules/splice.boy build/modules/screen.boy build/modules/mail.boy build/modules/notes.boy build/modules/promise.boy build/wasi/.ready build/barrier.boy build/seek.boy build/world.boy build/relation.boy build/apply.boy build/goodboy-relations build/series.py build/emitter.py build/count.boy build/goodboy build/action.boy build/experience.boy build/remember.boy build/goodboy-cc build/goodboy-search build/include/.ready $(LIB)
ifneq ($(STALE),)
	mkdir -p build/retired
	mv $(STALE) build/retired/
endif
.PHONY: dual-test practice-test docs-test
docs-test: kit
	$(PYTHON) -B tests/documentation.py
practice-test: kit
	sh tests/practice43/smoke.sh
dual-test: kit
	sh tests/dual43.sh
build/goodboy-relations: $(RELATIONS) $(wildcard compiler/relations/*.h) | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(RELATIONS) -o $@
build/modules/%.boy: stdlib/%.boy | build
	mkdir -p build/modules
	cp $< $@
build/barrier.boy build/seek.boy: build/%.boy: stdlib/%.boy | build
	cp $< $@
build/world.boy: stdlib/world.boy stdlib/belief.boy stdlib/clock.boy | build
	cat $^ > $@
build/%.py: compiler/%.py | build
	cp $< $@
build/count.boy build/relation.boy: build/%.boy: stdlib/methods/%.boy | build
	cp $< $@
build/goodboy-search: compiler/search.c | build
	$(CC) -std=c11 -O3 $< -o $@
build/apply.boy build/action.boy build/experience.boy build/remember.boy: build/%.boy: compiler/%.boy | build
	cp $< $@
build/goodboy: compiler/goodboy | build
	cp $< $@
	chmod +x $@
build/goodboy-cc: compiler/frontend.c $(wildcard compiler/*.h) | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $< -o $@
build/wasi/.ready: $(wildcard stdlib/*.c) runtime/order.c | build
	mkdir -p build/wasi
	cp $^ build/wasi/
	touch $@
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
test: discovery-test rank-study test-codec build/test-order build/test-stencil
	./build/test-order
	./build/test-stencil
	sh tests/native43/language.sh
	$(PYTHON) -B tests/frontend.py ./build/goodboy

.PHONY: discovery-test inquiry invent invent-extended derive
derive: kit
	sh tests/discovery/algebra/language.sh
	sh tests/discovery/algebra/check.sh
	sh tests/discovery/equations/check.sh
	sh tests/discovery/equations/address/check.sh
	sh tests/discovery/trees/check.sh
	sh tests/discovery/trees/edges/check.sh
invent-extended: kit
	sh tests/discovery/invention/extended.sh
invent: kit
	sh tests/discovery/invention/replay.sh
inquiry: kit
	sh tests/discovery/inquiry/draw.sh
build/test-partition: compiler/relations/synth.c compiler/relations/synth.h tests/discovery/partition.c | build
	$(CC) $(CFLAGS) -Icompiler/relations compiler/relations/synth.c tests/discovery/partition.c -o $@
discovery-test: kit build/test-partition
	./build/test-partition
	sh tests/discovery/experiments.sh
	$(PYTHON) -B tests/discovery/trial/check.py build/goodboy
	sh tests/discovery/inquiry/check.sh
	sh tests/discovery/invention/language.sh
	$(PYTHON) -B tests/discovery/priorities/judge.py
	sh tests/discovery/algebra/language.sh
	$(PYTHON) -B tests/discovery/differential.py build/goodboy
	$(PYTHON) -B tests/discovery/check.py build/goodboy
	$(PYTHON) -B tests/discovery/series_cases.py build/goodboy
	$(PYTHON) -B tests/discovery/refinements.py build/goodboy
	$(PYTHON) -B tests/discovery/ledger/compare.py build/goodboy
build/test-stencil: tests/stencil.c build/lib/stencil.o build/lib/core.o | build
	$(CC) $(CFLAGS) -Istdlib -Iruntime $^ -o $@
build/test-order: tests/order.c runtime/order.c runtime/order.h | build
	$(CC) $(CFLAGS) $< runtime/order.c -o $@
build:
	mkdir -p build

.PHONY: example
example: kit
	build/goodboy run examples/records.boy -- 0 9 4
	build/goodboy run examples/median.boy -- 19 200 21 5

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

.PHONY: decide-test
decide-test: kit
	$(PYTHON) -B tests/decide43/check.py
	$(PYTHON) -B tests/decide43/compare.py
	$(CC) $(CFLAGS) tests/decide43/kernel/stub.c -o build/decide-kernel
	$(PYTHON) -B tests/decide43/kernel/reference.py ./build/decide-kernel

.PHONY: world-test
world-test: kit
	sh tests/world/check.sh

.PHONY: quay quay-test
quay: kit
	build/goodboy release build/quay examples/counter.boy examples/route.boy examples/quay.boy
quay-test: kit
	sh tests/quay43/recheck.sh

-include tools/development.mk
