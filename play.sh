#!/usr/bin/env bash

shopt -s nullglob

ROOT=$(dirname $0)
VENV=${ROOT}/venv
PY=${VENV}/bin/python3
files=(${ROOT}/etc/*.json)

test -f "${PY}" || {
	echo "Install on POSIX"
	python3 -m venv ${VENV}
}
err=
test -f "${PY}" || err='python not ready'
test ${#files[@]} -eq 0 && err='etc/*.json not available'
if test "$err"; then
	echo "${err}"
	exit 1
fi

test -f ${ROOT}/etc/default.json || {
	options=("${files[@]}")
	PS3="Select a config file: "

	select opt in "${options[@]}"; do
		if [[ -n "$opt" ]]; then
			echo "You selected: $opt"
			cp $opt ${ROOT}/etc/default.json
			break
		else
			echo "Invalid choice: $REPLY"
			exit 0
		fi
	done
}

${PY} ${ROOT}/app/aioweb.py $@
