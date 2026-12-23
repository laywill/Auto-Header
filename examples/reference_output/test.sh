#!/bin/bash

# Copyright Example Ltd, UK 2025

set -euo pipefail

MESSAGE='Hello World!'

hello () {
   echo "$MESSAGE"
}

hello
