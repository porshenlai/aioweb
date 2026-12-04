#!/usr/bin/env bash

ROOT=$(dirname $0)
VENV=${ROOT}/venv
PY=${VENV}/bin/python3

test -f "${PY}" || {
	echo "Install on POSIX"
	python3 -m venv ${VENV}
}

${PY} ${ROOT}/app/aioweb.py $@
