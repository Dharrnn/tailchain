#!/usr/bin/env bash
# Item 4: relate import (a) empty CSV (b) type inference (c) point column
R="$(cd "$(dirname "$0")/../../.." && pwd)/tools/relate"
W=${TMPDIR:-/tmp}/relate-repro/cli/imp-$$; mkdir -p $W; cd $W
run(){ echo "\$ $*"; "$@" 2>&1 | head -30; echo "exit=${PIPESTATUS[0]}"; echo; }
echo "=== (a) header-only CSV"; printf 'id:ID(P),name\n' > empty.csv
run $R import --database $W/a.rl --nodes P=empty.csv
echo "=== (b) untyped digit column"; printf 'id:ID(P),zip,name\n1,01234,a\n2,98765,b\n' > untyped.csv
run $R import --database $W/b.rl --nodes P=untyped.csv
run $R query --database $W/b.rl "MATCH (p:P) RETURN p.id, p.zip, valueType(p.zip) AS t, p.name"
echo "=== (c) point column"; printf 'id:ID(P),loc:point\n1,"{x:1.0,y:2.0}"\n' > pt.csv
run $R import --database $W/c.rl --nodes P=pt.csv
printf 'id:ID(P),loc\n1,"point({x:1.0,y:2.0})"\n' > pt3.csv
run $R import --database $W/c3.rl --nodes P=pt3.csv
run $R import --database $W/c4.rl --nodes P=pt3.csv --check
