#!/bin/bash

echo "Running test_lexer..."
python3 test_lexer.py && echo "✓ test_lexer PASSED" || exit 1

echo "Running test_syntactic..."
python3 test_syntactic.py && echo "✓ test_syntactic PASSED" || exit 1

echo "Running test_semantic..."
python3 test_semantic.py && echo "✓ test_semantic PASSED" || exit 1

echo "Running test_codegen..."
python3 test_codegen.py && echo "✓ test_codegen PASSED" || exit 1

echo "Running test_optimizations..."
python3 test_optimizations.py && echo "✓ test_optimizations PASSED" || exit 1

echo "All tests passed!"
