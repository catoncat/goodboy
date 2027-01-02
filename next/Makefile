CC ?= cc
PYTHON ?= python3
CFLAGS ?= -std=c11 -O2 -Wall -Wextra -Werror
OUT ?= ../build/next
SRC = goodboy.c language.c synth.c emit.c derive.c refine.c

.PHONY: all test
all: $(OUT)/goodboy $(OUT)/next-cc $(OUT)/series.py $(OUT)/emitter.py $(OUT)/count.boy

$(OUT)/%.py: %.py | $(OUT)
	cp $< "$@"

$(OUT)/count.boy: methods/count.boy | $(OUT)
	cp $< "$@"

$(OUT):
	mkdir -p "$@"

$(OUT)/goodboy: goodboy.sh | $(OUT)
	cp $< "$@"
	chmod +x "$@"

$(OUT)/next-cc: $(SRC) language.h relation.h synth.h refine.h | $(OUT)
	$(CC) $(CFLAGS) $(SRC) -o "$@"

$(OUT)/partition-test: synth.c synth.h tests/partition.c | $(OUT)
	$(CC) $(CFLAGS) -I. synth.c tests/partition.c -o "$@"

test: all $(OUT)/partition-test
	"$(OUT)/partition-test"
	$(PYTHON) -B tests/differential.py "$(OUT)/goodboy"
	$(PYTHON) -B tests/check.py "$(OUT)/goodboy"
	$(PYTHON) -B tests/series_cases.py "$(OUT)/goodboy"
	$(PYTHON) -B tests/refinements.py "$(OUT)/goodboy"
	$(PYTHON) -B tests/ledger/compare.py "$(OUT)/goodboy"
