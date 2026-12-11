#!/usr/bin/env bash
# Download Spider 1.0 (Yu et al., 2018; CC BY-SA 4.0) to data/external/ and verify it.
# The dataset is not redistributed in this repository.
set -euo pipefail
cd "$(dirname "$0")/../.."
mkdir -p data/external
ZIP=data/external/spider_data.zip
SHA=00636695dabed6b5f4b8328a16b13e069a2f16591d5efcce57660669c85b121b
if [ ! -f "$ZIP" ]; then
  curl -L -o "$ZIP" "https://drive.usercontent.google.com/download?id=1403EGqzIDoHMdQF4c9Bkyl7dZLZ5Wt6J&export=download&confirm=t"
fi
echo "$SHA  $ZIP" | shasum -a 256 -c -
(cd data/external && unzip -q -o spider_data.zip)
echo "Spider ready in data/external/spider_data"
