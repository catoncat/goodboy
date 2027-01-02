CFLAGS ?= -std=c11 -O3 -Wall -Wextra -Werror
LIBFLAGS ?= -ffp-contract=off
PYTHON ?= python3

HEADERS := $(wildcard stdlib/*.h runtime/*.h)
OBJECTS := $(patsubst stdlib/%.c,build/lib/%.o,$(wildcard stdlib/*.c)) build/lib/order.o
KIT := build/goodboy build/action.boy build/experience.boy build/remember.boy build/goodboy-cc build/goodboy-search build/include/.ready $(OBJECTS)

.PHONY: kit example test
kit: $(KIT)
.PHONY: dual-test practice-test docs-test
docs-test: kit
	$(PYTHON) -B tests/documentation.py
practice-test: kit
	sh tests/practice43/smoke.sh
dual-test: kit
	sh tests/dual43.sh

build/goodboy-search: compiler/search.c | build
	$(CC) $(CPPFLAGS) -std=c11 -O3 $< -o $@

example: build/records
	./build/records --test examples/records.test

test: example rank-study test-codec build/test-order build/test-stencil
	./build/test-order
	./build/test-stencil
	sh tests/native43/language.sh
	$(PYTHON) tests/frontend.py ./build/goodboy

build build/include build/lib:
	mkdir -p $@

build/action.boy build/experience.boy build/remember.boy: build/%.boy: compiler/%.boy | build
	cp $< $@

build/goodboy: compiler/goodboy | build
	cp $< $@
	chmod +x $@

build/goodboy-cc: compiler/frontend.c $(wildcard compiler/*.h) | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $< -o $@

build/include/.ready: $(HEADERS) | build/include
	cp $(HEADERS) build/include/
	touch $@

build/lib/%.o: stdlib/%.c $(HEADERS) | build/lib
	$(CC) $(CPPFLAGS) $(CFLAGS) $(LIBFLAGS) -Istdlib -Iruntime -c $< -o $@

build/lib/order.o: runtime/order.c runtime/order.h | build/lib
	$(CC) $(CPPFLAGS) $(CFLAGS) $(LIBFLAGS) -c $< -o $@

build/records: examples/records.boy $(KIT)
	./build/goodboy release $@ $<

build/test-order: tests/order.c build/lib/order.o | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $^ -o $@

build/test-stencil: tests/stencil.c build/lib/stencil.o build/lib/core.o | build
	$(CC) $(CPPFLAGS) $(CFLAGS) -Istdlib -Iruntime $^ -o $@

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

.PHONY: quay quay-test
quay: kit
	build/goodboy release build/quay examples/counter.boy examples/route.boy examples/quay.boy
quay-test: kit
	sh tests/quay43/recheck.sh
