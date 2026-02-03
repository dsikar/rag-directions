#!/bin/bash

# Get the list of virtualenv names (using --bare for clean output)
envs=$(pyenv virtualenvs --bare)

for env in $envs; do
  echo "Checking $env..."
  pyenv activate "$env"
  if pip show pytest > /dev/null 2>&1; then
    echo "pytest is installed in $env (version: $(pip show pytest | grep Version | cut -d ' ' -f 2))"
  else
    echo "pytest is NOT installed in $env"
  fi
  pyenv deactivate
done
