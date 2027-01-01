CFLAGS ?= -std=c11 -O3 -Wall -Wextra -Werror
LIBFLAGS ?= -ffp-contract=off
PYTHON ?= python3

HEADERS := $(wildcard stdlib/*.h) runtime/order.h
OBJECTS := $(patsubst stdlib/%.c,build/lib/%.o,$(wildcard stdlib/*.c)) build/lib/order.o
KIT := build/goodboy build/goodboy-cc build/include/.ready $(OBJECTS)

.PHONY: kit example test
kit: $(KIT)

example: build/records
	./build/records --test examples/records.test

test: example build/test-order build/test-stencil
	./build/test-order
	./build/test-stencil
	$(PYTHON) tests/frontend.py ./build/goodboy

build build/include build/lib:
	mkdir -p $@

build/goodboy: compiler/goodboy | build
	cp $< $@
	chmod +x $@

build/goodboy-cc: compiler/frontend.c | build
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
