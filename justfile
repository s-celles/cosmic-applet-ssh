default:
    @just --list

test:
    python3 -B -m unittest discover tests
    sh -n install.sh

docs:
    head -1 README.md > llms.txt
    echo '- [Usage](docs/usage.md)' >> llms.txt
    cat README.md docs/usage.md > llms-full.txt
