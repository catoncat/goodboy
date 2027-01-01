# The portable distribution and the research checkout run the same language tests.
.PHONY: checked-test
test: checked-test
checked-test: kit build/test-plain build/test-proven build/test-rc-fold build/test-mm build/test-cache build/test-lru42 build/test-regex42
	./build/test-regex42
	./build/test-lru42
	./build/test-plain
	./build/test-proven
	./build/test-rc-fold
	./build/test-mm
	./build/test-cache
	@./build/test-cache invalid 2>/dev/null; test $$? -eq 2
	sh tests/native43/discovery.sh
	$(PYTHON) -B tests/programs.py
	$(PYTHON) -B tests/calculator.py
	$(PYTHON) -B tests/semantics.py
	$(PYTHON) -B tests/typed_rank.py
	$(PYTHON) -B tests/recurrences.py
	$(PYTHON) -B tests/regions.py
	$(PYTHON) -B tests/emit4.py
	$(PYTHON) -B tests/emit41.py build/goodboy
	$(PYTHON) -B tests/incremental41.py build/goodboy
	$(PYTHON) -B tests/big41.py
	$(PYTHON) -B tests/v4_language.py
	$(PYTHON) -B tests/api_numbers.py
	$(PYTHON) -B tests/api_data.py
	$(PYTHON) -B tests/api_text.py
	$(PYTHON) -B tests/api_library.py
	$(PYTHON) -B tests/lang42.py build/goodboy
	$(PYTHON) -B tests/text42.py build/goodboy

build/test-plain: tests/plain.c build/lib/core.o build/lib/plain.o | build
	$(CC) $(CFLAGS) -Istdlib -Iruntime $^ -o $@
build/test-proven: tests/proven_rank.c build/lib/order.o runtime/proven_rank.h runtime/stream_rank.h | build
	$(CC) $(CFLAGS) -DGOODBOY_VERIFY_PROVEN_RANK -Iruntime $< build/lib/order.o -o $@
build/test-rc-fold: tests/rc_fold.c runtime/rc_fold.h | build
	$(CC) $(CFLAGS) -Iruntime $< -o $@
build/test-mm: tests/matrix3.c build/lib/mm.o | build
	$(CC) $(CFLAGS) $(LIBFLAGS) -Istdlib -Iruntime $^ -lm -o $@
build/test-cache: tests/cache3.c build/lib/core.o build/lib/objects.o | build
	$(CC) $(CFLAGS) -Istdlib -Iruntime $^ -o $@
build/test-lru42: tests/lru42.c stdlib/core.c stdlib/objects.c $(HEADERS) | build
	$(CC) $(CFLAGS) -Istdlib -Iruntime $< stdlib/core.c -o $@
build/test-regex42: tests/regex42.c stdlib/core.c stdlib/library.c $(HEADERS) | build
	$(CC) $(CFLAGS) -Istdlib -Iruntime $< stdlib/core.c -lm -o $@
