#!/bin/sh
# Assemble a variant without altering the frozen experiment.
set -eu
cat tests/open43/mend.boy
awk '
    /^        if mode!=/ {sub(/mode!="\?"/,"mode!=\"?\" \\&\\& mode!=\"list\"")}
    { print }
    /checkpoint=forecast/ {
        print "                    if use==\"0\" && (free>0u || tableReady) {"
        print "                        let suggestion=revise(state,xs,ys,n,mode!=\"list\");"
        print "                        if len(suggestion.table)>0u {"
        print "                            checkpoint=suggestion.table;"
        print "                            note=suggestion.reason+\"previous=\"+note;"
        print "                        }"
        print "                    }"
    }
' examples/inquire.boy
