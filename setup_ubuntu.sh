#!/usr/bin/env bash
set -euo pipefail
sudo apt update
sudo apt install -y build-essential libmicrohttpd-dev libsqlite3-dev libjson-c-dev libssl-dev python3
cd "$(dirname "$0")/campus_ride_c"
make
./build/ride_server --migrate
./build/ride_server --seed
printf 'Create an administrator once with: ./build/ride_server --create-admin admin\n'
